"""Linux: finding apps and files, opening things, and the Trash. The Mac does these with open, Spotlight and trash."""
import glob, os, re, shlex, shutil, subprocess, tempfile, time
from pathlib import Path
from urllib.parse import quote

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
WSL = "microsoft" in os.uname().release.lower()


def app_folders():
    system = (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":")
    extra = ["/var/lib/flatpak/exports/share", str(DATA / "flatpak/exports/share"), "/var/lib/snapd/desktop"]
    return [os.path.join(d, "applications") for d in dict.fromkeys([str(DATA), *system, *extra]) if d]


def entry(path):
    """The [Desktop Entry] part of a .desktop file."""
    values, inside = {}, False
    try:
        lines = Path(path).read_text(errors="replace").splitlines()
    except OSError:
        return values
    for line in lines:
        if line.startswith("["):
            inside = line.strip() == "[Desktop Entry]"
        elif inside and "=" in line:
            k, v = line.split("=", 1)
            values.setdefault(k.strip(), v.strip())
    return values


def apps():
    found, seen = {}, set()
    for folder in app_folders():
        for path in sorted(glob.glob(f"{glob.escape(folder)}/**/*.desktop", recursive=True)):
            ident = os.path.relpath(path, folder)
            if ident in seen:  # one in your home folder replaces the system's
                continue
            seen.add(ident)
            e = entry(path)
            if e.get("Type", "Application") == "Application" and e.get("Name") and e.get("Exec") \
                    and "true" not in (e.get("NoDisplay"), e.get("Hidden")):
                name = re.sub(r" (Web Browser|Internet Browser)$", "", e["Name"])
                found.setdefault(name, path)
    return [("app", n, p) for n, p in found.items()]


def launch(desktop, *targets):
    """The command that starts an app, as its .desktop file says, with files or addresses to open."""
    e, cmd = entry(desktop), []
    for word in shlex.split(e.get("Exec", "")):
        if word in ("%f", "%F", "%u", "%U"):
            cmd += targets
            targets = ()
        elif not re.fullmatch(r"%[a-zA-Z]", word):
            cmd.append(word.replace("%%", "%"))
    cmd += targets
    if e.get("Terminal") == "true":
        term = next((t for t in ("x-terminal-emulator", "gnome-terminal", "konsole", "xfce4-terminal", "kitty", "alacritty", "xterm")
                     if shutil.which(t)), None)
        if term:
            cmd = [term, "--" if term == "gnome-terminal" else "-e", *cmd]
    return cmd


def opener(target):
    """The command that opens a file, folder or address the way a double click does."""
    for tool in (["wslview"], ["explorer.exe"]) if WSL else ():
        if shutil.which(tool[0]):
            if tool[0] == "explorer.exe" and os.path.exists(target):
                target = subprocess.run(["wslpath", "-w", target], capture_output=True, text=True).stdout.strip()
            return [*tool, target]
    for tool in (["xdg-open"], ["gio", "open"], ["gnome-open"], ["kde-open"]):
        if shutil.which(tool[0]):
            return [*tool, target]
    return ["xdg-open", target]


def reveal(path):
    """Show a file in the file manager, marked if the file manager can do that."""
    if shutil.which("dbus-send") and os.environ.get("DBUS_SESSION_BUS_ADDRESS"):
        r = subprocess.run(["dbus-send", "--session", "--print-reply", "--dest=org.freedesktop.FileManager1", "/org/freedesktop/FileManager1",
                            "org.freedesktop.FileManager1.ShowItems", f"array:string:file://{quote(path)}", "string:"], capture_output=True)
        if not r.returncode:
            return ["true"]
    return opener(os.path.dirname(path))


def start(cmd):
    """Run it on its own, so closing the terminal does not close the app. Returns an error text, or nothing."""
    said = tempfile.TemporaryFile()  # not a pipe: that would break when o ends, and take the app down at its first warning
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=said, start_new_session=True)
    except OSError as e:
        return f"{cmd[0]} is not installed" if isinstance(e, FileNotFoundError) else str(e)
    try:
        code = p.wait(0.7)
    except subprocess.TimeoutExpired:  # still running is what an app should do
        return None
    if not code:
        return None
    said.seek(0)
    text = said.read().decode(errors="replace").strip().splitlines()
    return text[-1] if text else f"{cmd[0]} stopped with error {code}"


def find(words, content=False):
    """Paths with these words in their name, or inside them."""
    def lines(*cmd, secs=20):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=secs, stdin=subprocess.DEVNULL).stdout.splitlines()
        except (OSError, subprocess.TimeoutExpired):
            return []
    if content:
        tool = ["rg", "-il", "--fixed-strings"] if shutil.which("rg") else ["grep", "-rIil", "--exclude-dir=.*", "--exclude-dir=node_modules", "-F"]
        return lines(*tool, "--", words, str(HOME), secs=30)
    escaped = re.sub(r"([\\*?\[\]])", r"\\\1", words)
    # the index is usually a day old, so look through the home folder itself as well
    near = lines("find", str(HOME), "-maxdepth", "8", "-name", ".*", "!", "-path", str(HOME), "-prune", "-o",
                 "-name", "node_modules", "-prune", "-o", "-iname", f"*{escaped}*", "-print")
    tool = shutil.which("plocate") or shutil.which("locate")
    far = lines(tool, "-i", "-b", "-l", "3000", "--", f"*{escaped}*") if tool else []
    return list(dict.fromkeys(near + [p for p in far if os.path.lexists(p)]))


def trash(paths):
    """The Trash every Linux desktop shares. Returns an error text, or nothing."""
    if shutil.which("gio"):
        r = subprocess.run(["gio", "trash", "--", *paths], capture_output=True, text=True)
        if not r.returncode:
            return None
    files, info = DATA / "Trash/files", DATA / "Trash/info"
    files.mkdir(parents=True, exist_ok=True)
    info.mkdir(parents=True, exist_ok=True)
    for p in paths:
        base, n = os.path.basename(p.rstrip("/")), 1
        name = base
        while os.path.lexists(files / name) or (info / f"{name}.trashinfo").exists():
            n += 1
            name = f"{base}.{n}"
        (info / f"{name}.trashinfo").write_text(f"[Trash Info]\nPath={quote(p)}\nDeletionDate={time.strftime('%Y-%m-%dT%H:%M:%S')}\n")
        try:
            shutil.move(p, files / name)
        except OSError as e:
            (info / f"{name}.trashinfo").unlink()
            return str(e)
    return None
