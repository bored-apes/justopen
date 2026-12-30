# folder, branch and state on lines of their own
PROMPT='%F{cyan}%~%f${O_GIT:+
$o_fg[8]├%f $o_fg[magenta]$O_GIT%f$o_fg[yellow]${O_GIT_DIRTY:+ changed}$O_GIT_SYNC%f}
%F{8}└%f %(?.%F{green}.%F{red})❯%f '
RPROMPT='${O_TOOK:+$o_fg[8]$O_TOOK%f}'
