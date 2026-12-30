# tells you when there is a shorter way: type  git status  and it says  gst
_o_tip() {
  local typed=${1%%[[:space:]]#} best= k v
  [[ $typed == *[\;\|\&\$\`\(]* || -z $typed ]] && return
  for k v in ${(kv)aliases}; do
    [[ $k != _ && $v == *\ * && $#k -lt $#v && ( $typed == $v || $typed == $v\ * ) && ${typed%% *} != $k ]] || continue
    [[ -z $best || $#v -gt $#aliases[$best] || ( $#v -eq $#aliases[$best] && $#k -lt $#best ) ]] && best=$k
  done
  [[ -z $best ]] || print -Pr -- "%F{8}shorter: %F{cyan}${best//\%/%%}%F{8} is ${aliases[$best]//\%/%%}%f"
}
[[ -o interactive ]] && add-zsh-hook preexec _o_tip
