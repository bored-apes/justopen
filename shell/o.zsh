# justopen - zsh integration. Sourced from ~/.zshrc by `o setup`.
# With Oh My Zsh loaded it only adds things on top. Without it, it sets up the whole shell.
[[ -n $ZSH_VERSION ]] || return 0

typeset -g O_HOME=${${(%):-%x}:a:h:h}   # not :A, so Homebrew's stable link stays
typeset -g O_CONFIG=${O_CONFIG:-$HOME/.config/o}
typeset -g O_CACHE=${XDG_CACHE_HOME:-$HOME/.cache}/o
zmodload zsh/datetime zsh/system
autoload -Uz add-zsh-hook

# Is the real Oh My Zsh running? Our own `omz` command (see below) doesn't count.
typeset -g _o_companion=0
(( $+functions[omz] && ! ${+_o_omz_command} )) && _o_companion=1

# ---------- git status for prompts ----------
# Sets O_GIT (branch), O_GIT_DIRTY and O_GIT_SYNC.
_o_git() {
  typeset -g O_GIT= O_GIT_DIRTY= O_GIT_SYNC=
  local line ab
  local -a lines
  lines=(${(f)"$(GIT_OPTIONAL_LOCKS=0 command git status --porcelain=v2 --branch 2>/dev/null)"})
  for line in $lines; do
    case $line in
      '# branch.oid '*)  [[ -n $O_GIT ]] || O_GIT=${${line#\# branch.oid }[1,7]} ;;
      '# branch.head (detached)') ;;
      '# branch.head '*) O_GIT=${line#\# branch.head } ;;
      '# branch.ab '*)   ab=${line#\# branch.ab }
                         [[ $ab == +0\ * ]] || O_GIT_SYNC+="↑${${ab%% *}#+}"
                         [[ $ab == *\ -0 ]] || O_GIT_SYNC+="↓${ab##*-}" ;;
      '#'*) ;;
      *) O_GIT_DIRTY='*'; break ;;
    esac
  done
  O_GIT=${O_GIT//\%/%%}   # a branch name must never be read as prompt codes
}

# The same, without making you wait: small projects answer at once, big ones fill in a moment later.
_o_git_soon() {
  if [[ -n $_o_git_fd ]]; then   # an older question that nobody needs the answer to any more
    zle -F $_o_git_fd 2>/dev/null
    exec {_o_git_fd}<&-
    [[ -z $_o_git_pid ]] || kill -TERM ${${options[monitor]/on/-}/off/}$_o_git_pid 2>/dev/null
  fi
  typeset -g _o_git_fd= _o_git_pid=
  [[ $_o_git_dir == $PWD ]] || typeset -g O_GIT= O_GIT_DIRTY= O_GIT_SYNC= _o_git_dir=$PWD
  exec {_o_git_fd}< <(_o_git; print -r -- "$O_GIT"$'\t'"$O_GIT_DIRTY"$'\t'"$O_GIT_SYNC")
  _o_git_pid=$sysparams[procsubstpid]
  _o_git_take $_o_git_fd 0.03 || zle -F $_o_git_fd _o_git_late
}
_o_git_take() {   # $1 = where the answer comes from, $2 = how long to wait for it
  local line
  if ! IFS= read -r ${2:+-t} ${2:+$2} -u $1 line; then [[ -z $2 ]] && _o_git_fd=; return 1; fi
  exec {1}<&-
  _o_git_fd= _o_git_pid=
  local -a parts=("${(@ps:\t:)line}")
  typeset -g O_GIT=$parts[1] O_GIT_DIRTY=$parts[2] O_GIT_SYNC=$parts[3]
}
_o_git_late() {
  local before=$O_GIT$O_GIT_DIRTY$O_GIT_SYNC
  zle -F $1
  _o_git_take $1 || { exec {1}<&-; return }
  [[ $before == $O_GIT$O_GIT_DIRTY$O_GIT_SYNC ]] || { zle .reset-prompt; zle -R }
}

