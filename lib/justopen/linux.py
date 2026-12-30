"""Linux versions of the commands that need something else than on a Mac. Loaded after system.py and look.py, and replaces theirs."""
import os, re, shlex, shutil, signal, socket, subprocess, sys, time
from pathlib import Path

from . import desktop, look, system
from .core import HOME, RUN_DIR, match, rank, save
from .registry import COMMANDS, command
from .system import FIND, MAC, PROC, TOOLS, background, choose, confirm, expand, out, quiet, short, size
from .workspaces import running, started_at


def first(what, *ways):
    """The first of these commands whose tool is installed."""
    for cmd in ways:
        if shutil.which(cmd[0]):
            return cmd
    sys.exit(f"o: {what} needs one of these: {', '.join(dict.fromkeys(c[0] for c in ways))}")


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


# ---------- find and files ----------
@command("recent", "", "files you changed in the last 3 days", FIND, safe=True)
def recent(ctx, args):
    paths = out("find", str(HOME), "-maxdepth", "6", "-name", ".*", "!", "-path", str(HOME), "-prune", "-o",
                "(", "-name", "node_modules", "-o", "-name", "__pycache__", "-o", "-name", "snap", ")", "-prune", "-o",
                "-type", "f", "!", "-name", "*.zwc", "!", "-name", "*.pyc", "-mtime", "-3", "-print").splitlines()
    paths = sorted((p for p in paths if os.path.exists(p)), key=os.path.getmtime, reverse=True)
    return choose(ctx, [("file", os.path.basename(p), p) for p in paths[:200]], "nothing recent")


@command("reveal", "<path>", "show a file in your file manager", FIND, 1, 1)
def reveal(ctx, args):
    p = expand(args)[0]
    return quiet(desktop.reveal(p), f"→ {short(p)}")


@command("emptytrash", "", "delete everything in the Trash for good (asks first)", FIND)
def emptytrash(ctx, args):
    if not confirm(ctx, "Permanently delete everything in the Trash? This can't be undone."):
        return 1
    if shutil.which("gio"):
        return quiet(["gio", "trash", "--empty"], "Trash emptied")
    for d in ("files", "info"):
        shutil.rmtree(desktop.DATA / "Trash" / d, ignore_errors=True)
    print("Trash emptied")
    return 0


@command("zip", "<path>", "compress a file or folder", FIND, 1, 1)
def zip_(ctx, args):
    import zipfile
    src = expand(args)[0].rstrip("/")
    if os.path.exists(src + ".zip"):
        sys.exit(f"o: {short(src)}.zip already exists")
    top = os.path.dirname(src)
    with zipfile.ZipFile(src + ".zip", "x", zipfile.ZIP_DEFLATED) as z:
        for folder, _, names in os.walk(src) if os.path.isdir(src) else [(top, [], [os.path.basename(src)])]:
            z.write(folder, os.path.relpath(folder, top)) if folder != top else None
            for n in names:
                p = os.path.join(folder, n)
                if os.path.isfile(p):
                    z.write(p, os.path.relpath(p, top))
    print(f"→ {short(src)}.zip")
    return 0


@command("extract", "<archive>", "unpack zip, tar, gz, 7z, rar... into its own folder", FIND, 1, 1)
def extract(ctx, args):
    src = expand(args)[0]
    if not re.search(r"\.(zip|jar|7z|rar)$", src, re.I):  # tar here does not read these, the one on a Mac does
        return mac_extract(ctx, args)
    stem = src.rsplit(".", 1)[0]
    if os.path.exists(stem):
        sys.exit(f"o: {short(stem)} already exists")
    if re.search(r"\.(zip|jar)$", src, re.I):
        try:
            shutil.unpack_archive(src, stem, "zip")
        except (OSError, shutil.ReadError, ValueError) as e:
            shutil.rmtree(stem, ignore_errors=True)
            sys.exit(f"o: could not unpack {short(src)}: {e}")
    else:
        os.mkdir(stem)
        cmd = first("this archive", ["7z", "x", "-y", f"-o{stem}", src], ["7zz", "x", "-y", f"-o{stem}", src], ["bsdtar", "-xf", src, "-C", stem])
        if subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode:
            return 1
    print(f"→ {short(stem)}")
    return 0


