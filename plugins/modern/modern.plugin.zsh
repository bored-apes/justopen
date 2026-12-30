# uses the newer tools you have in place of the old ones: bat for reading, btop, dust, duf, lazygit (lg), lazydocker (ld)
(( $+commands[bat] )) && { alias catn='command cat' cat='bat --paging=never --style=plain'; export BAT_THEME=${BAT_THEME:-ansi} }
(( $+commands[batcat] && ! $+commands[bat] )) && alias bat=batcat
(( $+commands[fdfind] && ! $+commands[fd] )) && alias fd=fdfind   # its name on Debian and Ubuntu
(( $+commands[btop] )) && alias top=btop
(( $+commands[dust] )) && alias du=dust
(( $+commands[duf] )) && alias df=duf
(( $+commands[lazygit] )) && alias lg=lazygit
(( $+commands[lazydocker] )) && alias ld=lazydocker
(( $+commands[delta] )) && export GIT_PAGER=${GIT_PAGER:-delta}