# ---------- how long the last command took ----------
_o_preexec() { typeset -gF _o_started=$EPOCHREALTIME }
_o_precmd() {
  typeset -g O_TOOK=
  if (( ${_o_started:-0} )); then
    local -i s=$(( EPOCHREALTIME - _o_started ))
    if (( s >= 3600 )); then O_TOOK="$(( s / 3600 ))h$(( s % 3600 / 60 ))m"
    elif (( s >= 60 )); then O_TOOK="$(( s / 60 ))m$(( s % 60 ))s"
    elif (( s >= 3 )); then O_TOOK="${s}s"; fi
  fi
  _o_started=0
  if [[ -o zle && -t 0 ]]; then _o_git_soon; else _o_git; fi
}

# Colours usable inside ${...}, where %F{red} would end the braces early: $o_fg[red] $o_bg[4]
typeset -gA o_fg o_bg
_o_load_theme() {   # $1 = theme file
  local c
  for c in black red green yellow blue magenta cyan white {0..255}; do o_fg[$c]="%F{$c}" o_bg[$c]="%K{$c}"; done
  setopt prompt_subst
  add-zsh-hook preexec _o_preexec
  add-zsh-hook precmd _o_precmd
  source "$1"
}

# ---------- finding plugins and themes ----------
# omz/ holds the plugins, themes and helpers of Oh My Zsh. Yours come first, then theirs, then ours.
typeset -g _o_omz=$O_HOME/omz
_o_theirs() {   # other places with an Oh My Zsh: your own copy, or the one `o` fetched
  reply=($O_OMZ(N) $HOME/.oh-my-zsh(N) $O_CONFIG/vendor/ohmyzsh(N))
}
_o_plugin_dirs() {   # $1 = name; sets reply. Where both have a plugin, ours adds to theirs.
  local name=$1 root
  local -a reply_ theirs
  _o_theirs; theirs=($reply)
  if [[ $name != omz/* ]]; then
    for root in $ZSH_CUSTOM/plugins $O_CONFIG/plugins; do
      [[ -d $root/$name ]] && { reply=($root/$name); return 0 }
    done
  fi
  for root in ${^theirs}/custom/plugins $_o_omz/plugins ${^theirs}/plugins; do
    [[ -d $root/${name#omz/} ]] && { reply_=($root/${name#omz/}); break }
  done
  [[ $name != omz/* && -d $O_HOME/plugins/$name ]] && reply_+=($O_HOME/plugins/$name)
  reply=($reply_)
  (( $#reply ))
}
_o_find_theme() {   # sets REPLY to the file. A theme from ZSH_THEME means theirs first, like it always did.
  local name=$1 root
  local -a reply roots mine=($O_CONFIG/themes $O_HOME/themes)
  _o_theirs
  local -a theirs=($ZSH_CUSTOM $ZSH_CUSTOM/themes ${^reply}/custom/themes $_o_omz/themes ${^reply}/themes)
  case $name in
    o/*)   roots=($mine) name=${name#o/} ;;
    omz/*) roots=($theirs) name=${name#omz/} ;;
    *)     if [[ -n $2 ]]; then roots=($theirs $mine); else roots=($mine $theirs); fi ;;
  esac
  for root in $roots; do [[ -r $root/$name.zsh-theme ]] && { REPLY=$root/$name.zsh-theme; return 0 }; done
  return 1
}
_o_use_theme() {
  local REPLY
  _o_find_theme $1 $2 || { print -u2 "o: no theme called '$1' (o theme list)"; return 1 }
  if [[ $REPLY == ($O_HOME/themes|$O_CONFIG/themes)/* ]]; then _o_load_theme $REPLY; else setopt prompt_subst; source $REPLY; fi
}

# Their files, with  zstyle ':omz:plugins:git' aliases no  and the like still working
_o_source() {   # $1 = file, $2 = lib:name or plugins:name
  if zstyle -T ":omz:$2" aliases; then source $1; return; fi
  local -A before=("${(@kv)aliases}") before_global=("${(@kv)galiases}")
  source $1
  aliases=("${(@kv)before}") galiases=("${(@kv)before_global}")
}
_o_load_helpers() {
  local f
  for f in $ZSH/lib/*.zsh; do
    case ${f:t:r} in compfix|diagnostics) continue ;; esac
    [[ -r $ZSH_CUSTOM/lib/${f:t} ]] && f=$ZSH_CUSTOM/lib/${f:t}
    _o_source $f lib:${f:t:r}
  done
  autoload -Uz omz_diagnostic_dump
}

# `o theme preview` only needs the prompt, drawn with sample values
if [[ -n $O_PREVIEW ]]; then
  ZSH=$_o_omz ZSH_CUSTOM=$O_CONFIG ZSH_CACHE_DIR=$O_CACHE/omz SHORT_HOST=${HOST/.*/}
  autoload -Uz colors && colors
  if [[ $O_THEME_FILE == ($O_HOME|$O_CONFIG)/themes/* ]]; then
    _o_load_theme $O_THEME_FILE
    O_GIT=main O_GIT_DIRTY='*' O_GIT_SYNC='↑1' O_TOOK=4s
  else
    compdef() { : }
    zstyle ':omz:alpha:lib:git' async-prompt no
    _o_load_helpers 2>/dev/null
    (( COLUMNS > 0 )) || COLUMNS=80   # some themes measure the window
    [[ $O_THEME_FILE == */emotty.zsh-theme ]] && for _o_f in emoji emotty; do source $ZSH/plugins/$_o_f/$_o_f.plugin.zsh; done
    setopt prompt_subst
    source $O_THEME_FILE 2>/dev/null
    for _o_f in $precmd_functions; do [[ $_o_f == (_omz|omz)_* ]] || $_o_f; done >/dev/null 2>&1
  fi
  PROMPT=${(e)PROMPT}
  return 0
fi

[[ -o interactive ]] || return 0
[[ -d $O_CACHE ]] || command mkdir -p $O_CACHE
[[ -d $O_CONFIG ]] || command mkdir -p $O_CONFIG
typeset -U path fpath
path=($O_HOME/bin $path)

# ---------- what to load ----------
# From `o plugin` and `o theme`, and from plugins=(...) and ZSH_THEME in .zshrc
typeset -ga _o_plugins=()
[[ -r $O_CONFIG/enabled ]] && _o_plugins=(${(f)"$(<$O_CONFIG/enabled)"})
typeset -g _o_theme= _o_theme_from=
if (( ! _o_companion )); then
  [[ ${(t)plugins} == array* ]] && _o_plugins=(${(u)plugins} ${_o_plugins:|plugins})
  if (( ${+ZSH_THEME} )); then _o_theme=$ZSH_THEME _o_theme_from=zshrc; fi
fi
[[ -z $_o_theme_from && -r $O_CONFIG/theme ]] && _o_theme=$(<$O_CONFIG/theme)

if (( ! _o_companion )); then
  [[ -n $ZSH_CUSTOM ]] || { [[ -n $ZSH && $ZSH != $_o_omz && -d $ZSH/custom ]] && ZSH_CUSTOM=$ZSH/custom || ZSH_CUSTOM=$O_CONFIG }
  ZSH=$_o_omz
  : ${ZSH_CACHE_DIR:=$O_CACHE/omz}
  [[ -d $ZSH_CACHE_DIR/completions ]] || command mkdir -p $ZSH_CACHE_DIR/completions
  fpath=($ZSH_CUSTOM/functions(N) $ZSH_CUSTOM/completions(N) $ZSH_CACHE_DIR/completions $fpath)
fi

typeset -ga reply
for _o_f in $_o_plugins; do
  _o_plugin_dirs $_o_f && fpath=($reply $fpath)
done
fpath=($O_HOME/shell/completions $fpath)

# ---------- full shell setup, only when nothing else did it ----------
if (( ! _o_companion )); then
  # The name this computer has on the network; asking takes a while, so it is remembered
  SHORT_HOST=${HOST/.*/}
  if [[ $OSTYPE == darwin* ]]; then
    if [[ -r $O_CACHE/host && ${${(f)"$(<$O_CACHE/host)"}[1]} == $HOST ]]; then SHORT_HOST=${${(f)"$(<$O_CACHE/host)"}[2]}
    else SHORT_HOST=$(scutil --get LocalHostName 2>/dev/null) || SHORT_HOST=${HOST/.*/}; print -rl -- $HOST $SHORT_HOST >| $O_CACHE/host; fi
  fi

  autoload -Uz colors && colors
  zmodload zsh/complist
  autoload -Uz compinit
  # Completions are remembered until one of their folders changes, so a tool you just installed works in the next window
  : ${ZSH_COMPDUMP:=$O_CACHE/zcompdump-$ZSH_VERSION}
  () {
    zmodload -F zsh/stat b:zstat; zmodload zsh/datetime
    local dir now=$O_HOME
    local -i newest=0 start=EPOCHSECONDS
    local -a at
    for dir in $fpath $O_HOME/VERSION $O_HOME/omz/COMMIT; do
      # our own folders only change with a new version (and get compiled files, which mean nothing here)
      if [[ $dir == $O_HOME/*/* && $dir != */COMMIT ]]; then now+=$'\n'$dir
      else zstat -A at +mtime -- $dir 2>/dev/null && { now+=$'\n'"$dir $at"; (( at[1] > newest )) && newest=at[1] }; fi
    done
    if [[ -r $ZSH_COMPDUMP && -r $ZSH_COMPDUMP.for && "$(<$ZSH_COMPDUMP.for)" == $now ]]; then
      compinit -C -d $ZSH_COMPDUMP
    else
      command rm -f $ZSH_COMPDUMP $ZSH_COMPDUMP.zwc
      if [[ $ZSH_DISABLE_COMPFIX == true ]]; then compinit -u -d $ZSH_COMPDUMP; else compinit -i -d $ZSH_COMPDUMP; fi
      # times are in whole seconds, so a folder that changed just now could change again unseen: look again next time
      command rm -f $ZSH_COMPDUMP.for
      [[ -r $ZSH_COMPDUMP ]] && (( newest < start )) && { zcompile -R -- $ZSH_COMPDUMP.zwc $ZSH_COMPDUMP; print -r -- $now >| $ZSH_COMPDUMP.for } 2>/dev/null
    fi
  }

  _o_load_helpers

  # On top of that: headings and colours in the completion menu, Option with arrows, a longer memory
  zstyle ':completion:*' group-name ''
  zstyle ':completion:*:descriptions' format '%F{8}%d%f'
  zstyle ':completion:*' list-colors ${(s.:.)LS_COLORS}
  export CLICOLOR=1
  setopt hist_ignore_space hist_verify
  for _o_f in emacs viins; do
    bindkey -M $_o_f '^[[1;3C' forward-word; bindkey -M $_o_f '^[[1;3D' backward-word
    bindkey -M $_o_f '^[[H' beginning-of-line; bindkey -M $_o_f '^[[F' end-of-line
    bindkey -M $_o_f '^[OA' up-line-or-beginning-search; bindkey -M $_o_f '^[OB' down-line-or-beginning-search
  done
fi

# ---------- the o command itself ----------
o() {
  case $1 in
    cd)     shift; local d; d=$($O_HOME/bin/o _path "$@") && builtin cd -- "$d" ;;
    mkcd)   [[ -n $2 ]] || { print -u2 'o: use it like: o mkcd <name>'; return 1 }
            command mkdir -p -- "$2" && builtin cd -- "$2" ;;
    alias)  if [[ -n $2 ]]; then builtin alias | command grep -i -- "$2"; else builtin alias; fi ;;
    reload) if [[ -o login ]]; then exec zsh -l; else exec zsh; fi ;;
    plugin) if [[ $2 != load ]]; then ZSH_CUSTOM=$ZSH_CUSTOM $O_HOME/bin/o "$@"; return; fi   # only for this window
            local p; for p in ${@[3,-1]}; do
              local -a reply; _o_plugin_dirs $p && fpath=($reply $fpath)
              _o_load_plugin $p || return
            done
            (( ! $+functions[compinit] )) || compinit -D -i ;;
    theme)  if [[ $2 == use && -n $3 ]]; then _o_use_theme $3; else ZSH_CUSTOM=$ZSH_CUSTOM $O_HOME/bin/o "$@"; fi ;;
    *)      $O_HOME/bin/o "$@" ;;
  esac
}
alias o='noglob o'   # so  o calc 2*3  and  o https://x.com/?q=1  need no quotes

