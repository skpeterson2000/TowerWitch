#!/bin/bash
# The emoji on TowerWitch's labels and buttons, in place of empty boxes.
#
# A Pi that has the color emoji font still draws boxes, because the font
# is too far down the system's list of fallbacks for Qt 5 to reach. This
# puts one small font setting (fontconfig/75-emoji-fallback.conf) in this
# user's own font settings, which brings it forward. It asks for no
# password and changes nothing outside the user's home. It applies to
# every program this user starts, not only TowerWitch; delete the copy to
# undo it. Safe to run again: a setting already in place is left alone.
#
#   ./emoji_font.sh            put the setting in, if it is needed
#   ./emoji_font.sh --check    say what it would do and change nothing

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SETTING="$HERE/fontconfig/75-emoji-fallback.conf"
DEST="${XDG_CONFIG_HOME:-$HOME/.config}/fontconfig/conf.d"
COPY="$DEST/75-emoji-fallback.conf"
FONT="Noto Color Emoji"

if ! command -v fc-list >/dev/null 2>&1; then
    echo "⚠️  No fontconfig here (fc-list), so the emoji setting is left out"
    exit 0
fi
if ! fc-list : family | grep -q "$FONT"; then
    echo "⚠️  The emoji font is not installed, so labels show empty boxes"
    echo "   Install it with: sudo apt install fonts-noto-color-emoji"
    echo "   then run $0"
    exit 0
fi
if [ -f "$COPY" ] && cmp -s "$SETTING" "$COPY"; then
    echo "✅ Emoji font setting in place"
    exit 0
fi
if [ ! -f "$SETTING" ]; then
    echo "⚠️  $SETTING is missing from TowerWitch's folder; emoji setting left out"
    exit 0
fi
if [ "$1" = "--check" ]; then
    echo "Would copy $SETTING to $COPY"
    exit 0
fi
if mkdir -p "$DEST" && cp "$SETTING" "$COPY"; then
    fc-cache -f >/dev/null 2>&1
    echo "✅ Emoji font setting put in $COPY"
    echo "   (it applies to every program you start; delete that file to undo)"
else
    echo "⚠️  Could not write $COPY; labels will show empty boxes"
fi
exit 0
