#!/bin/sh
# Refreshes omz/: the plugins, themes and helpers of Oh My Zsh that come with justopen.
#   tools/omz.sh <folder with an Oh My Zsh checkout>
# Left out: pictures, docs, tests, and four plugins under the GPL, which o fetches when somebody turns them on.
set -eu
src=$(cd "${1:?which folder?}" && pwd)
cd "$(dirname "$0")/.."
rm -rf omz
mkdir omz
cp "$src/LICENSE.txt" omz/LICENSE.txt
cp -RL "$src/lib" "$src/plugins" "$src/themes" omz/
for p in gitfast pass iterm2 term_tab; do rm -rf "omz/plugins/$p"; done
rm -rf omz/lib/tests omz/lib/cli.zsh
find omz -type d \( -name tests -o -name img -o -name doc -o -name docs \) -prune -exec rm -rf {} +
find omz -type f \( -name '*.md' -o -name '*.adoc' -o -name '*.png' -o -name '*.gif' -o -name '*.jpg' -o -name '*.svg' \
  -o -name '.git*' -o -name '.editorconfig' -o -name 'update_*' -o -name 'emoji-data.txt' -o -name 'gemoji_db.json' \) -delete
git -C "$src" rev-parse HEAD > omz/COMMIT
# One change of ours: on a Mac, look at the Git that /usr/bin/git stands for, so its version can be remembered as well
python3 - omz/plugins/git/git.plugin.zsh <<'EOF'
import sys
path = sys.argv[1]
text = open(path).read()
old = """[[ "$OSTYPE" == darwin* && "$git_path" = /usr/bin/git ]] && return 1"""
new = """[[ "$OSTYPE" == darwin* && "$git_path" = /usr/bin/git ]] && {  # changed for justopen
    [[ -z "$DEVELOPER_DIR" ]] || return 1
    local -a real=(/var/db/xcode_select_link/usr/bin/git(N:A) /Library/Developer/CommandLineTools/usr/bin/git(N:A))
    git_path=$real[1]
  }"""
assert text.count(old) == 1, "the git plugin changed; look at tools/omz.sh"
open(path, "w").write(text.replace(old, new))
EOF
cat > omz/README.md <<'EOF'
# Plugins, themes and helpers from Oh My Zsh

These files were written by Robby Russell and the contributors of [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh), at the
commit in `COMMIT`, and are used under the MIT license in `LICENSE.txt`. Some plugins come from other projects: their own
license is in their folder or at the top of the file. justopen is not affiliated with Oh My Zsh or any of them.

Pictures, documentation and tests are left out, and so are `gitfast`, `iterm2`, `pass` and `term_tab`: those are under the
GPL, and `o plugin enable` downloads them when somebody wants them. The one line changed here is marked in `plugins/git`.

Don't edit these files. `tools/omz.sh <checkout>` replaces them; `tools/compare.py` and `tools/compare-themes.py` check that
every plugin and theme behaves the same as in the original.
EOF
# one line about each plugin, for  o plugin list  and  o plugin info
for d in "$src"/plugins/*/; do
  name=$(basename "$d")
  about=$(awk 'f && /^[^#[:space:]!<>|`*\[=-]/ {print; f++; if (f > 3 || /[.:]$/) exit; next} f > 1 {exit} /^#/ {f = f ? f : 1}' "$d/README.md" 2>/dev/null | tr '\n' ' ' |
    sed -E 's/\[([^]]*)\]\([^)]*\)/\1/g; s/\[([^]]*)\]\[[^]]*\]/\1/g; s/[`*]//g; s/<[^>]*>//g; s/  +/ /g; s/ $//' | cut -c1-160)
  printf '%s\t%s\n' "$name" "$about"
done > omz/plugins.txt
echo "$(find omz/plugins -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ') plugins, $(find omz/themes -name '*.zsh-theme' | wc -l | tr -d ' ') themes"
