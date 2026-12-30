#!/usr/bin/env python3
"""Loads every plugin in the real Oh My Zsh and in justopen, and prints anything that is missing or different here.

    tools/compare.py <folder with an Oh My Zsh checkout> [plugin ...]

Runs in a throwaway home. Tools the plugins look for are replaced by stubs that do nothing.
"""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OMZ = Path(sys.argv[1]).resolve()
NAMES = sys.argv[2:] or sorted(p.name for p in (OMZ / "plugins").iterdir() if p.is_dir())
FETCHED = {"gitfast", "pass", "iterm2", "term_tab"}  # GPL: o downloads these when asked
NO_STUBS = {"azure", "virtualenvwrapper"}  # a stub that says nothing makes these two end the shell, in both
SYSTEM = "/usr/bin:/bin:/usr/sbin:/sbin"
tmp = Path(tempfile.mkdtemp(prefix="o-compare-"))
stubs = tmp / "stubs"
stubs.mkdir()
text = "".join(f.read_text(errors="replace") for f in (OMZ / "plugins").rglob("*.zsh"))
wanted = set(re.findall(r"commands\[([\w.-]+)\]|(?:command -v|which|whence|type) ([\w.-]+)", text))
wanted = {a or b for a, b in wanted} | set(NAMES) | {"ssh-agent", "ssh-add", "gpg-agent", "gpgconf", "gpg-connect-agent", "tmux", "screen"}
for c in wanted:
    if re.match(r"[\w]", c) and (not shutil.which(c, path=SYSTEM) or c in ("ssh-agent", "ssh-add", "tmux", "screen")):
        (stubs / c).write_text("#!/bin/sh\nexit 0\n")
        (stubs / c).chmod(0o755)

DUMP = r"""
zmodload zsh/parameter
{ for k in ${(ok)aliases}; do print -r -- "alias ${(q)k}=${(q)aliases[$k]}"; done
  for k in ${(ok)galiases}; do print -r -- "galias ${(q)k}=${(q)galiases[$k]}"; done
  for k in ${(ok)saliases}; do print -r -- "salias ${(q)k}=${(q)saliases[$k]}"; done
  for k in ${(ok)functions}; do [[ $k == _[a-z]* && $functions[$k] == 'builtin autoload'* ]] || print -r -- "function ${(q)k}=${(q)functions[$k]}"; done
  for m in emacs viins vicmd; do bindkey -M $m | while read -r l; do print -r -- "key $m $l"; done; done
  for k in ${(ok)_comps}; do print -r -- "completion ${(q)k}=$_comps[$k]"; done
  for k in ${(ok)options}; do print -r -- "option $k=$options[$k]"; done
  for k in PAGER LESS LSCOLORS WORDCHARS HISTSIZE SAVEHIST; do print -r -- "value $k=${(P)k}"; done
} > $OUT
"""


def load(name, ours):
    home = tmp / ("ours" if ours else "theirs") / name
    home.mkdir(parents=True)
    (home / "bin").mkdir()
    start = f"source {ROOT}/shell/o.zsh" if ours else f"source {OMZ}/oh-my-zsh.sh"
    (home / ".zshrc").write_text(f"export ZSH={OMZ}\nZSH_THEME=\nzstyle ':omz:update' mode disabled\nplugins=({name})\n{start}\n")
    env = {"HOME": str(home), "PATH": SYSTEM if name in NO_STUBS else f"{stubs}:{SYSTEM}", "TERM": "xterm-256color", "LANG": "en_US.UTF-8", "OUT": str(home / "out"),
           "ZSH_CACHE_DIR": str(home / "cache"), "SHELL": "/bin/zsh"}
    (home / "cache/completions").mkdir(parents=True)
    try:
        r = subprocess.run(["zsh", "-ic", DUMP], env=env, cwd=home, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    except subprocess.TimeoutExpired:
        return {"timeout": ""}, ""
    lines = {}
    for line in (home / "out").read_text(errors="replace").splitlines() if (home / "out").exists() else []:
        kind = line.split(" ", 1)[0]
        cut = line.rfind('" ') + 1 if kind == "key" else line.find("=", line.find(" "))
        lines[line[:cut]] = line[cut:].replace(str(home), "~").replace(str(ROOT / "omz"), "$ZSH").replace(str(OMZ), "$ZSH")
    return lines, r.stderr.strip().replace(str(home), "~").replace(str(ROOT / "omz"), "$ZSH").replace(str(OMZ), "$ZSH")


def compare(name):
    (a, ea), (b, eb) = load(name, False), load(name, True)
    # function bodies differ only in how aliases were filled in; what matters is that each one is there
    gone = [f"missing   {k}" for k in a if k not in b]
    other = [f"different {k}: {a[k][:90]}  ->  {b[k][:90]}" for k in a if k in b and a[k] != b[k] and not k.startswith("function ")]
    if len(a) < 500 or len(b) < 500:  # a shell that never got to the end proves nothing
        gone.append(f"unfinished: {len(a)} and {len(b)} lines, {ea[-200:]} {eb[-200:]}")
    TOTAL.update(k for k in a if k.startswith(("alias", "galias")))
    return name, gone + other + ([f"error     {eb[:300]}"] if eb != ea else []), len([k for k in a if k.startswith("alias")])


# parts of their loader, and our own  omz  command: nothing a person types depends on them
KNOWN = re.compile(r"function (is_plugin|is_theme|zrecompile|handle_completion\w*|_omz\S*|uninstall_oh_my_zsh)$|completion omz:")
bad, common = 0, None
TOTAL = set()
results = []
with ThreadPoolExecutor(6) as pool:
    for name, diff, n in pool.map(compare, [n for n in NAMES if n not in FETCHED]):
        results.append((name, [d for d in diff if not KNOWN.search(d)]))
if len(results) > 5:  # what every plugin shows is about the setup, so say it once
    common = set.intersection(*(set(d) for _, d in results))
    print("everywhere:", *sorted(common), sep="\n    ") if common else None
for name, diff in results:
    diff = [d for d in diff if d not in (common or ())]
    if diff:
        bad += 1
        print(name, *diff[:12], *([f"... and {len(diff) - 12} more"] if len(diff) > 12 else []), sep="\n    ")
print(f"{len(results) - bad} of {len(results)} plugins do the same in both ({len(TOTAL)} different shortcuts checked)")
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(bool(bad or common))
