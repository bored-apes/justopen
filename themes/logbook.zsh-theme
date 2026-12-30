# every command gets the time and a line of its own, handy for scrolling back
PROMPT='%F{8}── %D{%a %H:%M:%S} ──%f %F{blue}%~%f${O_GIT:+ $o_fg[8]──%f $o_fg[green]$O_GIT$O_GIT_DIRTY%f}${O_TOOK:+ $o_fg[8]── took $O_TOOK%f}%(?.. %F{8}──%f %F{red}error %?%f)
%# '
