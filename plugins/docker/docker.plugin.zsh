# every Oh My Zsh docker shortcut, plus dk, dcu, dcd, dsh <container>, dfree
alias dk=docker dpa='docker ps -a' di='docker images' dl='docker logs -f'
alias dcu='docker compose up -d' dcd='docker compose down'
alias dfree='docker system df'
dsh() { docker exec -it "${1:?which container?}" sh -c 'command -v bash >/dev/null && exec bash || exec sh' }