# ---------- the window: colours, cursor, finished commands (o look) ----------
source $O_HOME/shell/look.sh
_o_window_preexec() {
  typeset -gF _o_ran_at=$EPOCHREALTIME
  typeset -g _o_ran=${${(z)1}[1]:t}
  (( _o_marks )) && print -n '\e]133;C\a'
}
_o_window_precmd() {
  local code=$? limit
  if (( ${_o_ran_at:-0} )); then
    (( _o_marks )) && print -n "\e]133;D;$code\a"
    if [[ -r $O_CONFIG/look/notify && $_o_ran != (vi|vim|nvim|nano|emacs|less|more|man|top|htop|ssh|tmux|screen|o|fg|zsh|bash|claude|python3) ]]; then
      limit=$(<$O_CONFIG/look/notify)
      [[ $limit == <1-> ]] && (( EPOCHREALTIME - _o_ran_at >= limit )) &&
        ( $O_HOME/bin/o _finished $(( EPOCHREALTIME - _o_ran_at )) $code "$_o_ran" >/dev/null 2>&1 & )
    fi
  fi
  _o_ran_at=0
  (( _o_marks )) && print -n '\e]133;A\a'
  [[ -z $_o_cursor ]] || print -rn -- $_o_cursor
  return $code
}
# Marks around each command let a terminal jump between prompts. Skipped when the terminal adds its own.
typeset -gi _o_marks=0
[[ -t 1 && $TERM != (dumb|linux) && -z $TMUX$GHOSTTY_SHELL_FEATURES$GHOSTTY_RESOURCES_DIR$ITERM_SHELL_INTEGRATION_INSTALLED$KITTY_WINDOW_ID$VSCODE_INJECTION && $TERM_PROGRAM != (WarpTerminal|vscode) ]] && _o_marks=1
add-zsh-hook preexec _o_window_preexec
if [[ -t 1 && $TERM != (dumb|linux) ]]; then precmd_functions=(_o_window_precmd $precmd_functions); fi
add-zsh-hook chpwd _o_keep_folder

