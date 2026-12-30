# vsmall, vgif, vmp3, vcut <from> <to>, vinfo: everyday video jobs with ffmpeg; the original stays
_o_ff() {   # $1 = result, rest = ffmpeg words
  (( $+commands[ffmpeg] )) || { print -u2 'this needs ffmpeg:  o install ffmpeg'; return 1 }
  local to=$1; shift
  ffmpeg -hide_banner -loglevel error -stats -n "$@" "$to" && print -r -- "$to  $(du -h -- "$to" | cut -f1)"
}
vsmall() { _o_ff "${${1:?which video?}:r}-small.mp4" -i "$1" -c:v libx264 -crf 28 -preset medium -c:a aac -b:a 128k -movflags +faststart }
vgif() { _o_ff "${${1:?which video?}:r}.gif" -i "$1" -vf "fps=12,scale=${2:-640}:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse" }
vmp3() { _o_ff "${${1:?which video?}:r}.mp3" -i "$1" -vn -q:a 2 }
vcut() { [[ -n $3 ]] || { print 'use: vcut 0:10 0:25 film.mp4'; return 1 }; _o_ff "${3:r}-cut.${3:e}" -ss $1 -to $2 -i "$3" -c copy }
vinfo() { ffprobe -v error -show_entries format=duration,size,bit_rate:stream=codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 "${1:?which video?}" }
