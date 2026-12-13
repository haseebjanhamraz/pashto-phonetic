"""A GTK text field for the isolated desktop typing test."""
import os
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import GdkX11, Gtk

runtime = Path(os.environ["XDG_RUNTIME_DIR"])
window = Gtk.Window(title="Pashto typing check")
entry = Gtk.Entry()
entry.set_size_request(420, 80)
window.add(entry)


def save_line(widget):
    with (runtime / "typed").open("a", encoding="utf-8") as output:
        print(widget.get_text(), file=output)
    widget.set_text("")


entry.connect("activate", save_line)
window.show_all()
window.present()
entry.grab_focus()
(runtime / "typing-xid").write_text(str(GdkX11.X11Window.get_xid(window.get_window())))
Gtk.main()