# remember visited folders, for `o cd`
_o_visit() { [[ $PWD == $HOME || $PWD == / ]] || print -r -- "$PWD" >>| $O_CONFIG/dirs }
add-zsh-hook chpwd _o_visit

(( $+functions[compdef] )) && { autoload -Uz _o; compdef _o o }

# The commands people know from Oh My Zsh
if (( ! _o_companion )); then
  typeset -g _o_omz_command=1
  omz() {
    case "$1 $2" in
      'plugin list')  shift 2; o plugin list all "$@" ;;
      'theme list')   o theme list all ;;
      'plugin load'|'theme use'|plugin\ *|theme\ *|update\ *|reload\ *|changelog\ *|version\ *) o "$@" ;;
      diagnose\ *|doctor\ *) o doctor ;;
      *) print 'omz plugin list|info|enable|disable|load, omz theme list|set|use, omz update, reload, changelog, version'
         print 'These run justopen. For everything else type:  o help' ;;
    esac
  }
  uninstall_oh_my_zsh() { print 'justopen is running your shell. To go back:  o switch back' }
  (( $+functions[compdef] )) && compdef omz=o
fi

# ---------- plugins, theme, your own files ----------
_o_load_plugin() {
  local dir name=${1:t} found=
  local -a reply
  _o_plugin_dirs $1 || { print -u2 "o: plugin '$1' is missing (o plugin disable $1)"; return 1 }
  for dir in $reply; do
    [[ -r $dir/$name.plugin.zsh ]] || continue
    if [[ $dir == $O_HOME/plugins/* ]]; then source $dir/$name.plugin.zsh; else _o_source $dir/$name.plugin.zsh plugins:$name; fi
  done
}
# highlighting has to come last to see every other key binding
for _o_f in ${_o_plugins:#*syntax-highlighting}; do _o_load_plugin $_o_f; done
if (( ! _o_companion )); then
  for _o_f in $ZSH_CUSTOM/*.zsh(N); do source $_o_f; done
fi

case $_o_theme in
  ''|none) ;;
  random)
    if [[ -n $_o_theme_from ]]; then source $_o_omz/themes/random.zsh-theme
    else _o_f=($O_HOME/themes/*.zsh-theme(N) $O_CONFIG/themes/*.zsh-theme(N)); _o_load_theme $_o_f[RANDOM%$#_o_f+1]; fi ;;
  *)
    if ! _o_find_theme $_o_theme $_o_theme_from; then print -u2 "o: no theme called '$_o_theme' (o theme list)"
    elif [[ $REPLY == ($O_HOME|$O_CONFIG)/themes/* ]]; then _o_load_theme $REPLY
    else setopt prompt_subst; source $REPLY; fi ;;   # not inside a function: many themes count on their  local  staying
esac

for _o_f in $O_CONFIG/custom/*.zsh(N); do source $_o_f; done
for _o_f in ${(M)_o_plugins:#*syntax-highlighting}; do _o_load_plugin $_o_f; done

# ---------- updates ----------
_o_update_check() {
  local last=0 mode=remind days=14 today=$(( EPOCHSECONDS / 86400 ))
  [[ -r $O_CONFIG/last_update ]] && last=$(<$O_CONFIG/last_update)
  if [[ -r $O_CONFIG/update_mode ]]; then mode=$(<$O_CONFIG/update_mode)
  else   # what .zshrc said for Oh My Zsh counts too
    zstyle -s ':omz:update' mode mode
    [[ $DISABLE_AUTO_UPDATE == true ]] && mode=off
    [[ $DISABLE_UPDATE_PROMPT == true ]] && mode=auto
  fi
  zstyle -s ':omz:update' frequency days || days=${UPDATE_ZSH_DAYS:-14}
  [[ $mode != (off|disabled) && $last == <-> && $days == <-> ]] || return 0
  (( last && EPOCHSECONDS - last > days * 86400 )) || return 0
  if [[ $mode == auto ]]; then
    # One window tries, once a day. mkdir works for exactly one of them, and a failed try waits for tomorrow.
    command mkdir $O_CACHE/update-$today 2>/dev/null || return 0
    command rm -rf $O_CACHE/update-*~$O_CACHE/update-$today(N/)
    ( $O_HOME/bin/o update >| $O_CACHE/update.log 2>&1 & )
  else
    print "o: it's been a while. Get the latest with:  o update"
  fi
}
() { setopt local_options extended_glob; _o_update_check }

# ---------- a faster start next time ----------
# zsh reads compiled files much quicker. Made once, in the background, by a clean zsh so nothing of yours ends up in them.
() {
  local f
  local -a todo
  for f in $O_HOME/shell/{o.zsh,look.sh} $O_HOME/omz/lib/*.zsh $O_HOME/omz/plugins/${^_o_plugins}/*.plugin.zsh(N); do
    [[ $f.zwc -nt $f ]] || todo+=($f)
  done
  (( $#todo )) && [[ -w $O_HOME/omz/lib && -w $O_HOME/shell ]] || return 0
  ( command zsh -fc 'for f; do zcompile -U -- $f.$$ $f && command mv -f -- $f.$$.zwc $f.zwc; done' zsh $todo >/dev/null 2>&1 & )
}
unset _o_f
unfunction _o_update_check
