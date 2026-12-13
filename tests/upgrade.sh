#!/bin/bash
set -eu
sources="[('xkb', 'us'), ('xkb', 'gb')]"
schema=org.gnome.desktop.input-sources
gsettings set "$schema" sources "$sources"
pashto-gnome auto
before=$(gsettings get "$schema" sources)
test "$before" = "[('xkb', 'us'), ('xkb', 'gb'), ('xkb', 'pashto_phonetic')]"
sudo apt-get install -y ./dist/*.deb
test "$(dpkg-query -W -f='${Version}' pashto-phonetic)" = "$(dpkg-deb -f ./dist/*.deb Version)"
pashto-gnome auto
test "$(gsettings get "$schema" sources)" = "$before"
