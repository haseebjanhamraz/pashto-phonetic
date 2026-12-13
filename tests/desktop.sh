#!/bin/bash
# Run inside the isolated X11 display and D-Bus session created by CI.
set -eu
log="$XDG_RUNTIME_DIR/desktop.log"
trap 'if (( $? != 0 )); then tail -100 "$log"; fi' EXIT
if [[ "$DESKTOP" == GNOME ]]; then
    /usr/bin/python3 -c 'import gi; gi.require_version("GnomeDesktop", "3.0"); from gi.repository import GnomeDesktop; assert GnomeDesktop.XkbInfo().get_layout_info("pashto_phonetic")[0]'
    gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'us'), ('xkb', 'pashto_phonetic')]"
    gsettings set org.gnome.desktop.wm.keybindings switch-input-source "['<Super>space']"
    gnome-shell --x11 --replace >"$log" 2>&1 &
    ready=org.gnome.Shell
else
    mkdir -p "$XDG_CONFIG_HOME"
    cat > "$XDG_CONFIG_HOME/kxkbrc" <<'CONFIG'
[Layout]
Use=true
LayoutList=us,pashto_phonetic
Options=grp:alt_shift_toggle
ResetOldOptions=true
CONFIG
    startplasma-x11 >"$log" 2>&1 &
    ready=org.kde.plasmashell
fi
gdbus wait --session --timeout 90 "$ready"
xterm -u8 -T PashtoTypingCheck -e bash -c 'cat > "$XDG_RUNTIME_DIR/typed"' &
window=$(timeout 30 xdotool search --sync --onlyvisible --name '^PashtoTypingCheck$' | head -1)
xdotool key Escape
xdotool windowactivate --sync "$window"
# Numeric X11 keycodes exercise physical keys independently of their current symbols.
xdotool key 33 Return
for attempt in {1..20}; do
    grep -qxF p "$XDG_RUNTIME_DIR/typed" 2>/dev/null && break
    sleep 0.5
done
grep -qxF p "$XDG_RUNTIME_DIR/typed"
if [[ "$DESKTOP" == GNOME ]]; then
    xdotool key Super_L+space
else
    xdotool key Alt_L+Shift_L
fi
sleep 1
xdotool windowactivate --sync "$window"
xdotool key 33 keydown 50 key 24 keyup 50 key 28 25 space keydown 108 key 53 keyup 108 key space 33 keydown 50 key 59 keyup 50 key Return
for attempt in {1..20}; do
    grep -qxF 'پښتو ې پِ' "$XDG_RUNTIME_DIR/typed" && break
    sleep 0.5
done
cat "$XDG_RUNTIME_DIR/typed"
grep -qxF 'پښتو ې پِ' "$XDG_RUNTIME_DIR/typed"
