# every Oh My Zsh git shortcut, plus gs, gsave, gundo, gwhen, gtoday, gsize, gfixup, groot...
alias gs='git status -sb'                 # short status
alias gundo='git reset --soft HEAD~1'     # take back the last commit, keep the changes
alias gunstage='git restore --staged'
alias gdiscard='git restore'              # throw away changes in a file
alias gnow='git commit --amend --no-edit' # add what is staged to the last commit
alias gsave='git stash push --include-untracked --message'
alias gsaved='git stash list'
alias gpub='git push -u origin HEAD'      # first push of a new branch
alias gforce='git push --force-with-lease --force-if-includes'
alias gtoday='git log --since=midnight --oneline --no-merges'
alias gmine='git log --author="$(git config user.email)" --oneline -20'
alias glast='git show --stat HEAD'
alias gwords='git diff --word-diff=color' # changes word by word
alias gwho='git shortlog -sn --no-merges'
alias grecent="git for-each-ref --sort=-committerdate --count=15 --format='%(committerdate:relative)%09%(refname:short)' refs/heads"
alias gtags='git tag --sort=-creatordate'
alias gconflicts='git diff --name-only --diff-filter=U'
alias glsignored='git status --ignored --short'
alias gfiles='git diff-tree --no-commit-id --name-only -r'
alias gback='git switch -'
groot() { cd -- "$(git rev-parse --show-toplevel)" }
gnew() { git switch -c "${1:?name of the new branch?}" "${@:2}" }
gfixup() { git commit --fixup="${1:-HEAD}" && GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash "${1:-HEAD}~1" }
gwhen() { git log --follow --format='%ad  %an  %s' --date=short -- "${1:?which file?}" }
gsearch() { git log -S"${1:?which words?}" --oneline "${@:2}" }   # commits that added or removed these words
gsize() { git count-objects -vH | awk -F': ' '/^size-pack/ {print $2}' }
