#!/data/data/com.termux/files/usr/bin/bash
# usage: collect_whatsapp.sh mark            -> remember "now"
#        collect_whatsapp.sh copy <destdir>  -> copy WhatsApp videos/images downloaded since the mark, then move the mark
M=/storage/emulated/0/Android/media/com.whatsapp/WhatsApp/Media
MARK=${MARK:-$HOME/.reel_wa_mark}
case $1 in
  mark) touch "$MARK"; echo "marked $(date +%T)";;
  copy) D=${2:?dest}; mkdir -p "$D"; NEW=$MARK.new; touch "$NEW"
        find "$M/WhatsApp Video" "$M/WhatsApp Images" -maxdepth 2 -type f -newer "$MARK" ! -name '.nomedia' \
          \( -iname '*.mp4' -o -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.mov' \) \
          -exec cp -n {} "$D/" \; -print | wc -l
        mv "$NEW" "$MARK"
        cd "$D" && for f in *; do printf '%s %s\n' "$f" "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height:format=duration -of csv=p=0:s=x "$f" | tr '\n' ' ')"; done;;
  *) echo "usage: $0 mark | copy <dest>"; exit 1;;
esac
