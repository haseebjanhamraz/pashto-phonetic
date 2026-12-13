"""Send physical X11 keystrokes to the focused test terminal on the CI display."""
import sys

from Xlib import X, display
from Xlib.ext import xtest

connection = display.Display()
# On a PC105 keyboard these are P, Shift+Q, T, W, Space, AltGr+X,
# Space, P and Shift+comma. The second word tests the new AltGr mapping.
chords = [(33,)] if sys.argv[1] == "us" else [
    (33,), (50, 24), (28,), (25,), (65,), (108, 53), (65,), (33,), (50, 59)
]
for chord in [*chords, (36,)]:
    for key in chord:
        xtest.fake_input(connection, X.KeyPress, key)
    for key in reversed(chord):
        xtest.fake_input(connection, X.KeyRelease, key)
connection.sync()
