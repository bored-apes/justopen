# you type on the left, everything else sits on the right
PROMPT='%(?.%F{cyan}.%F{red})❯%f '
RPROMPT='%F{blue}%3~%f${O_GIT:+ $o_fg[magenta]$O_GIT$O_GIT_DIRTY$O_GIT_SYNC%f}${O_TOOK:+ $o_fg[8]$O_TOOK%f} %F{8}%T%f'
