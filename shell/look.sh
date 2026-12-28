# What `o look` saved, applied to a new window. Works in zsh and bash. The files hold ready-made terminal codes.
_o_look() {
  [ -t 1 ] || return 0
  case $TERM in dumb|linux) return 0 ;; esac
  local dir=$O_CONFIG/look file=$O_CONFIG/look/colors
  if [ -r "$dir/colors.dark" ] && [ "$(command defaults read -g AppleInterfaceStyle 2>/dev/null)" = Dark ]; then
    file=$dir/colors.dark
  fi
  [ ! -r "$file" ] || command cat "$file"
  _o_cursor=
  [ ! -r "$dir/cursor" ] || _o_cursor=$(command cat "$dir/cursor")
}
_o_look

# `o look start last`: only a brand new window, and only when it would have opened at home
if [ -r "$O_CONFIG/look/start" ]; then
  if [ "${SHLVL:-1}" = 1 ] && [ "$PWD" = "$HOME" ] && [ -r "$O_CONFIG/look/last" ]; then
    _o_last=$(command cat "$O_CONFIG/look/last")
    [ ! -d "$_o_last" ] || builtin cd -- "$_o_last" || :
    unset _o_last
  fi
fi
_o_keep_folder() { [ ! -r "$O_CONFIG/look/start" ] || printf '%s\n' "$PWD" > "$O_CONFIG/look/last"; }
