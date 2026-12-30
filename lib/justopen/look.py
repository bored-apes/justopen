"""The terminal window itself: colours, cursor, font, shortcut key, panes, recordings, pictures and the mirror."""
import hashlib, os, plistlib, re, shlex, shutil, subprocess, sys, time
from pathlib import Path

from .core import CONFIG, HOME, ON_MAC, apps, match, rank
from .registry import command
from .system import background, expand, out, quiet, script, short

TERM = "Your terminal"
LOOK, TAPES = CONFIG / "look", CONFIG / "recordings"
AGENT = "dev.justopen.hotkey"
PLIST = HOME / "Library" / "LaunchAgents" / f"{AGENT}.plist"

# name: background, text, cursor, then the 16 terminal colours
SCHEMES = {k: v.split() for k, v in {
    "aurora": "0f1230 e2e6ff ffb489 1c2050 ff7f9f 8fe3b0 ffd08a 7fa2ff c99bff 7fdcf0 c9cff5 5b64a8 ff9fb8 aef0c6 ffe0ae a3bcff dcbcff a6e9f7 ffffff",
    "catppuccin": "1e1e2e cdd6f4 f5e0dc 45475a f38ba8 a6e3a1 f9e2af 89b4fa f5c2e7 94e2d5 bac2de 585b70 f38ba8 a6e3a1 f9e2af 89b4fa f5c2e7 94e2d5 a6adc8",
    "dracula": "282a36 f8f8f2 f8f8f2 21222c ff5555 50fa7b f1fa8c bd93f9 ff79c6 8be9fd f8f8f2 6272a4 ff6e6e 69ff94 ffffa5 d6acff ff92df a4ffff ffffff",
    "gruvbox": "282828 ebdbb2 ebdbb2 282828 cc241d 98971a d79921 458588 b16286 689d6a a89984 928374 fb4934 b8bb26 fabd2f 83a598 d3869b 8ec07c ebdbb2",
    "monokai": "272822 f8f8f2 f8f8f0 272822 f92672 a6e22e f4bf75 66d9ef ae81ff a1efe4 f8f8f2 75715e f92672 a6e22e f4bf75 66d9ef ae81ff a1efe4 f9f8f5",
    "nord": "2e3440 d8dee9 d8dee9 3b4252 bf616a a3be8c ebcb8b 81a1c1 b48ead 88c0d0 e5e9f0 4c566a bf616a a3be8c ebcb8b 81a1c1 b48ead 8fbcbb eceff4",
    "one-dark": "282c34 abb2bf 528bff 282c34 e06c75 98c379 e5c07b 61afef c678dd 56b6c2 abb2bf 5c6370 e06c75 98c379 e5c07b 61afef c678dd 56b6c2 ffffff",
    "rose-pine": "191724 e0def4 e0def4 26233a eb6f92 31748f f6c177 9ccfd8 c4a7e7 ebbcba e0def4 6e6a86 eb6f92 31748f f6c177 9ccfd8 c4a7e7 ebbcba e0def4",
    "solarized-dark": "002b36 839496 93a1a1 073642 dc322f 859900 b58900 268bd2 d33682 2aa198 eee8d5 586e75 cb4b16 859900 b58900 268bd2 6c71c4 2aa198 fdf6e3",
    "tokyo-night": "1a1b26 c0caf5 c0caf5 15161e f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff a9b1d6 414868 f7768e 9ece6a e0af68 7aa2f7 bb9af7 7dcfff c0caf5",
    "catppuccin-light": "eff1f5 4c4f69 dc8a78 5c5f77 d20f39 40a02b df8e1d 1e66f5 ea76cb 179299 acb0be 6c6f85 d20f39 40a02b df8e1d 1e66f5 ea76cb 179299 bcc0cc",
    "github-light": "ffffff 1f2328 0969da 24292f cf222e 116329 4d2d00 0969da 8250df 1b7c83 6e7781 57606a a40e26 1a7f37 633c01 218bff a475f9 3192aa 8c959f",
    "solarized-light": "fdf6e3 657b83 586e75 073642 dc322f 859900 b58900 268bd2 d33682 2aa198 93a1a1 586e75 cb4b16 859900 b58900 268bd2 6c71c4 2aa198 657b83",
}.items()}
CURSORS = {"block": 1, "underline": 3, "bar": 5}  # one more = does not blink


def put(name, text):
    """A small file the shell integration reads, or None to go back to normal."""
    f = LOOK / name
    if text is None:
        f.unlink(missing_ok=True)
        return
    LOOK.mkdir(parents=True, exist_ok=True)
    f.write_text(text)


