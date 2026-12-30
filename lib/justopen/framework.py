"""The shell framework: plugins, themes, updates, setup, your own commands."""
import os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path

from .core import CONFIG, HOME, ON_MAC, ROOT, edits, load
from .registry import command
from .system import confirm, move_to_trash, short
from .workspaces import running, stop

GROUP = "Customize"
NAME = r"[A-Za-z0-9][\w.+-]*"
OMZ_URL = "https://github.com/ohmyzsh/ohmyzsh.git"
BEGIN, END = "# >>> justopen >>>", "# <<< justopen <<<"
BLOCK = r"# >>> (?:justopen|just-o) >>>.*?# <<< (?:justopen|just-o) <<<"  # it was called just-o in 1.0.0
STARTER_PLUGINS = ["git", "jump", "sudo", "man-colors"]
BUNDLE = ROOT / "omz"  # the plugins, themes and helpers of Oh My Zsh that come with o
FETCHED = {"gitfast", "iterm2", "pass", "term_tab"}  # under the GPL, so not part of o; downloaded when somebody wants one


def git(*args, cwd=None, show=False):
    r = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=not show)
    return r.returncode, "" if show else (r.stdout or r.stderr).strip()


def write(name, text):
    CONFIG.mkdir(parents=True, exist_ok=True)
    tmp = CONFIG / (name + ".tmp")
    tmp.write_text(text)
    tmp.replace(CONFIG / name)


def read(name):
    try:
        return (CONFIG / name).read_text().strip()
    except OSError:
        return ""


def omz_dir():
    """An existing Oh My Zsh, or our own copy of it."""
    for d in (os.environ.get("O_OMZ"), HOME / ".oh-my-zsh", CONFIG / "vendor" / "ohmyzsh"):
        if d and (Path(d) / "oh-my-zsh.sh").exists():
            return Path(d)
    return None


def need_omz():
    d = omz_dir()
    if d:
        return d
    d = CONFIG / "vendor" / "ohmyzsh"
    print("Getting this one from the Oh My Zsh project (one time)...", flush=True)
    d.parent.mkdir(parents=True, exist_ok=True)
    if git("clone", "--depth=1", "--quiet", OMZ_URL, str(d), show=True)[0]:
        sys.exit("o: could not download it. Are you online?")
    return d


# ---------- .zshrc written for Oh My Zsh:  plugins=(...)  and  ZSH_THEME ----------
RC_PLUGINS = re.compile(r"^([ \t]*plugins=\()([^)]*)(\))", re.M)
RC_THEME = re.compile(r"""^([ \t]*(?:export[ \t]+)?ZSH_THEME=)(["']?)([^"'\s#;]*)\2""", re.M)


def rc_text():
    """What .zshrc says, if o runs it (and not Oh My Zsh itself)."""
    rc = rc_files()["zsh"]
    text = rc.read_text() if rc.exists() else ""
    return text if re.search(BLOCK, text, re.S) and not OMZ_LINE.search(text) else ""


def rc_words(m):
    return re.sub(r"#.*", "", m[2]).split()


def rc_plugins():
    m = RC_PLUGINS.search(rc_text())
    return rc_words(m) if m else []


def rc_theme():
    found = RC_THEME.findall(rc_text())
    return found[-1][2] if found else None


def rc_change(pattern, new):
    rc = rc_files()["zsh"].resolve()
    old = rc.read_text()
    last = list(pattern.finditer(old))[-1]
    rc.write_text(old[:last.start()] + new(last) + old[last.end():])


def custom_root():
    """Where ZSH_CUSTOM points; the shell passes it on."""
    d = os.environ.get("ZSH_CUSTOM")
    return [Path(d)] if d else []


