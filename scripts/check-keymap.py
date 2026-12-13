#!/usr/bin/env python3
"""Verify the published mapping against a compiled XKB keymap."""

import argparse
import csv
import ctypes as ct
import re
import shutil
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
LAYOUT = b"pashto_phonetic"
# CLDR 49 Pashto main exemplar characters for ps and ps_PK.
# https://www.unicode.org/cldr/charts/49/summary/ps.html
PASHTO_MAIN_CHARACTERS = "ًٌٍَُِّْٰٔآاأءبپتټثجځچڅحخدډذرړزژږسشښصضطظعغفقکګگلمنڼهةوؤیےيېۍئ"
LAYERS = (
    ("Normal", ()),
    ("Shift", (b"LFSH",)),
    ("AltGr", (b"RALT",)),
    ("Shift+AltGr", (b"LFSH", b"RALT")),
)


class RuleNames(ct.Structure):
    _fields_ = [(name, ct.c_char_p) for name in ("rules", "model", "layout", "variant", "options")]


def bind(library, name, result, *arguments):
    function = getattr(library, "xkb_" + name)
    function.restype = result
    function.argtypes = arguments
    return function


def verify(symbols, xkb_root):
    with (PROJECT / "mapping.tsv").open(encoding="utf-8", newline="") as mapping:
        rows = list(csv.DictReader(mapping, delimiter="\t"))
    keys = [row["Key"] for row in rows]
    declared = re.findall(r"\bkey\s*<([^>]+)>", symbols.read_text(encoding="utf-8"))
    if set(keys) != set(declared) or len(keys) != len(set(keys)) or len(declared) != len(keys):
        raise SystemExit("The table and XKB symbols must have the same keys without duplicates.")
    documented = {row[layer].split()[0] for row in rows for layer in ("Normal", "Shift", "AltGr")}
    missing = sorted({f"U{ord(character):04X}" for character in PASHTO_MAIN_CHARACTERS} - documented)
    if missing:
        raise SystemExit("Missing Pashto exemplar characters: " + ", ".join(missing))

    library = ct.CDLL("libxkbcommon.so.0")
    pointer, uint, string, integer = ct.c_void_p, ct.c_uint32, ct.c_char_p, ct.c_int
    new_context = bind(library, "context_new", pointer, integer)
    add_include = bind(library, "context_include_path_append", integer, pointer, string)
    new_keymap = bind(library, "keymap_new_from_names", pointer, pointer, ct.POINTER(RuleNames), integer)
    key_for_name = bind(library, "keymap_key_by_name", uint, pointer, string)
    new_state = bind(library, "state_new", pointer, pointer)
    update_key = bind(library, "state_update_key", integer, pointer, uint, integer)
    get_symbol = bind(library, "state_key_get_one_sym", uint, pointer, uint)
    to_unicode = bind(library, "keysym_to_utf32", uint, uint)
    free_state = bind(library, "state_unref", None, pointer)
    free_keymap = bind(library, "keymap_unref", None, pointer)
    free_context = bind(library, "context_unref", None, pointer)

    # Use only the test symbols and the selected system XKB data.
    with tempfile.TemporaryDirectory(prefix="pashto-xkb-") as temporary:
        staged = Path(temporary)
        (staged / "symbols").mkdir()
        shutil.copyfile(symbols, staged / "symbols" / LAYOUT.decode())
        context = new_context(1)  # XKB_CONTEXT_NO_DEFAULT_INCLUDES
        if not context:
            raise SystemExit("Could not create an XKB context.")
        try:
            for directory in (staged, xkb_root):
                if not add_include(context, bytes(directory)):
                    raise SystemExit(f"Could not open XKB include directory {directory}")
            names = RuleNames(b"evdev", b"pc105", LAYOUT, None, None)
            keymap = new_keymap(context, ct.byref(names), 0)
            if not keymap:
                raise SystemExit("Could not compile the Pashto XKB keymap.")
            try:
                for layer, modifiers in LAYERS:
                    state = new_state(keymap)
                    if not state:
                        raise SystemExit("Could not create an XKB keyboard state.")
                    try:
                        for modifier in modifiers:
                            update_key(state, key_for_name(keymap, modifier), 1)  # XKB_KEY_DOWN
                        for row in rows:
                            key = row["Key"]
                            value = row["AltGr" if layer == "Shift+AltGr" else layer].split()[0]
                            symbol = get_symbol(state, key_for_name(keymap, key.encode("ascii")))
                            expected = 0xFFFFFF if value == "VoidSymbol" else int(value[1:], 16)
                            actual = symbol if value == "VoidSymbol" else to_unicode(symbol)
                            if actual != expected:
                                raise SystemExit(f"{key} {layer} ({value}): expected {expected:#x}, got {actual:#x}")
                        space = key_for_name(keymap, b"SPCE")
                        if to_unicode(get_symbol(state, space)) != 0x20:
                            raise SystemExit(f"Space no longer works on the {layer} layer.")
                    finally:
                        free_state(state)
            finally:
                free_keymap(keymap)
        finally:
            free_context(context)
    print(f"Verified {len(keys)} mapped keys × {len(LAYERS)} modifier states, Space and Pashto exemplar coverage.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", type=Path, default=PROJECT / LAYOUT.decode())
    parser.add_argument("--xkb-root", type=Path, default=Path("/usr/share/X11/xkb"))
    args = parser.parse_args()
    verify(args.symbols, args.xkb_root)
