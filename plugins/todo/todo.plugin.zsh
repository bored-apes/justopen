# t <text> adds something to do, t lists it, td <number> ticks it off, tn is a reminder of the next one
: ${O_TODO:=$HOME/.todo}
t() {
  if (( $# )); then print -r -- "$*" >> $O_TODO; fi
  [[ -s $O_TODO ]] && command awk '{printf "%3d  %s\n", NR, $0}' $O_TODO || print 'nothing to do'
}
td() {
  [[ $1 == <1-> && -s $O_TODO ]] || { print 'use: td <number from t>'; return 1 }
  local -a all=("${(@f)$(<$O_TODO)}")
  (( $1 <= $#all )) || { print "there is no number $1"; return 1 }
  print -r -- "done: $all[$1]"; print -r -- "$(date +%Y-%m-%d) $all[$1]" >> $O_TODO.done
  all[$1]=(); if (( $#all )); then print -rl -- "${all[@]}" >| $O_TODO; else : >| $O_TODO; fi
}
tn() { [[ -s $O_TODO ]] && head -1 $O_TODO || print 'nothing to do' }