# ---------- plugins ----------
def plugin_dirs(name):
    """Every folder this plugin loads from. When Oh My Zsh and o both have it, ours adds to theirs."""
    base = name[4:] if name.startswith("omz/") else name
    if not re.fullmatch(NAME, base):
        sys.exit(f"o: '{name}' is not a plugin name")

    def good(d):
        return (d / f"{base}.plugin.zsh").exists() or (d / f"_{base}").exists()
    own = omz_dir()
    if base == name:
        for r in custom_root() + [CONFIG]:
            if good(r / "plugins" / base):
                return [r / "plugins" / base]
    theirs = [d for r in ([own / "custom"] if own else []) + [BUNDLE] + ([own] if own else []) if good(d := r / "plugins" / base)][:1]
    return theirs + [ROOT / "plugins" / base] * (base == name and good(ROOT / "plugins" / base))


def plugin_file(name):
    dirs = plugin_dirs(name)
    return dirs[-1] / f"{name.split('/')[-1]}.plugin.zsh" if dirs else None


def enabled():
    return read("enabled").split()


def abouts():
    """One line about each plugin."""
    lines = (BUNDLE / "plugins.txt").read_text().splitlines() if (BUNDLE / "plugins.txt").exists() else []
    out = dict(line.split("\t", 1) for line in lines)
    for d in list((ROOT / "plugins").glob("*")) + list((CONFIG / "plugins").glob("*")):
        f = d / f"{d.name}.plugin.zsh"
        first = f.read_text(errors="replace").split("\n", 1)[0] if f.exists() else ""
        out[d.name] = first.lstrip("# ") if first.startswith("#") else ""
    return out


def shortcuts_in(name):
    """The aliases and commands a plugin gives you, read from its files."""
    names, funcs = {}, set()
    for d in plugin_dirs(name):
        f = d / f"{name.split('/')[-1]}.plugin.zsh"
        for line in f.read_text(errors="replace").splitlines() if f.exists() else []:
            if re.match(r"\s*alias\s", line):
                try:
                    words = shlex.split(line, comments=True)
                except ValueError:
                    words = line.split(None, 2)
                names.update(w.split("=", 1) for w in words[1:] if "=" in w)
            m = re.match(r"(?:function\s+)?([a-zA-Z][\w-]*)\s*\(\)|function\s+([a-zA-Z][\w-]*)", line)
            if m:
                funcs.add(m[1] or m[2])
    names = {k: v for k, v in names.items() if re.match(r"[\w.+-]+$", k)}
    return names, sorted(funcs - set(names))


def reload_hint():
    print("Run  o reload  to use it now.")
    return 0


