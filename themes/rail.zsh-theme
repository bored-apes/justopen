# a coloured rail on the left: green when things went well, red when not
PROMPT='%(?.%F{green}.%F{red})▌%f %B%2~%b${O_GIT:+ $o_fg[8]·%f $O_GIT$o_fg[yellow]$O_GIT_DIRTY$O_GIT_SYNC%f}${O_TOOK:+ $o_fg[8]· $O_TOOK%f}
%(?.%F{green}.%F{red})▌%f '