def get(name):
    try:
        return (LOOK / name).read_text()
    except OSError:
        return ""


def send(text):
    """Straight to the window, so it changes at once."""
    if sys.stdout.isatty():
        sys.stdout.write(text)
        sys.stdout.flush()


def codes(s):
    pal = "".join(f"\033]4;{i};#{c}\007" for i, c in enumerate(s[3:]))
    return f"\033]10;#{s[1]}\007\033]11;#{s[0]}\007\033]12;#{s[2]}\007{pal}"


# ---------- the helper: Swift, built once on this Mac ----------
def helper():
    src = Path(__file__).with_name("helper.swift")
    tool = CONFIG / "bin" / f"helper-{hashlib.sha256(src.read_bytes()).hexdigest()[:12]}"
    if tool.exists():
        return str(tool)
    if not shutil.which("swiftc") or not out("xcode-select", "-p"):
        sys.exit("o: this needs Apple's command line tools. Run: xcode-select --install")
    print("Getting this ready. Only the first time, and it can take a minute...", file=sys.stderr)
    tool.parent.mkdir(parents=True, exist_ok=True)
    tmp = tool.with_name(f"{tool.name}.{os.getpid()}")
    r = subprocess.run(["swiftc", "-O", "-swift-version", "5", str(src), "-o", str(tmp)], capture_output=True, text=True)
    if r.returncode:
        tmp.unlink(missing_ok=True)
        sys.exit("o: could not build it. " + (r.stderr.strip().splitlines() or ["Try: xcode-select --install"])[-1])
    tmp.replace(tool)
    for old in tool.parent.glob("helper-*"):  # from earlier versions, unless the shortcut key still runs it
        if old != tool and not (PLIST.exists() and old.name in PLIST.read_text(errors="replace")):
            old.unlink(missing_ok=True)
    return str(tool)


STYLES = ("color", "blue", "green", "pink", "ascii", "blocks")


@command("mirror", "[color|blue|green|pink|ascii|blocks]", "see yourself live, drawn in characters; add words to be drawn with them: o mirror hello", TERM, 0, 99)
def mirror(ctx, args):
    style, words = "color", list(args)
    if words and words[0].lower().replace("colour", "color") in STYLES:
        style = words.pop(0).lower().replace("colour", "color")
    words = "".join(c for c in " ".join(words)[:40] if c.isascii() and c.isprintable())
    if not ctx.tty:
        sys.exit("o: the mirror needs a terminal window")
    pretend = os.environ.get("O_MIRROR_TEST")
    test = ["--test", *(["--dark"] if pretend == "dark" else [])] if pretend else []
    code = subprocess.run([helper(), "mirror", style, words, *test, str(HOME / "Desktop")]).returncode
    if code < 0:  # macOS stops programs whose terminal never declared that it may use the camera
        subprocess.run(["stty", "sane"])
        sys.exit("o: this terminal app can't use the camera. Try o mirror in another one.")
    return code


@command("show", "<picture>", "draw a picture right in the terminal", TERM, 1, 1, safe=True, soft=True)
def show(ctx, args):
    return subprocess.run([helper(), "show", expand(args)[0]]).returncode


# ---------- panes and recordings ----------
@command("split", "[right|down|close]", "more than one terminal in the same window (uses tmux)", TERM, 0, 1, soft=True)
def split(ctx, args):
    way = args[0].lower() if args else "right"
    if way not in ("right", "down", "close"):
        sys.exit("o: use: o split right, down or close")
    if not shutil.which("tmux"):
        sys.exit("o: split needs tmux. Get it with: o install tmux")
    here, side = os.getcwd(), "-v" if way == "down" else "-h"
    if os.environ.get("TMUX"):
        return subprocess.run(["tmux", "kill-pane"] if way == "close" else ["tmux", "split-window", side, "-c", here]).returncode
    if way == "close":
        sys.exit("o: nothing is split here")
    if not ctx.tty:
        sys.exit("o: split needs a terminal window")
    return subprocess.run(["tmux", "new-session", "-c", here, ";", "set-option", "mouse", "on", ";",
                           "split-window", side, "-c", here]).returncode