@command("plugin", "list|find|info|enable|disable|load|add|rm", "turn features on and off, or add one from GitHub", GROUP, 0, 99)
def plugin(ctx, args):
    verb, rest = (args or ["list"])[0], args[1:]
    on, from_rc = enabled(), rc_plugins()
    active = from_rc + [n for n in on if n not in from_rc]
    if verb in ("list", "find"):
        every = abouts()
        names = sorted(set(every) | set(active))
        if verb == "find":
            words = " ".join(rest).lower().split()
            names = [n for n in names if all(w in f"{n} {every.get(n, '')}".lower() for w in words)]
        elif not rest:
            names = sorted(set(active) | {d.name for r in (ROOT, CONFIG) for d in (r / "plugins").glob("*") if d.is_dir()})
        for n in names:
            print(f"  {'●' if n in active else '○'} {n:<26} {every.get(n, '')[:100]}")
        if verb == "find" and not names:
            print("nothing fits. All of them:  o plugin list all")
        elif not rest:
            print(f"\n{len(every)} plugins in all:  o plugin list all    Search them:  o plugin find aws    What one does:  o plugin info git")
        return 0
    if not rest:
        sys.exit(f"o: which plugin? o plugin {verb} <name>")
    if verb == "info":
        n = rest[0]
        if not plugin_dirs(n):
            sys.exit(f"o: no plugin called '{n}'. See: o plugin list all")
        names, funcs = shortcuts_in(n)
        print(f"{n}  ({'on' if n in active else 'off, turn it on with: o plugin enable ' + n})\n{abouts().get(n.split('/')[-1], '')}")
        if names:
            wide = min(16, max(map(len, names)))
            print("\nshortcuts\n" + "\n".join(f"  {k:<{wide}}  {v[:90]}" for k, v in sorted(names.items())))
        if funcs:
            print("\ncommands\n  " + "  ".join(funcs))
        if any((d / f"_{n.split('/')[-1]}").exists() for d in plugin_dirs(n)):
            print("\nTab completes its words.")
        return 0
    if verb == "load":
        sys.exit("o: trying a plugin in this window needs the terminal integration. Run: o setup, then open a new window.")
    if verb == "enable":
        for n in rest:
            if not plugin_dirs(n) and n.split("/")[-1] in FETCHED:
                need_omz()
            if not plugin_dirs(n):
                sys.exit(f"o: no plugin called '{n}'. See: o plugin find {n}")
        new = [n for n in rest if n not in active]
        if from_rc and new:  # their .zshrc has a plugins=(...) line, so that stays the one place to look
            rc_change(RC_PLUGINS, lambda m: m[1] + m[2].rstrip() + ("\n  " if "\n" in m[2] else " ") + " ".join(new)
                      + ("\n" if "\n" in m[2] else "") + m[3])
        elif new:
            write("enabled", "\n".join(on + new) + "\n")
        print("enabled " + ", ".join(rest))
        return reload_hint()
    if verb == "disable":
        missing = [n for n in rest if n not in active]
        if missing:
            sys.exit(f"o: not enabled: {', '.join(missing)}")
        if set(rest) & set(from_rc):
            gone = "|".join(re.escape(n) for n in rest)
            rc_change(RC_PLUGINS, lambda m: m[1] + "\n".join(
                re.sub(rf"(?<!\S)(?:{gone})(?!\S)[ \t]*", "", code) + mark + note
                for code, mark, note in (line.partition("#") for line in m[2].split("\n"))) + m[3])
        write("enabled", "\n".join(n for n in on if n not in rest) + "\n")
        print("disabled " + ", ".join(rest))
        return reload_hint()
    if verb == "add":
        url = rest[0] if re.match(r"(https://|git@|/|\.)", rest[0]) else f"https://github.com/{rest[0]}"
        name = re.sub(r"\.git$", "", url.rstrip("/").split("/")[-1])
        if not re.fullmatch(NAME, name) or not (url.startswith(("/", ".", "git@")) or re.match(r"https://[\w.-]+/\S+$", url)):
            sys.exit("o: use owner/name or a git address")
        dest = CONFIG / "plugins" / name
        if dest.exists():
            sys.exit(f"o: {name} is already added")
        if not confirm(ctx, f"Plugins run code in your terminal. Do you trust {url}?"):
            return 1
        dest.parent.mkdir(parents=True, exist_ok=True)
        if git("clone", "--depth=1", "--quiet", "--", url, str(dest), show=True)[0]:
            return 1
        if not plugin_file(name):
            move_to_trash([str(dest)])
            sys.exit(f"o: {url} is not a zsh plugin (no {name}.plugin.zsh)")
        write("enabled", "\n".join(on + [name] * (name not in on)) + "\n")
        print(f"added and enabled {name}")
        return reload_hint()
    if verb == "rm":
        dest = CONFIG / "plugins" / rest[0]
        if not re.fullmatch(NAME, rest[0]) or not dest.is_dir():
            sys.exit(f"o: {rest[0]} isn't one you added. Built-in ones: o plugin disable {rest[0]}")
        write("enabled", "\n".join(n for n in on if n != rest[0]) + "\n")
        return move_to_trash([str(dest)]) or print(f"removed {rest[0]}") or 0
    sys.exit("o: use: o plugin list, find, info, enable, disable, load, add or rm")


