# bak <file> keeps a dated copy next to it; baks <file> lists them; unbak <file> brings the newest back
bak() {
  (( $# )) || { print 'use: bak <file or folder>'; return 1 }
  local f to
  for f; do
    f=${f%/} to=$f.$(date +%Y%m%d-%H%M%S).bak
    [[ -e $f ]] || { print -u2 "bak: no such file: $f"; return 1 }
    [[ ! -e $to ]] || { print -u2 "bak: $to is already there"; return 1 }
    cp -Rp -- "$f" "$to" && print -r -- "$to"
  done
}
baks() { local -a all=(${1:+${1%/}}*.bak(NOn)); (( $#all )) && print -rl -- $all || print 'no copies here' }
unbak() {
  local f=${${1:?which file?}%/}
  local -a all=($f.<->-<->.bak(NOn))
  (( $#all )) || { print -u2 "unbak: no copy of $f"; return 1 }
  if [[ -e $f ]]; then bak "$f" >/dev/null || return; command rm -rf -- "$f"; fi   # what was there is kept as a copy too
  cp -Rp -- "$all[1]" "$f" && print -r -- "$f is back as it was in $all[1]"
}
