# shows what is in a folder when you enter it (long folders are cut short)
_o_autols() {
  local -a all=(*(N))
  (( $#all )) || return 0
  if (( $#all > 60 )); then print -P "%F{8}$#all things in here%f"; else ls; fi
}
[[ -o interactive ]] && add-zsh-hook chpwd _o_autols