# ---------- themes ----------
def theme_file(name):
    kind, base = name.split("/", 1) if name.startswith(("omz/", "o/")) else ("", name)
    if not all(re.fullmatch(NAME, part) for part in base.split("/")):
        sys.exit(f"o: '{name}' is not a theme name")
    own = omz_dir()
    theirs = [d for r in custom_root() for d in (r, r / "themes")] + ([own / "custom" / "themes"] if own else []) \
        + [BUNDLE / "themes"] + ([own / "themes"] if own else [])
    roots = {"o": [], "omz": theirs}.get(kind, theirs)
    if kind != "omz":
        roots = [CONFIG / "themes", ROOT / "themes"] + roots
    return next((r / f"{base}.zsh-theme" for r in roots if (r / f"{base}.zsh-theme").exists()), None)


def available_themes():
    """Ours, then theirs. A name both use needs omz/ in front to mean theirs."""
    mine = {p.name[:-10] for r in (CONFIG / "themes", ROOT / "themes") for p in r.glob("*.zsh-theme")}
    theirs = {p.name[:-10] for p in (BUNDLE / "themes").glob("*.zsh-theme")} - {"random"}
    return sorted(mine), sorted(f"omz/{n}" if n in mine else n for n in theirs)


@command("theme", "[list|set|preview|use]", "change how the prompt looks", GROUP, 0, 2)
def theme(ctx, args):
    verb, name = (args + ["", ""])[:2]
    from_rc = rc_theme()
    now = read("theme") if from_rc is None else from_rc
    mine, omz = available_themes()
    if verb in ("", "list"):
        for n in mine + (omz if name == "all" else []):
            print(f"  {'●' if n == now else '○'} {n}")
        if now and now not in mine and name != "all":
            print(f"  ● {now}")
        print(f"\n{len(mine) + len(omz)} themes in all:  o theme list all    See them:  o theme preview    See them all:  o theme preview all"
              f"\nTry one in this window:  o theme use agnoster    Keep it:  o theme set agnoster    Surprise me:  o theme set random")
        return 0
    if verb == "use":
        sys.exit("o: trying a theme in this window needs the terminal integration. Run: o setup, then open a new window.")
    if verb == "preview":
        for n in mine + omz if name == "all" else [name] if name else mine:
            f = theme_file(n)
            if not f:
                sys.exit(f"o: no theme called '{n}'")
            print(f"\n{n}", flush=True)
            try:
                subprocess.run(["zsh", "-fc", 'O_PREVIEW=1 O_THEME_FILE=$2; source "$1/shell/o.zsh"; print -nP -- $PROMPT; print "ls -la"',
                                "zsh", str(ROOT), str(f)], env={**os.environ, "O_PREVIEW": "1"}, timeout=10)
            except subprocess.TimeoutExpired:
                print("  (took too long to draw)")
        return 0
    if verb == "set" and name:
        if name not in ("random", "none") and not theme_file(name):
            sys.exit(f"o: no theme called '{name}'. See: o theme list all")
        if from_rc is not None:  # .zshrc has a ZSH_THEME line, where a bare name means theirs
            exact = f"o/{name}" if f"omz/{name}" in omz else name
            rc_change(RC_THEME, lambda m: f'{m[1]}"{"" if name == "none" else exact}"')
        else:
            write("theme", name + "\n")
        print(f"theme is now {name}")
        return reload_hint()
    sys.exit("o: use: o theme list, preview, use or set <name>")


# ---------- your own commands ----------
def custom_commands():
    d = CONFIG / "commands"
    return {p.name: p for p in sorted(d.iterdir()) if p.is_file() and os.access(p, os.X_OK)
            and re.fullmatch(NAME, p.name)} if d.is_dir() else {}


