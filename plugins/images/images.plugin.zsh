# imgsize, imgfit <pixels>, imgto <jpg|png|...>: work on pictures; the original stays
_o_img() {   # $1 = where the result goes, rest = what to do. sips comes with every Mac, magick is used elsewhere
  [[ ! -e $1 ]] || { print -u2 "$1 is already there"; return 1 }
}
imgsize() {
  local f; for f; do
    if (( $+commands[sips] )); then print -r -- "$f  $(sips -g pixelWidth -g pixelHeight -- "$f" | awk '/pixel/ {printf "%s%s", s, $2; s=" x "}')"
    else print -r -- "$f  $(magick identify -format '%w x %h' "$f")"; fi
  done
}
imgfit() {
  [[ $1 == <1-> && -n $2 ]] || { print 'use: imgfit 1200 photo.jpg ...'; return 1 }
  local px=$1 f to; shift
  for f; do
    to=${f:r}-$px.${f:e}; _o_img "$to" || return
    if (( $+commands[sips] )); then sips -Z $px "$f" --out "$to" >/dev/null; else magick "$f" -resize ${px}x$px\> "$to"; fi && print -r -- "$to"
  done
}
imgto() {
  [[ -n $2 ]] || { print 'use: imgto jpg picture.heic ...'; return 1 }
  local kind=$1 f to; shift
  for f; do
    to=${f:r}.$kind; _o_img "$to" || return
    if (( $+commands[sips] )); then sips -s format ${${kind/#%jpg/jpeg}/#%tif/tiff} "$f" --out "$to" >/dev/null; else magick "$f" "$to"; fi && print -r -- "$to"
  done
}
