#!/usr/bin/env python3
"""Draws every Oh My Zsh theme in both, inside a git project, and compares the prompts.   tools/compare-themes.py <checkout>"""
import os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT, OMZ = Path(__file__).resolve().parents[1], Path(sys.argv[1]).resolve()
tmp = Path(tempfile.mkdtemp(prefix="o-themes-"))
repo = tmp / "repo"
repo.mkdir()
for a in (["init", "-qb", "main"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x", "--allow-empty"]):
    subprocess.run(["git", *a], cwd=repo, check=True)
(repo / "new").write_text("x")
SHOW = ("cd $REPO; RANDOM=1; typeset +r SECONDS 2>/dev/null; for f in $precmd_functions; do [[ $f == *async* || $f == (_o_window|_o_git)* ]] || $f; done >/dev/null 2>&1;"
        "(( $+functions[precmd] )) && precmd >/dev/null 2>&1; print -rP -- \"$PROMPT|$RPROMPT\"")


def draw(name, ours):
    home = tmp / f"{name}-{ours}"
    (home / "c").mkdir(parents=True)
    start = f"{ROOT}/shell/o.zsh" if ours else f"{OMZ}/oh-my-zsh.sh"
    (home / ".zshrc").write_text(f"export ZSH={OMZ}\nZSH_THEME={name}\nzstyle ':omz:update' mode disabled\n"
                                 f"zstyle ':omz:alpha:lib:git' async-prompt no\nplugins=(git)\nsource {start}\n")
    try:
        r = subprocess.run(["zsh", "-ic", SHOW], cwd=home, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=40,
                           env={"HOME": str(home), "REPO": str(repo), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "TERM": "xterm-256color",
                                "LANG": "en_US.UTF-8", "ZSH_CACHE_DIR": f"{home}/c", "USER": "me", "SHELL": "/bin/zsh"})
    except subprocess.TimeoutExpired:
        return "did not finish"
    return re.sub(r"\d\d?:\d\d([:.]\d\d)?|\.\d+s", "TIME", r.stdout + r.stderr).replace(str(home), "~").replace(str(ROOT / "omz"), "$ZSH").replace(str(OMZ), "$ZSH")


names = sorted(p.name[:-10] for p in (OMZ / "themes").glob("*.zsh-theme") if p.name != "random.zsh-theme")
bad = 0
with ThreadPoolExecutor(6) as pool:
    for n, a, b in pool.map(lambda n: (n, draw(n, 0), draw(n, 1)), names):
        if a != b or len(a.strip()) < 2:
            bad += 1
            print(f"{n}\n    theirs {a[-300:]!r}\n    here   {b[-300:]!r}")
print(f"{len(names) - bad} of {len(names)} themes look the same in both")
sys.exit(bool(bad))
