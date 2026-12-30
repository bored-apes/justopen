# n <text> writes a line to today's notes, n shows them, n <word>? searches them all, ne opens them
: ${O_NOTES:=$HOME/notes}
n() {
  local today=$O_NOTES/$(date +%Y-%m-%d).md
  if (( ! $# )); then [[ -r $today ]] && cat -- $today || print "nothing yet today. Write one:  n call the bank"
  elif [[ $* == *\? ]]; then command grep -rin --include='*.md' -- "${${*}%\?}" $O_NOTES 2>/dev/null | sed "s|^$O_NOTES/||"
  else command mkdir -p -- $O_NOTES && print -r -- "- $(date +%H:%M) $*" >> $today; fi
}
alias n='noglob n'
ne() { command mkdir -p -- $O_NOTES && ${=EDITOR:-vi} $O_NOTES/$(date +%Y-%m-%d).md }
