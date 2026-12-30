# every Oh My Zsh history shortcut, plus hstats: what you type most
hstats() { fc -ln 1 | awk '{c[$1]++} END {for (k in c) print c[k], k}' | sort -rn | head -${1:-15} }