@command("new", "<name>", "make your own command: a script that runs as  o <name>", GROUP, 1, 1)
def new(ctx, args):
    from .registry import COMMANDS
    name = args[0].lower()
    if not re.fullmatch(NAME, name) or name in COMMANDS:
        sys.exit(f"o: '{name}' is taken or not a usable name")
    p = CONFIG / "commands" / name
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f'#!/bin/zsh\n# Runs when you type: o {name}\n# Words after it arrive as $1, $2 ...\n\necho "hello from {name}"\n')
        p.chmod(0o755)
    print(f"{short(str(p))}\nedit that file, then run:  o {name}")
    if ctx.tty:
        subprocess.run(edits(p))
    return 0


# ---------- version, update ----------
def installed_by():
    """git (the installer or a checkout), brew or npm. Each one updates and removes itself its own way."""
    if (ROOT / ".git").exists():
        return "git"
    return "brew" if "Cellar" in ROOT.parts else "npm" if "node_modules" in ROOT.parts else "copy"


def stable_root():
    """Homebrew moves every version to a new folder; its opt/ link always points at the current one."""
    if installed_by() == "brew":
        i = ROOT.parts.index("Cellar")
        return Path(*ROOT.parts[:i], "opt", ROOT.parts[i + 1], *ROOT.parts[i + 3:])
    return ROOT


def version():
    return (ROOT / "VERSION").read_text().strip()


@command("version", "", "which version this is", GROUP, safe=True)
def version_(ctx, args):
    rev = git("rev-parse", "--short", "HEAD", cwd=ROOT)[1] if installed_by() == "git" else installed_by()
    print(f"justopen {version()} ({rev})")
    return 0


def pull(d, label):
    if git("remote", "get-url", "origin", cwd=d)[0]:
        print(f"{label}: not installed from the internet, nothing to update")
        return 0
    if git("status", "--porcelain", "--untracked-files=no", cwd=d)[1]:
        print(f"o: {label} has local edits in {short(str(d))}, so it was left alone", file=sys.stderr)
        return 1
    before = git("rev-parse", "HEAD", cwd=d)[1]
    code, msg = git("pull", "--ff-only", "--quiet", cwd=d)
    if code:
        print(f"o: {label} could not update: {msg}", file=sys.stderr)
        return 1
    after = git("rev-parse", "HEAD", cwd=d)[1]
    print(f"{label}: " + ("already up to date" if before == after else "updated"))
    if before != after:
        print(git("log", "--oneline", "--no-decorate", "-n", "10", f"{before}..{after}", cwd=d)[1])
    return 0


@command("update", "[auto|remind|off]", "update now, or choose how updates happen", GROUP, 0, 1)
def update(ctx, args):
    if args:
        if args[0] not in ("auto", "remind", "off"):
            sys.exit("o: use: o update, or o update auto, remind or off")
        write("update_mode", args[0] + "\n")
        print({"auto": "updates install by themselves every 14 days", "remind": "you'll get a reminder every 14 days",
               "off": "no reminders; run  o update  yourself"}[args[0]])
        return 0
    how = {"brew": ["brew", "upgrade", "justopen"], "npm": ["npm", "install", "-g", "justopen@latest"]}.get(installed_by())
    if how:
        try:
            if how[0] == "brew":  # upgrade alone trusts a list that can be a day old
                print("→ brew update", flush=True)
                if subprocess.run(["brew", "update", "--quiet"]).returncode:
                    print("o: Homebrew could not refresh its list, so a new version may be missed", file=sys.stderr)
            print("→ " + " ".join(how), flush=True)
            bad = int(subprocess.run(how).returncode != 0)
        except OSError:
            sys.exit(f"o: {how[0]} isn't available in this terminal")
    else:
        bad = pull(ROOT, "justopen")
    for d in sorted((CONFIG / "plugins").glob("*/.git")) + sorted((CONFIG / "vendor").glob("*/.git")):
        bad |= pull(d.parent, d.parent.name)
    if not bad:
        write("last_update", f"{int(time.time())}\n")
    return bad