@command("record", "[name]", "record this terminal until you type exit; o replay plays it back", TERM, 0, 1)
def record(ctx, args):
    if os.environ.get("O_RECORDING"):
        sys.exit("o: already recording. Type exit to stop.")
    name = args[0] if args else time.strftime("%Y-%m-%d-%H%M%S")
    if not re.fullmatch(r"\w[\w.-]*", name):
        sys.exit("o: use letters, numbers, dots and dashes for the name")
    if not ctx.tty:
        sys.exit("o: recording needs a terminal window")
    TAPES.mkdir(parents=True, exist_ok=True)
    TAPES.chmod(0o700)
    tape = TAPES / name
    if tape.exists():
        sys.exit(f"o: there is already a recording called {name}")
    os.close(os.open(tape, os.O_CREAT | os.O_WRONLY, 0o600))  # it holds whatever the screen showed
    print("Recording everything this window shows. Type exit to stop.")
    cmd = ["script", "-q", "-r", str(tape)] if ON_MAC else ["script", "-q", f"-t{tape}.times", str(tape)]
    subprocess.run(cmd, env={**os.environ, "O_RECORDING": name})
    print(f"Saved. Watch it with: o replay {name}   (delete it with: o trash {shlex.quote(short(str(tape)))})")
    return 0


@command("replay", "[name]", "play a recording back; without a name, list them", TERM, 0, 1, safe=True)
def replay(ctx, args):
    tapes = sorted(TAPES.iterdir(), key=os.path.getmtime, reverse=True) if TAPES.is_dir() else []
    tapes = [t for t in tapes if t.suffix != ".times"]
    if not args:
        for t in tapes:
            print(f"  {t.name:<24} {time.strftime('%d %b %H:%M', time.localtime(t.stat().st_mtime))}")
        if not tapes:
            print("no recordings yet. Make one with: o record")
        return 0
    tape = next((t for t in tapes if t.name == args[0]), None) or sys.exit(f"o: no recording called '{args[0]}'")
    return subprocess.run(["script", "-q", "-p", str(tape)] if ON_MAC else ["scriptreplay", f"{tape}.times", str(tape)]).returncode


# ---------- o look ----------
def read_scheme(path):
    """A colour file made for another terminal: .itermcolors, or lines like  background = #112233."""
    raw, s = Path(path).read_bytes(), [None] * 19
    names = {"background": 0, "foreground": 1, "cursor-color": 2, "cursor": 2}
    try:
        for key, c in plistlib.loads(raw).items():
            m = re.fullmatch(r"(Background|Foreground|Cursor|Ansi (\d+)) Color", key)
            if m and (not m[2] or int(m[2]) < 16):
                rgb = (min(255, max(0, round(float(c[n + " Component"]) * 255))) for n in ("Red", "Green", "Blue"))
                s[3 + int(m[2]) if m[2] else names[m[1].lower()]] = "%02x%02x%02x" % tuple(rgb)
    except Exception:  # not a property list, so read it as lines
        for line in raw.decode(errors="replace").splitlines():
            m = re.match(r"\s*(?:palette\s*=\s*(\d+)\s*=|color(\d+)\s|([a-z-]+)\s*[\s=])\s*#?([0-9a-fA-F]{6})\s*$", line)
            n = m and (m[1] or m[2])
            if n and int(n) < 16:
                s[3 + int(n)] = m[4].lower()
            elif m and m[3] in names:
                s[names[m[3]]] = m[4].lower()
    s[2] = s[2] or s[1]
    if None in s:
        sys.exit(f"o: {short(path)} is not a colour scheme o can read")
    return s


def scheme(name):
    path = os.path.expanduser(name)
    if name.lower() in SCHEMES:
        return SCHEMES[name.lower()]
    if os.path.isfile(path):
        return read_scheme(path)
    sys.exit(f"o: no colours called '{name}'. See them with: o look colors")


def colors(ctx, args):
    if not args:
        for name, s in SCHEMES.items():
            dots = "".join(f"\033[38;2;{int(c[:2], 16)};{int(c[2:4], 16)};{int(c[4:], 16)}m●" for c in s[4:10])
            bg, fg = (";".join(str(int(c[i:i + 2], 16)) for i in (0, 2, 4)) for c in s[:2])
            print(f"  \033[48;2;{bg}m\033[38;2;{fg}m {name:<18}{dots} \033[0m" if sys.stdout.isatty() else f"  {name}")
        print("\nUse one with: o look colors nord\nFollow light and dark mode: o look colors solarized-light solarized-dark"
              "\nA colour file you downloaded works too: o look colors ~/Downloads/mine.itermcolors")
        return
    if args == ["off"]:
        for f in ("colors", "colors.dark", "colors.name"):
            put(f, None)
        send("\033]104\007\033]110\007\033]111\007\033]112\007")
        print("colours are back to your terminal's own")
        return
    if len(args) > 2:
        sys.exit("o: use one name, or two: light first, then dark")
    both = [codes(scheme(a)) for a in args]
    put("colors", both[0])
    put("colors.dark", both[1] if len(both) > 1 else None)
    put("colors.name", " and ".join(short(a) for a in args))
    dark = len(both) > 1 and ("Dark" in out("defaults", "read", "-g", "AppleInterfaceStyle") if ON_MAC
                              else "dark" in out("gsettings", "get", "org.gnome.desktop.interface", "color-scheme"))
    send(both[dark])
    print("colours: " + get("colors.name"))


