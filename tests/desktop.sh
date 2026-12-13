#!/bin/bash
# Run inside the isolated X11 display and D-Bus session created by CI.
set -eu
log="$XDG_RUNTIME_DIR/desktop.log"
trap 'if (( $? != 0 )); then cat "$XDG_RUNTIME_DIR/typed" 2>/dev/null || :; setxkbmap -query; tail -40 "$log"; fi' EXIT
if [[ "$DESKTOP" == GNOME ]]; then
    /usr/bin/python3 -c 'import gi; gi.require_version("GnomeDesktop", "3.0"); from gi.repository import GnomeDesktop; assert GnomeDesktop.XkbInfo().get_layout_info("pashto_phonetic")[0]'
    gsettings set org.gnome.shell welcome-dialog-last-shown-version '99.0'
    gsettings set org.gnome.desktop.interface enable-animations false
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
    kwriteconfig5 --file startkderc --group General --key systemdBoot false
    startplasma-x11 >"$log" 2>&1 &
    ready=org.kde.plasmashell
fi
gdbus wait --session --timeout 90 "$ready"
# A newly mapped window can precede the shell's initial overview.
sleep 4
xdotool key Escape
GDK_BACKEND=x11 /usr/bin/python3 tests/typing-window.py &
for attempt in {1..100}; do
    [[ -s "$XDG_RUNTIME_DIR/typing-xid" ]] && break
    sleep 0.1
done
window=$(cat "$XDG_RUNTIME_DIR/typing-xid")
xdotool windowraise "$window" mousemove --window "$window" 90 40 click 1
xdotool windowfocus --sync "$window"
echo 'Testing initial US layout'
/usr/bin/python3 tests/type-keys.py us
sleep 1
grep -qxF p "$XDG_RUNTIME_DIR/typed"
if [[ "$DESKTOP" == GNOME ]]; then
    gsettings set org.gnome.desktop.input-sources sources "[('xkb', 'pashto_phonetic')]"
else
    xdotool key Alt_L+Shift_L
fi
sleep 2
xdotool windowfocus --sync "$window"
echo 'Testing Pashto layout'
/usr/bin/python3 tests/type-keys.py pashto
sleep 1
cat "$XDG_RUNTIME_DIR/typed"
grep -qxF 'پښتو ې پِ' "$XDG_RUNTIME_DIR/typed"