@command("changelog", "", "what changed in each version", GROUP, safe=True)
def changelog(ctx, args):
    print((ROOT / "CHANGELOG.md").read_text())
    return 0


# ---------- setup, doctor, uninstall ----------
def rc_files():
    zdot = Path(os.environ.get("ZDOTDIR") or HOME)
    return {"zsh": zdot / ".zshrc", "bash": HOME / (".bash_profile" if sys.platform == "darwin" else ".bashrc")}


def without_block(text):
    return re.sub(r"\n?" + BLOCK + r"\n?", "\n", text, flags=re.S)


# Lines at the very top that only prepare things: comments, exports, PATH, Homebrew. o goes right below them,
# so tools are found and everything you set further down wins over what o sets.
PREPARES = re.compile(r"""\s*(\#.*|
    export\ (?!PROMPT|PS1|RPROMPT)\w+=([^\s"'`$(;]|\$\w+|\$\{\w+\}|"[^"`(]*"|'[^']*')*\s*(\#.*)?|
    (path\+?=\([^()]*\)|PATH=[^\s`(;]*|typeset\ -U\ [\w\ ]+)\s*(\#.*)?|
    eval\ "\$\(\S*brew\ shellenv(\ \w+)?\)"\s*(\#.*)?)?""", re.X)
OMZ_LINE = re.compile(r"^[ \t]*(?:source|\.)[ \t].*oh-my-zsh\.sh.*$", re.M)


def place(text, block, shell):
    """Where the block goes: after Oh My Zsh if that runs, last in bash, near the top otherwise."""
    if shell == "bash" or OMZ_LINE.search(text):
        return text.rstrip("\n") + ("\n\n" if text.strip() else "") + block + "\n"
    lines, at = text.split("\n"), 0
    while at < len(lines) and PREPARES.fullmatch(lines[at]):
        at += 1
    # a comment right above your first setting belongs to that setting
    while at and at < len(lines) and re.match(r"\s*#", lines[at - 1]):
        at -= 1
    top, rest = "\n".join(lines[:at]).strip("\n"), "\n".join(lines[at:]).strip("\n")
    return "\n\n".join(part for part in (top, block, rest) if part) + "\n"


def replace_rc(rc, old, new):
    """Write it, keeping a copy of how it was. Returns the copy."""
    if new == old:
        return None
    backup = None
    if old:
        name = rc.name + time.strftime(".before-o-%Y%m%d-%H%M%S")
        backup = next(p for n in range(99) for p in [rc.with_name(name + (f"-{n}" if n else ""))] if not p.exists())
        backup.write_text(old)
        backup.chmod(rc.stat().st_mode & 0o777)
    rc.write_text(new)
    return backup or rc


def edit_rc(rc, block, shell="zsh"):
    rc = rc.resolve()  # keep symlinked dotfiles symlinked
    old = rc.read_text() if rc.exists() else ""
    if block and block in old and RC_PLUGINS.search(old) and not OMZ_LINE.search(old):
        return None  # made by o switch: it belongs right where Oh My Zsh was
    new = without_block(old) if re.search(BLOCK, old, re.S) else old
    return replace_rc(rc, old, place(new, block, shell) if block else new)


def block_for(shell):
    script = shlex.quote(str(stable_root() / "shell" / f"o.{shell}"))
    return f"{BEGIN}\nif [ -r {script} ]; then source {script}; fi\n{END}"