def cursor(ctx, args):
    if args == ["off"]:
        put("cursor", None)
        send("\033[0 q")
        print("cursor is back to your terminal's own")
        return
    if not args or args[0] not in CURSORS or args[1:] not in ([], ["steady"], ["blink"]):
        sys.exit("o: use: o look cursor bar, block or underline  (add steady to stop the blinking)")
    code = f"\033[{CURSORS[args[0]] + (args[1:] == ['steady'])} q"
    put("cursor", code)
    send(code)
    print("cursor: " + " ".join(args))


FONT = """tell application "Terminal"
  set here to missing value
  repeat with w in windows
    repeat with t in tabs of w
      try
        if tty of t is item 1 of argv then set here to t
      end try
    end repeat
  end repeat
  if here is missing value then error "can't tell which window this is"
  set profileName to name of current settings of here
  set was to (font name of here) & linefeed & (font size of here) & linefeed & profileName
  -- the open window and its profile (for new windows) are set separately
  if item 2 of argv is not "" then set font name of here to item 2 of argv
  if item 3 of argv is not "" then set font size of here to (item 3 of argv as integer)
  set font name of settings set profileName to font name of here
  set font size of settings set profileName to font size of here
  return was & linefeed & (font name of here) & linefeed & (font size of here)
end tell"""


def font(ctx, args):
    if os.environ.get("TERM_PROGRAM") != "Apple_Terminal":
        sys.exit("o: o can only change the font in Apple's Terminal. In this one, use its own settings.")
    if not args:
        sys.exit('o: use: o look font "SF Mono" 14  or just a size: o look font 14')
    before = get("font").split("\n")
    if args == ["off"]:
        if len(before) < 2:
            sys.exit("o: the font was not changed by o")
        name, pt = before[:2]
    else:
        pt = args[-1] if args[-1].isdigit() else ""
        name = " ".join(args[:-1] if pt else args)
        if pt and not 6 <= int(pt) <= 72:
            sys.exit("o: use a size from 6 to 72")
    tty = "/dev/" + out("ps", "-o", "tty=", "-p", str(os.getpid()))
    if "tty" not in tty[5:]:
        sys.exit("o: changing the font needs a terminal window")
    r = subprocess.run(script(FONT, tty, name, pt), capture_output=True, text=True)
    got = r.stdout.rstrip("\n").split("\n")
    if r.returncode or len(got) != 5:
        sys.exit("o: could not change the font. " + r.stderr.strip())
    if name and re.sub(r"\W", "", name).lower() not in re.sub(r"\W", "", got[3]).lower():
        sys.exit(f"o: no font called '{name}'. Font Book shows the ones you have.")
    if args == ["off"]:
        put("font", None)
    elif len(before) < 2:
        put("font", "\n".join(got[:3]))  # what to go back to
    print(f"font: {got[3]} {got[4]}, here and in new '{got[2]}' windows")


def seconds(text):
    m = re.fullmatch(r"(\d+)([sm]?)", text)
    return int(m[1]) * (60 if m[2] == "m" else 1) if m else 0


def notify(ctx, args):
    if args == ["off"]:
        put("notify", None)
        print("no more notifications when a command finishes")
    elif len(args) == 1 and seconds(args[0]):
        put("notify", str(seconds(args[0])))
        print(f"you get a notification when a command took longer than {args[0]} and you are in another app"
              "\nOpen a new window, or run: o reload")
    else:
        sys.exit("o: use: o look notify 30s  or  o look notify off")


def start_in(ctx, args):
    if args not in (["last"], ["home"]):
        sys.exit("o: use: o look start last  or  o look start home")
    put("start", "last" if args == ["last"] else None)
    print("new windows open in the folder you used last" if args == ["last"] else "new windows open in your home folder")


def hotkey_off():
    if PLIST.exists():
        subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{AGENT}"], capture_output=True)
        PLIST.unlink()
    put("hotkey", None)