mac_extract = system.extract


# ---------- control the computer ----------
def power_supply():
    for d in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        return f"{read(d / 'capacity')}%", read(d / "status").lower()
    return None


@command("info", "", "this computer at a glance", MAC, safe=True)
def info(ctx, args):
    disk = shutil.disk_usage("/")
    name = re.search(r'^PRETTY_NAME="?([^"\n]*)', read("/etc/os-release"), re.M)
    chip = re.search(r"^(?:model name|Model)\s*:\s*(.*)", read("/proc/cpuinfo"), re.M)
    mem = re.search(r"MemTotal:\s*(\d+)", read("/proc/meminfo"))
    up, batt = int(float((read("/proc/uptime") or "0").split()[0])), power_supply()
    for k, v in (("system", name[1] if name else "Linux"), ("chip", chip[1] if chip else os.uname().machine),
                 ("memory", f"{int(mem[1]) / 2**20:.0f} GB" if mem else "?"), ("disk", f"{size(disk.free)} free of {size(disk.total)}"),
                 ("battery", ", ".join(batt) if batt else "none"),
                 ("uptime", f"{up // 86400}d {up % 86400 // 3600}h {up % 3600 // 60}m"), ("address", local_ip() or "offline")):
        print(f"  {k:<9}{v}")
    return 0


@command("battery", "", "battery level", MAC, safe=True)
def battery(ctx, args):
    print(", ".join(power_supply() or ["no battery"]))
    return 0