@command("setup", "[zsh|bash]", "connect o to your terminal", GROUP, 0, 1)
def setup(ctx, args):
    shell = args[0] if args else os.path.basename(os.environ.get("SHELL", "zsh"))
    if shell not in ("zsh", "bash"):
        print(f"o works in {shell}, without the extras. Add this folder to your PATH:\n  {ROOT / 'bin'}")
        return 0
    rc = rc_files()[shell]
    has_omz = shell == "zsh" and rc.exists() and OMZ_LINE.search(rc.read_text())
    done = edit_rc(rc, block_for(shell), shell)
    if shell == "zsh" and not read("theme"):
        write("theme", "none\n" if has_omz else "clean\n")
        write("enabled", "" if has_omz else "\n".join(STARTER_PLUGINS) + "\n")
    if not read("last_update"):
        write("last_update", f"{int(time.time())}\n")
    print(f"{'connected to' if done else 'already connected to'} {short(str(rc))}")
    if done and done != rc.resolve():
        print(f"backup: {short(str(done))}")
    if has_omz:
        print("Oh My Zsh found: keeping its theme and plugins, and adding o on top."
              "\nWant the same plugins, theme and shortcuts with a faster start?  o switch")
    print("Open a new terminal window, then type:  o")
    return 0


SWITCHED = "# o switch: "


@command("switch", "[back]", "coming from Oh My Zsh? keep your plugins, theme and shortcuts, and let o run them", GROUP, 0, 1)
def switch(ctx, args):
    rc = rc_files()["zsh"].resolve()
    old = rc.read_text() if rc.exists() else ""
    if args == ["back"]:
        if SWITCHED not in old:
            sys.exit("o: nothing to undo: o switch was not used here")
        line = next(x for x in old.split("\n") if x.startswith(SWITCHED))[len(SWITCHED):]
        new = re.sub("^" + re.escape(SWITCHED) + ".*$", lambda m: line, without_block(old), flags=re.M)
        folder = re.search(r"^\s*(?:export\s+)?ZSH=[\"']?([^\"'\s#]+)", old, re.M)
        folder = os.path.expanduser(os.path.expandvars(folder[1])) if folder else str(HOME / ".oh-my-zsh")
        if not os.path.exists(os.path.join(folder, "oh-my-zsh.sh")):
            sys.exit(f"o: Oh My Zsh is not in {short(folder)} any more. Put it back first, then run this again")
        backup = replace_rc(rc, old, place(new, block_for("zsh"), "zsh"))
        print(f"Oh My Zsh runs your shell again, with o on top (backup: {short(str(backup))})")
        return reload_hint()
    if args:
        sys.exit("o: use: o switch  or  o switch back")
    found = OMZ_LINE.search(old)
    if not found:
        if SWITCHED in old:
            print("already switched. Going back is:  o switch back")
            return 0
        sys.exit("o: Oh My Zsh does not run in your .zshrc, so there is nothing to switch. New here? Run: o setup")
    new = without_block(old) if re.search(BLOCK, old, re.S) else old
    new = OMZ_LINE.sub(lambda m: SWITCHED + m[0].strip() + "\n" + block_for("zsh"), new, count=1)
    backup = replace_rc(rc, old, new)
    if not read("last_update"):
        write("last_update", f"{int(time.time())}\n")
    on, look = rc_plugins(), rc_theme()
    print(f"o now runs your shell. One line changed in {short(str(rc))} (backup: {short(str(backup))})")
    print(f"  plugins  {', '.join(on) or 'none'}\n  theme    {look or 'none'}")
    wanted = {n for n in on if not plugin_dirs(n)}
    if wanted & FETCHED:
        need_omz()
    missing = [n for n in on if not plugin_dirs(n)]
    if missing:
        print(f"  not found: {', '.join(missing)} (Oh My Zsh would not have found these either)")
    print("Your aliases, history, custom folder and everything else in the file stay as they are."
          "\nKeep the ~/.oh-my-zsh folder if its custom folder has plugins or themes of yours. Undo any time:  o switch back")
    return reload_hint()