def hotkey(ctx, args):
    if not args:
        sys.exit("o: use: o look hotkey ctrl+`  or  o look hotkey ctrl+` terminal  or  o look hotkey off")
    if args == ["off"]:
        hotkey_off()
        print("shortcut key removed")
        return
    app, spec, wanted = os.environ.get("__CFBundleIdentifier", ""), args[0], " ".join(args[1:])
    if wanted:  # any app will do, not only the one this runs in
        best = rank(wanted, apps(), {}, 1)
        if not best or match(wanted, best[0][0]) < 75:
            sys.exit(f"o: no app called '{wanted}'. See them with: o apps")
        app, name = out("defaults", "read", best[0][0][2] + "/Contents/Info", "CFBundleIdentifier"), best[0][0][1]
    else:
        name = out("osascript", "-e", "on run argv", "-e", "name of application id (item 1 of argv)", "-e", "end run", app) if app else ""
    if not app:
        sys.exit("o: can't tell which app to bring up. Name it: o look hotkey ctrl+` terminal")
    tool, had = helper(), get("hotkey")
    if had.startswith(spec + "\n"):
        hotkey_off()  # the same key again, maybe from another terminal: let go of it first
    r = subprocess.run([tool, "hotkey-check", spec], capture_output=True, text=True)
    if r.returncode:
        sys.exit(r.stderr.strip())
    hotkey_off()
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    PLIST.write_bytes(plistlib.dumps({"Label": AGENT, "ProgramArguments": [tool, "hotkey", spec, app], "RunAtLoad": True,
                                      "KeepAlive": {"SuccessfulExit": False}, "ThrottleInterval": 30,
                                      "LimitLoadToSessionType": "Aqua"}))
    r = subprocess.run(["launchctl", "bootstrap", f"gui/{os.getuid()}", str(PLIST)], capture_output=True, text=True)
    if r.returncode:
        PLIST.unlink()
        sys.exit("o: macOS would not start it. " + r.stderr.strip())
    put("hotkey", f"{spec}\n{app}")
    print(f"{spec} now brings {name or 'this terminal'} up from anywhere, and hides it again. It also starts when you log in."
          + ("" if wanted else "\nWant another app? Add its name: o look hotkey " + spec + " terminal"))


PARTS = {"colors": colors, "cursor": cursor, "font": font, "notify": notify, "start": start_in, "hotkey": hotkey}


@command("look", "[setting]", "change your terminal: colours, cursor, font, alerts and more", TERM, 0, 9, soft=True)
def look(ctx, args):
    part = args[0].lower().replace("colour", "color") if args else ""
    part = "colors" if part == "color" else part
    if part in PARTS:
        PARTS[part](ctx, [a.lower() if part != "colors" and part != "font" else a for a in args[1:]])
        return 0
    if args:
        sys.exit(f"o: look has no '{args[0]}'. It has: {', '.join(PARTS)}")
    shape = {codes_: name for name, n in CURSORS.items() for codes_, name in ((f"\033[{n} q", name), (f"\033[{n + 1} q", name + " steady"))}
    now = {"colors": get("colors.name"), "cursor": shape.get(get("cursor")), "font": "changed" if get("font") else "",
           "notify": get("notify") and f"after {get('notify')} seconds", "start": get("start") and "last folder",
           "hotkey": get("hotkey").split("\n")[0]}
    how = {"colors": "o look colors", "cursor": "o look cursor bar", "font": 'o look font "SF Mono" 14',
           "notify": "o look notify 30s", "start": "o look start last", "hotkey": "o look hotkey ctrl+`"}
    for k in PARTS:
        print(f"  {k:<8} {now[k] or 'as it came':<28} {how[k]}")
    print("\nAdd off to undo one: o look colors off")
    return 0


def finished(args):
    """Called by the shell after a long command. Quiet when you are already looking at this terminal."""
    if len(args) != 3:
        return 1
    took, code, name = args
    n = int(float(took))
    length = f"{n // 60}m {n % 60}s" if n >= 60 else f"{n}s"
    text = f"{'Finished' if code == '0' else 'Failed'} after {length}"
    if not ON_MAC:
        if shutil.which("notify-send"):
            background(["notify-send", "--app-name=o", "--", name, text])
        return 0
    front = out("lsappinfo", "info", "-only", "bundleid", out("lsappinfo", "front"))
    mine = os.environ.get("__CFBundleIdentifier", "")
    if mine and f'"{mine}"' in front:
        return 0
    background(script('display notification (item 1 of argv) with title (item 2 of argv) sound name "Glass"', text, name))
    return 0
