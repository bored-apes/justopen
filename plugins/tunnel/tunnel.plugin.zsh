# tunnel <server> <port> brings a port of a server to this computer; tunnels lists them, untunnel <port> closes one
tunnel() {
  [[ -n $1 && $2 == <1-65535> && ${3:-1} == <1-65535> ]] || { print 'use: tunnel me@server 5432 [port here]'; return 1 }
  ssh -fN -o ExitOnForwardFailure=yes -L "127.0.0.1:${3:-$2}:127.0.0.1:$2" -- "$1" && print "localhost:${3:-$2} is now port $2 on $1"
}
tunnels() { ps -axo pid=,command= | awk '$2 ~ /(^|\/)ssh$/ && /-fN/ {print}' | grep . || print 'no tunnels open' }
untunnel() {
  local pid=$(ps -axo pid=,command= | awk -v want="127.0.0.1:${1:?which port?}:" '$2 ~ /(^|\/)ssh$/ && /-fN/ && index($0, want) {print $1; exit}')
  [[ -n $pid ]] && kill $pid && print "closed $1" || { print "no tunnel on port $1"; return 1 }
}
