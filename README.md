# Pashto (Phonetic) keyboard for Linux

Pashto (Phonetic) is an XKB keyboard layout distributed as an APT-installable Debian package. It uses a QWERTY key arrangement with Normal, Shift, and Right Alt (AltGr) layers.

## Install and select the layout

Ubuntu 26.04 GNOME was the original preview target. Version 0.4.0 adds automated package checks for Ubuntu 22.04 LTS (Jammy) and 24.04 LTS (Noble). GNOME and KDE Plasma desktop-session checks on those releases are pending.

On Ubuntu 22.04 or 24.04, add the PPA once to receive this layout and future updates through APT.

```sh
sudo add-apt-repository ppa:kpcybers/pashto-phonetic
sudo apt update
sudo apt install pashto-phonetic
```

To install the standalone GitHub release, download the .deb and run this command from its directory.

```sh
sudo apt install ./pashto-phonetic_0.4.0_all.deb
```

Sign out and back in so the desktop reloads its XKB layout list.

- **GNOME** — Open **Settings → Keyboard → Input Sources** and look for **Pashto (Phonetic)**. Switch with **Super+Space** or run `pashto-gnome enable` as your desktop user. To confirm registration in your settings, run `gsettings get org.gnome.desktop.input-sources sources` and look for `('xkb', 'pashto_phonetic')`.
- **KDE Plasma** — Open **System Settings**, search for **Keyboard**, and go to **Layouts**. Enable **Configure layouts**, add **Pashto (Phonetic)**, and apply the changes. Use the layout switcher or the shortcut configured in Plasma.

## Keyboard layout

![Pashto phonetic keyboard with Normal, Shift, and AltGr labelled on each mapped key](docs/keyboard-layout.svg)

The guide uses US QWERTY labels for physical keys. Shift+AltGr gives the same output as AltGr. See [mapping.tsv](mapping.tsv) for Unicode names and code points, including invisible formatting characters.

Version 0.4.0 adds **AltGr+X** for ې, **AltGr+B** for گ, **AltGr+P** for ة, and **AltGr+.** for ◌ٌ. These characters were missing from the preview's coverage of the [Unicode CLDR Pashto and Pakistani Pashto main character sets](https://www.unicode.org/cldr/charts/49/summary/ps.html).

## Remove the package

On GNOME, run `pashto-gnome disable` as each user who enabled the layout. On KDE Plasma, remove it from the **Layouts** list. Then run `sudo apt remove pashto-phonetic`.

The package owns its symbols file and manages a marked entry in the system XKB `evdev.xml` registry. A dpkg trigger restores the entry after an XKB data update. The registry checksum differs from the pristine XKB data package while the layout is installed. Uninstalling removes the marked entry.

During upgrades from the old custom-slot preview, the package releases the slot only if it is a symlink to this layout. GNOME migrates that input source once per user and preserves earlier opt-outs. If the old symlink is already missing, review any generic custom source manually. Empty or locked input-source lists require manual setup.

## Build and verify

```sh
/usr/bin/python3 -B test-gnome.py
/usr/bin/python3 -B scripts/check-keymap.py
/usr/bin/python3 -B scripts/draw-layout.py --check
dpkg-buildpackage -A -us -uc
```

The GNOME check needs Python GI and the GNOME desktop schemas. The keymap check needs `libxkbcommon0` and `xkb-data`. It compiles the layout and verifies all four modifier states against the published mapping, including the expected empty outputs. It also checks coverage of the CLDR Pashto main character sets. If you edit `mapping.tsv`, regenerate the guide with `python3 scripts/draw-layout.py`.

GitHub Actions builds one architecture-independent package and tests its APT install, XKB data refresh, and purge on Ubuntu 22.04, 24.04, and 26.04. A pushed version tag matching the Debian package version, such as `v0.4.0`, creates a draft GitHub release after the package tests pass. Review the desktop compatibility results before publishing. For a signed source upload to a PPA, prepare a release changelog for the target Ubuntu series and build with `dpkg-buildpackage -S -sa`.

Licensed under the [MIT License](LICENSE).