@command("vol", "<0-100>", "set the volume", MAC, 1, 1)
def vol(ctx, args):
    if not args[0].isdigit():
        sys.exit("o: use a number: o vol 40")
    v = min(100, int(args[0]))
    return quiet(first("the volume", ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{v}%"],
                       ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{v}%"], ["amixer", "-q", "sset", "Master", f"{v}%"]), f"volume {v}")


def sound(name, on):
    @command(name, "", f"sound {'on' if on else 'off'}", MAC)
    def run(ctx, args):
        off = "0" if on else "1"
        return quiet(first("the sound", ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", off], ["pactl", "set-sink-mute", "@DEFAULT_SINK@", off],
                           ["amixer", "-q", "sset", "Master", "unmute" if on else "mute"]), "sound on" if on else "muted")


sound("mute", False)
sound("unmute", True)


@command("dark", "", "switch between light and dark mode", MAC)
def dark(ctx, args):
    first("dark mode", ["gsettings"])
    key = ["org.gnome.desktop.interface", "color-scheme"]
    new = "default" if "dark" in out("gsettings", "get", *key) else "prefer-dark"
    return quiet(["gsettings", "set", *key, new], "switched appearance")


@command("wifi", "[on|off]", "Wi-Fi status, or turn it on or off", MAC, 0, 1, soft=True)
def wifi(ctx, args):
    first("Wi-Fi", ["nmcli"])
    if not args:
        net = re.search(r"^yes:(.*)", out("nmcli", "-t", "-f", "active,ssid", "dev", "wifi"), re.M)
        print(f"Wi-Fi: {out('nmcli', 'radio', 'wifi')}" + (f", on {net[1]}" if net else ""))
        return 0
    if args[0] not in ("on", "off"):
        sys.exit("o: use: o wifi on  or  o wifi off")
    return quiet(["nmcli", "radio", "wifi", args[0]], f"Wi-Fi {args[0]}")


# page: (GNOME, KDE)
PANES = {"wifi": ("wifi", "kcm_networkmanagement"), "bluetooth": ("bluetooth", "kcm_bluetooth"), "network": ("network", "kcm_networkmanagement"),
         "sound": ("sound", "kcm_pulseaudio"), "display": ("display", "kcm_kscreen"), "battery": ("power", "kcm_powerdevilprofilesconfig"),
         "privacy": ("privacy", "kcm_recentFiles"), "keyboard": ("keyboard", "kcm_keyboard"), "mouse": ("mouse", "kcm_mouse"),
         "notifications": ("notifications", "kcm_notifications"), "appearance": ("background", "kcm_lookandfeel"),
         "users": ("system", "kcm_users"), "apps": ("applications", "kcm_componentchooser"), "printers": ("printers", "kcm_printer_manager")}
system.PANES = PANES


@command("settings", "[page]", "open a settings page: " + ", ".join(list(PANES)[:6]) + "...", MAC, 0, 1, soft=True)
def settings(ctx, args):
    if not args:
        bad = desktop.start(first("settings", *([t] for t in ("gnome-control-center", "systemsettings", "systemsettings5",
                                                              "xfce4-settings-manager", "cinnamon-settings", "mate-control-center"))))
        print(f"o: {bad}" if bad else "→ Settings", file=sys.stderr if bad else sys.stdout)
        return int(bool(bad))
    best = rank(args[0], [("file", k, k) for k in PANES], {}, 1)
    if not best or best[0][1] < 55:
        sys.exit("o: pages are: " + ", ".join(PANES))
    name = best[0][0][1]
    bad = desktop.start(first("settings", ["gnome-control-center", PANES[name][0]], ["systemsettings", PANES[name][1]],
                              ["systemsettings5", PANES[name][1]], ["xfce4-settings-manager"], ["cinnamon-settings", name]))
    print(f"o: {bad}" if bad else f"→ Settings: {name}", file=sys.stderr if bad else sys.stdout)
    return int(bool(bad))


@command("shot", "[area|window]", "screenshot to the Desktop", MAC, 0, 1)
def shot(ctx, args):
    how = args[0] if args else ""
    if how not in ("", "area", "window"):
        sys.exit("o: use: o shot, o shot area  or  o shot window")
    folder = HOME / "Desktop" if (HOME / "Desktop").is_dir() else HOME
    p = str(folder / time.strftime("o-shot-%Y-%m-%d-%H%M%S.png"))
    pick = {"area": 0, "window": 1, "": 2}[how]
    ways = [["gnome-screenshot", *(["-a"], ["-w"], [])[pick], "-f", p], ["spectacle", "-bn", ("-r", "-a", "-f")[pick], "-o", p],
            ["scrot", *(["-s"], ["-u"], [])[pick], p]]
    if shutil.which("grim") and (how != "area" or shutil.which("slurp")):
        ways.insert(0, ["sh", "-c", 'grim -g "$(slurp)" "$1"' if how == "area" else 'grim "$1"', "sh", p])
    subprocess.run(first("a screenshot", *ways), capture_output=True)
    if not os.path.exists(p):
        print("o: no screenshot taken", file=sys.stderr)
        return 1
    print(f"→ {short(p)}")
    return 0


@command("awake", "[minutes|off]", "stop the computer from sleeping", MAC, 0, 1)
def awake(ctx, args):
    st = running("awake")
    if st:
        os.killpg(st["pid"], signal.SIGTERM)
        (RUN_DIR / "awake.json").unlink()
    if args == ["off"]:
        print("normal sleep is back")
        return 0
    if args and not args[0].isdigit():
        sys.exit("o: use: o awake, o awake 60  or  o awake off")
    first("this", ["systemd-inhibit"])
    p = background(["systemd-inhibit", "--what=idle:sleep", "--who=o", "--why=o awake", "sleep", str(int(args[0]) * 60) if args else "infinity"])
    save(RUN_DIR / "awake.json", {"pid": p.pid, "started": started_at(p.pid)})
    print(f"staying awake {'for ' + args[0] + ' minutes' if args else 'until you run: o awake off'}")
    return 0


@command("lock", "", "lock the screen", MAC)
def lock(ctx, args):
    for cmd in (["loginctl", "lock-session"], ["xdg-screensaver", "lock"]):
        if shutil.which(cmd[0]) and not subprocess.run(cmd, capture_output=True).returncode:
            print("locked")
            return 0
    print("o: this desktop does not let o lock the screen", file=sys.stderr)
    return 1


@command("screenoff", "", "turn the display off", MAC)
def screenoff(ctx, args):
    return quiet(first("this", ["xset", "dpms", "force", "off"]), "display off")


@command("sleep", "", "put the computer to sleep", MAC)
def sleep(ctx, args):
    return quiet(["systemctl", "suspend"], "going to sleep")


def power(name, verb, question, *cmd):
    @command(name, "", f"{verb} (asks first)", MAC)
    def run(ctx, args):
        return quiet(list(cmd), f"{verb}...") if confirm(ctx, question) else 1


power("restart", "restart", "Restart this computer now?", "systemctl", "reboot")
power("shutdown", "shut down", "Shut down this computer now?", "systemctl", "poweroff")
power("logout", "log out", "Log out now?", "loginctl", "terminate-user", str(os.getuid()))


# ---------- processes and network ----------
def listeners():
    rows = set()
    for line in out("ss", "-Hltnp").splitlines():
        port = re.search(r":(\d+)\s", line)
        who = re.findall(r'\("([^"]+)",pid=(\d+)', line)
        rows |= {(int(port[1]), int(p), n) for n, p in who} or {(int(port[1]), 0, "another user's program")}
    return sorted(rows)


if shutil.which("ss"):  # it is on nearly every Linux; lsof often is not
    system.listeners = listeners


@command("top", "", "what is using the processor and memory", PROC, safe=True)
def top(ctx, args):
    rows = []
    for line in out("ps", "-eo", "pid=,pcpu=,rss=,comm=").splitlines():
        pid, cpu, rss, name = line.split(None, 3)
        rows.append((float(cpu), int(rss) * 1024, name, pid))
    for title, key in (("processor", 0), ("memory", 1)):
        print(f"  most {title}")
        for r in sorted(rows, key=lambda r: r[key], reverse=True)[:7]:
            print(f"    {(f'{r[0]:.0f}%' if key == 0 else size(r[1])):>8}  {r[2]}  (pid {r[3]})")
    return 0


@command("quit", "<app>", "ask an app to close", PROC, 1, 9)
def quit_(ctx, args):
    mine = {}
    for line in out("ps", "-xo", "pid=,args=").splitlines():
        pid, cmd = line.split(None, 1)
        mine.setdefault(os.path.basename(cmd.split()[0]), []).append(int(pid))
    pool = [("app", name, name) for name in mine]
    for _, name, path in desktop.apps():  # "chrome" is what people type, google-chrome-stable is what runs
        prog = os.path.basename((desktop.launch(path) or [""])[0])
        pool += [("app", name, prog)] if prog in mine else []
    best = rank(" ".join(args), pool, {}, 1)
    if not best or match(" ".join(args), best[0][0]) < 55:
        sys.exit(f"o: no running app matches '{' '.join(args)}'")
    if not confirm(ctx, f"Close {best[0][0][1]}?"):
        return 1
    for pid in mine[best[0][0][2]]:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    print(f"asked {best[0][0][1]} to close")
    return 0


def local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # nothing is sent; it only picks the way out
            return s.getsockname()[0]
        except OSError:
            return ""


system.local_ip = local_ip


# ---------- everyday tools ----------
def clipboard(*, write):
    ways = [["wl-copy"] if write else ["wl-paste", "-n"]] if os.environ.get("WAYLAND_DISPLAY") else []
    ways += [["xclip", "-selection", "clipboard", *([] if write else ["-o"])], ["xsel", "-b", "-i" if write else "-o"]]
    if desktop.WSL:
        ways.insert(0, ["clip.exe"] if write else ["powershell.exe", "-NoProfile", "-c", "Get-Clipboard"])
    return first("the clipboard", *ways)


@command("copy", "[text]", "copy text, or whatever is piped in", TOOLS, 0, 9999)
def copy(ctx, args):
    data = " ".join(args).encode() if args else b"" if sys.stdin.isatty() else sys.stdin.buffer.read()
    if not data:
        sys.exit("o: nothing to copy. Try: o copy hello  or  ls | o copy")
    subprocess.run(clipboard(write=True), input=data, check=True, stdout=subprocess.DEVNULL)
    print("copied")
    return 0


@command("paste", "", "print the clipboard", TOOLS, safe=True)
def paste(ctx, args):
    return subprocess.run(clipboard(write=False)).returncode


def notification(text, title):
    return first("a notification", ["notify-send", "--app-name=o", "--", title, text])


@command("timer", "<10m> [label]", "a notification after 30s, 10m or 1h", TOOLS, 1, 99)
def timer(ctx, args):
    m = re.fullmatch(r"(\d+)([smh]?)", args[0])
    if not m:
        sys.exit("o: use: o timer 10m tea")
    secs = int(m[1]) * {"s": 1, "m": 60, "": 60, "h": 3600}[m[2]]
    label = " ".join(args[1:]) or "Time is up"
    background([sys.executable, "-c", "import subprocess,sys,time; time.sleep(int(sys.argv[1])); subprocess.run(sys.argv[2:])",
                str(secs), *notification(label, "o timer")])
    print(f"timer set for {time.strftime('%H:%M:%S', time.localtime(time.time() + secs))}: {label}")
    return 0


def append(path, line, done):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(line + "\n")
    print(f"{done} {short(str(path))}")
    return 0


@command("note", "<text>", "add a line to today's notes in ~/notes", TOOLS, 1, 9999)
def note(ctx, args):
    return append(HOME / "notes" / time.strftime("%Y-%m-%d.md"), f"- {time.strftime('%H:%M')} {' '.join(args)}", "saved to")


@command("remind", "<text>", "add a line to your list in ~/.todo", TOOLS, 1, 9999)
def remind(ctx, args):
    return append(HOME / ".todo", " ".join(args), "added to")


@command("say", "<text>", "speak out loud", TOOLS, 1, 9999)
def say(ctx, args):
    text = " ".join(args)
    return quiet(first("speaking", ["spd-say", "-w", "--", text], ["espeak-ng", "--", text], ["espeak", "--", text]), "said it")


@command("music", "play|pause|next|prev", "control the player that is running", TOOLS, 1, 1, soft=True)
def music(ctx, args):
    verb = {"play": "play", "pause": "pause", "next": "next", "prev": "previous"}.get(args[0])
    if not verb:
        sys.exit("o: use: o music play, pause, next or prev")
    return quiet(first("music", ["playerctl", verb]), f"music: {args[0]}")


def package_tool():
    """(install, upgrade) for this system."""
    sudo = [] if os.getuid() == 0 else ["sudo"]
    for tool, add, up in (("apt-get", ["install"], [["update"], ["upgrade"]]), ("dnf", ["install"], [["upgrade"]]),
                          ("pacman", ["-S"], [["-Syu"]]), ("zypper", ["install"], [["update"]]), ("apk", ["add"], [["upgrade", "--update-cache"]])):
        if shutil.which(tool):
            return [*sudo, tool, *add], [[*sudo, tool, *u] for u in up]
    if shutil.which("brew"):
        return ["brew", "install"], [["brew", "upgrade"]]
    sys.exit("o: no package manager found that o knows")


@command("install", "<package>", "install an app or tool with your system's package manager", TOOLS, 1, 99)
def install(ctx, args):
    if any(a.startswith("-") for a in args):
        sys.exit("o: only names here, no options")
    cmd = [*package_tool()[0], *args]
    print("→ " + shlex.join(cmd), flush=True)
    return subprocess.run(cmd).returncode


@command("upgrade", "", "upgrade everything installed with your system's package manager", TOOLS)
def upgrade(ctx, args):
    for cmd in package_tool()[1]:
        print("→ " + shlex.join(cmd), flush=True)
        if subprocess.run(cmd).returncode:
            return 1
    return 0


# ---------- the terminal ----------
@command("show", "<picture>", "draw a picture right in the terminal (uses chafa)", look.TERM, 1, 1, safe=True, soft=True)
def show(ctx, args):
    p = expand(args)[0]
    return subprocess.run(first("drawing a picture", ["chafa", p], ["timg", p], ["viu", p])).returncode


def not_here(name, why):
    c = COMMANDS[name]
    COMMANDS[name] = c._replace(listed=False, func=lambda ctx, args: sys.exit(f"o: {why}"))


not_here("mirror", "the mirror only works on a Mac so far")
look.PARTS["hotkey"] = lambda ctx, args: sys.exit("o: on Linux, set a key for your terminal in your desktop's keyboard settings")