@command("doctor", "", "check that everything is healthy", GROUP, safe=True)
def doctor(ctx, args):
    bad = 0

    def check(ok, good, fix):
        nonlocal bad
        bad += not ok
        print(f"  {'✓' if ok else '✗'} {good if ok else fix}")
    connected = [s for s, f in rc_files().items() if f.exists() and re.search(BLOCK, f.read_text(), re.S)]
    check(connected, "connected to " + " and ".join(connected), "not connected to your terminal. Run: o setup")
    check(True, f"version {version()} in {short(str(ROOT))}", "")
    zshrc = rc_files()["zsh"]
    text = zshrc.read_text() if zshrc.exists() else ""
    if re.search(BLOCK, text, re.S) and "zsh" in connected:
        want = place(without_block(text), block_for("zsh"), "zsh")
        above = text.index(re.search(BLOCK, text, re.S)[0]) > want.index(BEGIN) + 2
        check(SWITCHED in text or not above, "your own settings come after o, so they win",
              "o loads after your own settings and can override them. Run: o setup")
    on = rc_plugins() + enabled()
    missing = [n for n in on if not plugin_dirs(n)]
    check(not missing, f"{len(on)} plugins enabled", f"missing plugins: {', '.join(missing)}. Run: o plugin disable <name>")
    t = read("theme") if rc_theme() is None else rc_theme()
    check(t in ("", "none", "random") or theme_file(t), f"theme: {t or 'none'}", f"theme '{t}' is missing. Run: o theme set clean")
    for f in ("shortcuts.json", "workspaces.json", "usage.json"):
        try:
            load(CONFIG / f, {})
        except SystemExit:
            check(False, "", f"{CONFIG / f} is damaged. Fix or delete it")
    if not ON_MAC:
        fast = shutil.which("plocate") or shutil.which("locate")
        print("  ✓ whole-computer search is fast" if fast else "  · whole-computer search is slower without plocate (o install plocate)")
        check(shutil.which("xdg-open") or shutil.which("gio"), "files and links open in your apps", "nothing here opens files and links. Run: o install xdg-utils")
        print("all good" if not bad else f"{bad} thing(s) to fix")
        return bool(bad)
    check("enabled" in subprocess.run(["mdutil", "-s", "/"], capture_output=True, text=True).stdout.lower(),
          "Spotlight is on, so whole-Mac search works", "Spotlight is off, so  o find  can't search the whole Mac")
    protected = HOME / "Library" / "Safari"
    try:
        os.listdir(protected)
        full = True
    except PermissionError:
        full = False
    except OSError:
        full = True
    print("  ✓ full disk access" if full else
          "  · limited disk access (fine). For everything: o settings privacy → Full Disk Access → add your terminal")
    print("all good" if not bad else f"{bad} thing(s) to fix")
    return bool(bad)


@command("uninstall", "[all]", "remove o (all = your settings too)", GROUP, 0, 1)
def uninstall(ctx, args):
    if args not in ([], ["all"]):
        sys.exit("o: use: o uninstall  or  o uninstall all")
    if not confirm(ctx, "Remove o" + (" and all your o settings" if args else "") + "?"):
        return 1
    from .look import hotkey_off  # here, because look.py is loaded after this file
    hotkey_off()
    for name in load(CONFIG / "workspaces.json", {}):
        if running(name):
            stop(name)
    for rc in rc_files().values():
        if rc.exists() and re.search(BLOCK, rc.read_text(), re.S):
            print(f"cleaned {short(str(rc))} (backup: {short(str(edit_rc(rc, '')))})")
    link = HOME / ".local" / "bin" / "o"
    if link.is_symlink() and Path(os.path.realpath(link)) == ROOT / "bin" / "o":
        link.unlink()
    if args and CONFIG.exists():
        move_to_trash([str(CONFIG)])
    if (ROOT / ".installed").exists():  # written by the installer; a developer's checkout is never touched
        move_to_trash([str(ROOT)])
        print("o was moved to the Trash")
    elif installed_by() in ("brew", "npm"):
        print("Last step:  " + {"brew": "brew uninstall justopen", "npm": "npm uninstall -g justopen"}[installed_by()])
    print("Done. Open a new terminal window." + ("" if args else f" Your settings are still in {short(str(CONFIG))}"))
    return 0
