"""Tests run the real command in a throwaway home, with `open` and friends replaced by stubs.

Commands that delete, stop or power off are never executed here, not even to see them refuse:
they are checked with --dry-run and by testing their safety rules as plain functions.
"""
import json, os, pty, re, select, shutil, socket, subprocess, sys, tempfile, time, unittest
from collections import namedtuple
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))
from justopen import cli, core, framework, system  # noqa: E402,F401
from justopen.registry import COMMANDS  # noqa: E402

STUBS = ("open", "osascript", "pmset", "networksetup", "screencapture", "brew", "mdfind", "say", "trash", "launchctl", "lsappinfo", "tmux")
NO_ACT = ("trash", "emptytrash", "kill", "quit", "restart", "shutdown", "logout", "sleep", "screenoff", "lock", "uninstall")


MAC = sys.platform == "darwin"
only_mac = unittest.skipUnless(MAC, "only on a Mac")
APPS = ("Calculator", "System Settings", "Disk Utility", "Safari", "Terminal", "TextEdit")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Base(unittest.TestCase):
    def setUp(self):
        self.home = Path(os.path.realpath(tempfile.mkdtemp(prefix="o-test-")))
        self.addCleanup(shutil.rmtree, self.home, True)
        self.bin, self.calls = self.home / "stubs", self.home / "calls"
        self.bin.mkdir()
        for name in STUBS:
            f = self.bin / name
            f.write_text(f'#!/bin/sh\necho "{name} $*" >> "{self.calls}"\n')
            f.chmod(0o755)
        self.env = {"HOME": str(self.home), "PATH": f"{self.bin}:{ROOT}/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                    "TERM": "xterm-256color", "LANG": "en_US.UTF-8", "SHELL": "/bin/zsh", "PYTHONDONTWRITEBYTECODE": "1"}
        self.config = self.home / ".config" / "o"
        if not MAC:
            share = self.home / "share/applications"
            share.mkdir(parents=True)
            self.env.update(XDG_DATA_DIRS=str(share.parent), XDG_CURRENT_DESKTOP="")
            for name, says in (("xdg-open", "open"), ("launch", "launch"), ("notify-send", "notify-send"), ("dbus-send", "dbus-send")):
                (self.bin / name).write_text(f'#!/bin/sh\necho "{says} $*" >> "{self.calls}"\n')
                (self.bin / name).chmod(0o755)
            for app in APPS:
                (share / f"{app.replace(' ', '')}.desktop").write_text(f'[Desktop Entry]\nType=Application\nName={app}\nExec=launch "{app}" %U\n')

    def o(self, *args, ok=None, env=None):
        words = [a for a in args if a not in ("-n", "-y")]
        assert "-n" in args or not words or words[0] not in NO_ACT, f"tests must not run {words[0]}"
        r = subprocess.run([str(ROOT / "bin/o"), *args], env={**self.env, **(env or {})}, capture_output=True,
                           text=True, cwd=self.home, stdin=subprocess.DEVNULL)
        if ok is not None:
            self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def called(self):
        return self.calls.read_text() if self.calls.exists() else ""

    def folder(self, *parts, **files):
        d = self.home.joinpath("Desktop", *parts)
        d.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (d / name.replace("__", ".")).write_text(text)
        return d

    def zsh(self, code):
        r = subprocess.run(["zsh", "-ic", code], env=self.env, capture_output=True, text=True, cwd=self.home,
                           stdin=subprocess.DEVNULL, timeout=60)
        return r.stdout, r.stderr


class Opening(Base):
    def test_apps(self):
        self.assertIn("Calculator", self.o("-n", "calculator", ok=True))
        self.assertIn("System Settings" if MAC else "would run: o settings", self.o("-n", "settings", ok=True))
        self.assertIn("Disk Utility", self.o("-n", "disk", "utility", ok=True))

    def test_sites_searches_and_ports(self):
        self.o("github.com", ok=True)
        self.o("yt", "a", "b&c", ok=True)
        self.o("3000", ok=True)
        self.assertEqual(self.called().splitlines(), [
            "open https://github.com", "open https://www.youtube.com/results?search_query=a+b%26c",
            "open http://localhost:3000"])

    def test_files_and_open_in(self):
        d = self.folder("myproj", notes__txt="x")
        self.o("myproj", ok=True)
        self.o("notes.txt", "in", "textedit", ok=True)
        self.assertIn(f"open {d}\n", self.called())
        self.assertRegex(self.called(), rf"(open -a \S*TextEdit.app|launch TextEdit) {d}/notes.txt")

    def opens(self, words, *expected):
        out = self.o("-n", *words.split(), ok=True)
        for e in expected:
            self.assertIn(e, out, words)

    def test_sites_by_name(self):
        for words, url in {"youtube": "https://www.youtube.com\n", "insta": "https://www.instagram.com",
                           "hacker news": "https://news.ycombinator.com", "yutube": "https://www.youtube.com",
                           "youtube lofi beats": "youtube.com/results?search_query=lofi+beats",
                           "google maps new york": "google.com/maps/search/new+york",
                           "gh torvalds/linux": "https://github.com/torvalds/linux\n",
                           "someone@example.com": "mailto:someone@example.com"}.items():
            self.opens(words, url)

    def test_app_and_project_in_any_order(self):
        self.folder("Work", "Edutech")
        self.folder("Work", "edu-tech-web-app", index__html="x")
        for words in ("term edutech", "edutech terminal", "edutech in terminal", "terminal with edutech", "term edutch"):
            self.opens(words, "Work/Edutech in Terminal")
        self.opens("term edutech web", "edu-tech-web-app in Terminal")
        self.opens("term .", "~ in Terminal")
        self.o("term edutech", ok=True)  # quoted
        how = "open -a /System/Applications/Utilities/Terminal.app" if MAC else "launch Terminal"
        self.assertIn(f"{how} {self.home}/Desktop/Work/Edutech", self.called())
        self.assertIn("nothing called 'zzqqxx'", self.o("term", "zzqqxx", ok=False))

    def test_app_and_far_folder_in_any_order(self):
        far = self.home / "code" / "a" / "b" / "atlas"  # only Spotlight finds this one
        far.mkdir(parents=True)
        (self.bin / "mdfind").write_text(f'#!/bin/sh\ncase "$*" in *\\"\\*atlas\\*\\"*) echo "{far}";; esac\n')
        for words in ("terminal atlas", "atlas in terminal", "atlas terminal", "atlas term"):
            self.opens(words, "code/a/b/atlas in Terminal")
        if MAC:
            self.assertNotIn("atlas in", self.o("-n", "atla", "terminal"))  # part of a name is not enough this far away

    def test_a_file_named_like_an_app_still_opens(self):
        self.folder("terminal notes")
        self.opens("terminal notes", "Desktop/terminal notes\n")

    @only_mac  # on Linux the whole home folder counts as near
    def test_a_far_file_named_like_an_app_is_offered_first(self):
        both = [self.home / "code" / n for n in ("atlas", "atlas terminal")]
        for d in both:
            d.mkdir(parents=True)
        (self.bin / "mdfind").write_text(f'#!/bin/sh\ncase "$*" in *"atlas terminal"*) echo "{both[1]}";; *) echo "{both[0]}";; esac\n')
        self.assertIn("folder: ~/code/atlas terminal", self.o("-n", "atlas", "terminal", ok=False))

    def test_browser_and_page(self):
        self.opens("safari youtube", "https://www.youtube.com in Safari")
        self.opens("yt lofi in safari", "search_query=lofi in Safari")
        self.opens("safari best pizza", "google.com/search?q=best+pizza in Safari")

    def test_several_at_once(self):
        self.opens("youtube, reddit, calculator", "youtube.com", "reddit.com", "Calculator")
        self.opens("yt hello, world", "search_query=hello%2C+world")

    def test_nicknames(self):
        self.opens("prefs", "System Settings")
        self.assertIn("o install vivaldi" if MAC else "not installed", self.o("vivaldi", ok=False))
        self.assertIn("term", self.o("apps", "terminal", ok=True))
        self.o("add", "tt", "terminal", ok=True)
        self.opens("tt", "Terminal")
        from justopen.names import NICKS
        for kind, table in NICKS.items():
            seen = [n for name, nicks in table.items() if not name.startswith(("IntelliJ", "Grok", "Devin")) for n in nicks]
            self.assertEqual(len(seen), len(set(seen)), f"two {kind}s share a nickname")

    def test_remembered_choice(self):
        d = self.folder("alpha-one")
        self.config.mkdir(parents=True)
        (self.config / "learned.json").write_text(json.dumps({"qqz": ["folder", "alpha-one", str(d)]}))
        self.opens("qqz", "alpha-one")
        self.assertIn("alpha-one", self.o("list", ok=True))
        self.o("rm", "qqz", ok=True)
        self.o("-n", "qqz", ok=False)

    def test_scripts_are_shown_not_run(self):
        d = self.folder("x", hello__command="echo hi")
        self.o("hello.command", ok=True)
        self.assertEqual(self.called(), f"open -R {d}/hello.command\n" if MAC else f"open {d}\n")

    def test_shortcuts(self):
        self.o("add", "npm", "https://npmjs.com/search?q={q}", ok=True)
        self.assertIn("q=left+pad", self.o("-n", "npm", "left", "pad", ok=True))
        self.o("rm", "npm", ok=True)
        self.o("rm", "so", ok=True)
        listing = self.o("list")
        self.assertNotIn("npm", listing)
        self.assertNotIn("stackoverflow", listing)
        self.o("add", "kill", "/tmp", ok=False)

    def test_damaged_settings_are_reported(self):
        self.config.mkdir(parents=True)
        (self.config / "shortcuts.json").write_text("{oops")
        self.assertIn("not valid JSON", self.o("vsc", ok=False))
        self.assertIn("damaged", self.o("doctor", ok=False))


class Safety(Base):
    def test_dry_run_never_acts(self):
        for name, c in COMMANDS.items():
            if not c.safe:
                self.assertIn("would run", self.o("-n", name, *["x"] * c.min, ok=True), name)
        self.assertEqual(self.called(), "")

    def test_a_guess_never_picks_a_command(self):
        for guess in ("shutdow", "emptytras", "restar", "logou"):
            self.assertNotIn("would run", self.o("-n", guess))

    def test_confirm(self):
        ctx = namedtuple("Ctx", "yes tty")
        with self.assertRaises(SystemExit):
            system.confirm(ctx(False, False), "?")
        self.assertTrue(system.confirm(ctx(True, False), "?"))

    def test_protected_folders(self):
        home = str(core.HOME)
        for p in ("/", os.path.dirname(home), home, home + "/Documents", home + "/Library", "/System/Library", "/usr/local"):
            self.assertTrue(system.protected(p), p)
        for p in (home + "/Desktop/old.txt", home + "/Documents/a/b", "/Applications/Some.app"):
            self.assertFalse(system.protected(p), p)

    def test_text_is_passed_as_data(self):
        self.o("note", 'x" & (beep) & "', ok=True)
        if MAC:
            self.assertTrue(self.called().rstrip().endswith('end run x" & (beep) & "'))
        else:
            self.assertIn('x" & (beep) & "', next((self.home / "notes").glob("*.md")).read_text())

    def test_calc(self):
        self.assertEqual(self.o("calc", "12*(3+4)"), "84\n")
        for bad in ("9**9**9", "1/0", "abs(1)"):
            self.o("calc", bad, ok=False)


class System(Base):
    def test_zip_and_extract(self):
        d = self.folder("pack", a__txt="hello")
        self.o("zip", str(d), ok=True)
        self.o("extract", str(d) + ".zip", ok=False)  # the folder is already there
        d.rename(d.with_name("moved"))
        self.o("extract", str(d) + ".zip", ok=True)
        self.assertEqual((d / "pack" / "a.txt").read_text(), "hello")
        (self.home / "bad.zip").write_text("nope")
        self.o("extract", "bad.zip", ok=False)
        self.assertFalse((self.home / "bad").exists())

    def test_ports_sees_a_listener(self):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            self.assertIn((s.getsockname()[1], os.getpid()), [r[:2] for r in system.listeners()])

    def test_read_only_commands(self):
        for cmd in ("info", "top", "help", "version", "changelog"):
            self.assertTrue(self.o(cmd, ok=True).strip(), cmd)


class Workspaces(Base):
    @unittest.skipUnless(shutil.which("npm"), "needs npm")
    def test_from_start_to_stop(self):
        port = free_port()
        self.folder("shop", package__json=json.dumps(
            {"scripts": {"dev": f"python3 -m http.server {port} --bind 127.0.0.1"}}))
        env = {"PATH": self.env["PATH"] + ":" + os.path.dirname(shutil.which("npm"))}
        try:
            self.o("start", "shop", ok=True, env=env)
            self.assertIn(f"open http://127.0.0.1:{port}", self.called())
            self.assertIn("already running", self.o("shop", ok=True, env=env))
        finally:
            self.assertIn("stopped shop", self.o("stop", "shop"))
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), 1)

    def test_crash_is_explained(self):
        self.folder("api", Makefile="serve:\n\techo boom; exit 3\n")
        self.assertIn("boom", self.o("start", "api", ok=False))
        self.assertIn("○ api", self.o("ws"))

    def test_two_matching_projects_are_not_guessed(self):
        self.folder("a", "site", package__json="{}")
        self.folder("b", "site", package__json="{}")
        self.assertIn("several projects", self.o("start", "site", ok=False))

    def test_token_in_git_remote_is_not_shown(self):
        d = self.folder("priv", package__json="{}")
        (d / ".git").mkdir()
        (d / ".git/config").write_text('[remote "origin"]\n\turl = https://user:SECRET@github.com/me/priv.git\n')
        text = self.o("-n", "start", "priv", ok=True)
        self.assertIn("https://github.com/me/priv", text)
        self.assertNotIn("SECRET", text)


class Framework(Base):
    def git(self, cwd, *a):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, env=self.env,
                       check=True, capture_output=True)

    def test_setup_is_repeatable_and_reversible(self):
        rc = self.home / ".zshrc"
        rc.write_text("export MINE=1\n")
        self.o("setup", ok=True)
        once = rc.read_text()
        self.assertIn("already connected", self.o("setup", ok=True))
        self.assertEqual(rc.read_text(), once)
        self.assertEqual(len(list(self.home.glob(".zshrc.before-o-*"))), 1)
        self.assertIn("so they win", self.o("doctor"))
        framework.edit_rc(rc, "")
        self.assertEqual(rc.read_text().strip(), "export MINE=1")

    def test_block_from_when_it_was_called_just_o(self):
        rc = self.home / ".zshrc"
        rc.write_text("mine=1\n# >>> just-o >>>\nif [ -r /old ]; then source /old; fi\n# <<< just-o <<<\nmore=2\n")
        self.o("setup", "zsh", ok=True)
        text = rc.read_text()
        self.assertNotIn(">>> just-o", text)
        self.assertEqual(text.count(">>> justopen >>>"), 1)
        self.assertTrue("mine=1" in text and "more=2" in text)

    def test_fresh_shell(self):
        self.o("setup", ok=True)
        out, err = self.zsh('whence -w o gs; print -r -- "$PROMPT"; print "${functions[compdef]:+comp}"')
        self.assertEqual(err.strip(), "")
        for want in ("o: alias", "gs: alias", "❯", "comp"):
            self.assertIn(want, out)

    def test_all_plugins_and_themes_load_cleanly(self):
        self.o("setup", ok=True)
        self.o("plugin", "enable", *[p.name for p in (ROOT / "plugins").iterdir() if p.is_dir()], ok=True)
        for theme in (ROOT / "themes").glob("*.zsh-theme"):
            self.o("theme", "set", theme.stem, ok=True)
            out, err = self.zsh('for f in $precmd_functions; do $f; done; print -P -- "$PROMPT$RPROMPT"')
            self.assertEqual(err.strip(), "", theme.stem)
            self.assertTrue(out.strip(), theme.stem)

    def test_every_theme_can_be_previewed(self):
        shown = self.o("theme", "preview", "all", ok=True)
        mine, theirs = framework.available_themes()
        self.assertGreater(len(mine + theirs), 143)
        parts = re.split(r"\n\n(?=[^\n]+\n)", "\n" + shown)
        drawn = {n for n in mine + theirs if any(p.startswith(n + "\n") and "ls -la" in p for p in parts)}
        if shown.count("ls -la") < len(mine + theirs):
            # a busy machine can stall for longer than the time limit once; a theme that is broken fails again
            for n in [n for n in mine + theirs if n not in drawn]:
                self.assertIn("ls -la", self.o("theme", "preview", n, ok=True), n)

    def test_more_than_oh_my_zsh(self):
        every = framework.abouts()
        self.assertGreater(len(every), 381)
        self.assertEqual([n for n in every if n not in framework.FETCHED and not framework.plugin_dirs(n)], [])
        names, funcs = framework.shortcuts_in("git")
        self.assertGreater(len(names), 209)
        for d in (ROOT / "plugins").iterdir():  # ours adds to theirs and never changes what a shortcut means
            theirs = ROOT / "omz/plugins" / d.name / f"{d.name}.plugin.zsh"
            if theirs.exists():
                read = re.compile(r"^ *alias (?:-g )?([\w.-]+)=(.*)", re.M)
                old, new = dict(read.findall(theirs.read_text())), dict(read.findall((d / theirs.name).read_text()))
                self.assertEqual({k: new[k] for k in new if k in old}, {}, d.name)

    # ---- the five things that used to be wrong ----
    def test_your_own_settings_win(self):
        rc = self.home / ".zshrc"
        rc.write_text("# mine\nexport PATH=$HOME/tools:$PATH\n\n# my look\nPROMPT='mine> '\nalias ll='ls -1'\nbindkey -v\nunsetopt share_history\n")
        self.o("setup", ok=True)
        text = rc.read_text()
        self.assertLess(text.index("tools:"), text.index("justopen"))
        self.assertLess(text.index("justopen"), text.index("# my look"))
        out, err = self.zsh('print -r -- $PROMPT; alias ll; bindkey -lL main; [[ -o share_history ]] || print private')
        self.assertEqual(err, "")
        for want in ("mine>", "ll='ls -1'", "viins", "private"):
            self.assertIn(want, out)

    def test_setup_moves_an_old_block_up(self):
        rc = self.home / ".zshrc"
        rc.write_text("alias ll='ls -1'\n\n" + framework.block_for("zsh") + "\n")
        self.assertIn("Run: o setup", self.o("doctor"))
        self.o("setup", ok=True)
        self.assertLess(rc.read_text().index("justopen"), rc.read_text().index("alias ll"))
        self.assertIn("so they win", self.o("doctor"))

    def test_new_tools_get_completions(self):
        self.o("setup", ok=True)
        place = self.home / ".config/o/completions"
        place.mkdir()
        self.assertIn("none", self.zsh('print ${_comps[newtool1]:-none}')[0])
        (place / "_newtool1").write_text("#compdef newtool1\n_message hi\n")
        self.assertIn("_newtool1", self.zsh('print ${_comps[newtool1]:-none}')[0])
        time.sleep(1.1)
        self.zsh("true")
        dump = next((self.home / ".cache/o").glob("zcompdump-*[0-9]"))
        before = dump.stat().st_mtime_ns
        self.zsh("true")
        self.assertEqual(dump.stat().st_mtime_ns, before)  # and nothing is worked out again without a reason

    def test_a_slow_git_does_not_hold_up_the_prompt(self):
        slow = self.bin / "git"
        slow.write_text("#!/bin/sh\ncase $1 in status) sleep 3; echo '# branch.head slowbranch' ;; *) exec /usr/bin/git \"$@\" ;; esac\n")
        slow.chmod(0o755)
        self.o("setup", ok=True)
        out = self.press_keys(b"print now-$(( 40 + 2 ))\r", wait=1.5, after=4)
        early, late = out
        self.assertIn("now-42", early)
        self.assertNotIn("slowbranch", early)
        self.assertIn("slowbranch", late)

    def press_keys(self, keys, wait, after):
        """What shows up `wait` seconds after typing, and what follows without touching anything."""
        self.zsh("true")  # first-time work is not what this measures
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.home)
            os.execve("/bin/zsh" if os.path.exists("/bin/zsh") else shutil.which("zsh"), ["zsh", "-i"], {**self.env, "PATH": f"{self.bin}:{self.env['PATH']}"})
        parts = []
        for send, secs in ((b"", 2.0), (keys, wait), (b"", after)):
            os.write(fd, send)
            text, end = b"", time.time() + secs
            while time.time() < end:
                if select.select([fd], [], [], 0.05)[0]:
                    text += os.read(fd, 65536)
            parts.append(text.decode(errors="replace"))
        os.write(fd, b"\x03exit\r")
        time.sleep(0.3)
        os.close(fd)
        os.waitpid(pid, 0)
        return parts[1:]

    def test_a_failed_update_is_not_tried_in_every_window(self):
        home = self.home / "copy"
        shutil.copytree(ROOT, home, ignore=shutil.ignore_patterns(".git", "*.zwc", "node_modules"))
        (home / "bin/o").write_text(f"#!/bin/sh\necho tried >> {self.home}/tries\nexit 1\n")
        self.config.mkdir(parents=True)
        (self.config / "last_update").write_text("1000\n")
        (self.config / "update_mode").write_text("auto\n")
        (self.home / ".zshrc").write_text(f"source {home}/shell/o.zsh\n")
        for _ in range(3):
            self.assertEqual(self.zsh("true")[1], "")
        time.sleep(0.5)
        self.assertEqual((self.home / "tries").read_text().split(), ["tried"])

    def test_docker_leaves_d_alone(self):
        self.o("setup", ok=True)
        self.o("plugin", "enable", "docker", ok=True)
        self.assertIn("d: function", self.zsh("whence -w d")[0])

    # ---- coming from Oh My Zsh ----
    OMZ_RC = """# my setup
export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="robbyrussell"
plugins=(
  git   # the best one
  mine z
)
source $ZSH/oh-my-zsh.sh
alias ll='ls -1'
"""

    def with_omz(self):
        mine = self.home / ".oh-my-zsh/custom/plugins/mine"
        mine.mkdir(parents=True)
        (mine / "mine.plugin.zsh").write_text("alias frommine=yes\n")
        (self.home / ".oh-my-zsh/custom/more.zsh").write_text("alias fromcustom=yes\n")
        (self.home / ".oh-my-zsh/oh-my-zsh.sh").write_text("omz() { : }\n")
        rc = self.home / ".zshrc"
        rc.write_text(self.OMZ_RC)
        return rc

    def test_switch_and_back(self):
        rc = self.with_omz()
        self.assertIn("git, mine, z", self.o("switch", ok=True))
        out, err = self.zsh("alias gst frommine fromcustom ll; whence -w omz z; print -r -- $PROMPT; alias '...'")
        self.assertEqual(err, "")
        for want in ("gst='git status'", "frommine=yes", "fromcustom=yes", "ll='ls -1'", "omz: function", "git_prompt_info", "../.."):
            self.assertIn(want, out)
        self.assertIn("already switched", self.o("switch", ok=True))
        self.assertIn("already connected", self.o("setup", ok=True))  # which must not move it
        self.o("switch", "back", ok=True)
        self.assertTrue(rc.read_text().startswith(self.OMZ_RC))

    def test_plugins_line_in_zshrc_is_kept_up(self):
        rc = self.with_omz()
        self.o("switch", ok=True)
        self.o("plugin", "enable", "docker", "sudo", ok=True)
        self.o("plugin", "disable", "z", ok=True)
        self.o("theme", "set", "clean", ok=True)
        text = rc.read_text()
        self.assertIn("git   # the best one\n  mine \n  docker sudo\n)", text)
        self.assertIn('ZSH_THEME="o/clean"', text)
        self.assertEqual(self.config.joinpath("enabled").read_text().strip() if self.config.joinpath("enabled").exists() else "", "")

    def test_omz_command(self):
        self.o("setup", ok=True)
        out, err = self.zsh("omz plugin load web-search; whence -w google; omz theme use robbyrussell; print -r -- $PROMPT; omz plugin info sudo; omz version")
        self.assertEqual(err, "")
        for want in ("google: alias", "git_prompt_info", "sudo", "justopen"):
            self.assertIn(want, out)

    def test_branch_names_are_inert_in_the_prompt(self):
        self.o("setup", ok=True)
        d = self.folder("repo")
        self.git(d, "init", "-b", "x$(echo${IFS}RAN)%n")
        (d / "new").write_text("")
        out, _ = self.zsh(f'cd {d}; for f in $precmd_functions; do $f; done; print -P -- "$PROMPT"')
        self.assertIn("x$(echo${IFS}RAN)%n", out)
        self.assertIn("*", out)

    def test_cd_jump_and_mkcd(self):
        self.o("setup", ok=True)
        d = self.folder("deep", "invoices-2024")
        out, _ = self.zsh("o cd invoices; pwd; o mkcd new; pwd; o cd nothing-like-this; pwd")
        self.assertEqual(out.split(), [str(d), str(d / "new"), str(d / "new")])
        far = self.home / "elsewhere" / "farplace"
        far.mkdir(parents=True)
        self.zsh(f"cd {far}")  # visited once, so it can be found from now on
        self.assertIn(str(far), self.zsh("o cd farpl; pwd")[0])

    def test_no_quotes_needed_in_zsh(self):
        self.o("setup", ok=True)
        (self.home / "t.zsh").write_text("o calc 2*3\no https://x.com/?q=1\n")
        out, err = self.zsh("source ./t.zsh")
        self.assertIn("6", out, err)
        self.assertIn("open https://x.com/?q=1", self.called())

    def test_on_top_of_oh_my_zsh(self):
        omz = self.home / ".oh-my-zsh"
        omz.mkdir()
        (omz / "oh-my-zsh.sh").write_text("omz() { : }\nPROMPT='theirs> '\nalias gs='their gs'\n")
        (self.home / ".zshrc").write_text(f"source {omz}/oh-my-zsh.sh\n")
        self.assertIn("keeping its theme", self.o("setup", ok=True))
        out, err = self.zsh('print -r -- "$PROMPT"; alias gs; whence -w o')
        self.assertEqual(err.strip(), "")
        for want in ("theirs>", "their gs", "o: alias"):
            self.assertIn(want, out)

    def test_plugin_from_git(self):
        src = self.home / "hello"
        src.mkdir()
        (src / "hello.plugin.zsh").write_text("hi() { print hi-there }\n")
        self.git(src, "init", "-q"); self.git(src, "add", "."); self.git(src, "commit", "-qm", "x")
        self.o("setup", ok=True)
        self.assertIn("needs a yes", self.o("plugin", "add", str(src), ok=False))
        self.o("-y", "plugin", "add", str(src), ok=True)
        self.assertIn("hi-there", self.zsh("hi")[0])
        self.o("plugin", "enable", "../../etc", ok=False)
        self.o("theme", "set", "../x", ok=False)

    def test_versions_agree(self):
        self.assertEqual(json.loads((ROOT / "package.json").read_text())["version"], framework.version())
        self.assertIn(f"## {framework.version()}\n", (ROOT / "CHANGELOG.md").read_text())

    def test_installed_by_homebrew_or_npm(self):
        ignore = shutil.ignore_patterns(".git", "__pycache__", ".installed")
        cellar = self.home / "brew/Cellar/justopen/1.0.0/libexec"
        shutil.copytree(ROOT, cellar, ignore=ignore)
        (self.home / "brew/opt").mkdir()
        (self.home / "brew/opt/justopen").symlink_to(cellar.parent)
        modules = self.home / "lib/node_modules/justopen"
        shutil.copytree(ROOT, modules, ignore=ignore)
        npm = self.bin / "npm"
        npm.write_text(f'#!/bin/sh\necho "npm $*" >> "{self.calls}"\n')
        npm.chmod(0o755)

        def run(root, *a):
            r = subprocess.run([str(root / "bin/o"), *a], env=self.env, capture_output=True, text=True)
            return r.stdout + r.stderr
        self.assertIn("(brew)", run(cellar, "version"))
        run(cellar, "setup")
        rc = (self.home / ".zshrc").read_text()
        self.assertIn("brew/opt/justopen/libexec/shell/o.zsh", rc)  # still right after an upgrade
        self.assertNotIn("Cellar", rc)
        self.assertIn("brew/opt/justopen", self.zsh("print $O_HOME")[0])
        run(cellar, "update")
        both = "brew update --quiet\nbrew upgrade justopen\n"  # refresh first, or a new version is missed
        self.assertIn(both, self.called())
        self.calls.unlink()
        (self.bin / "brew").write_text(f'#!/bin/sh\necho "brew $*" >> "{self.calls}"\n[ "$1" != update ]\n')
        self.assertIn("could not refresh", run(cellar, "update"))
        self.assertIn(both, self.called())  # a failed refresh does not stop the upgrade
        self.assertIn("(npm)", run(modules, "version"))
        run(modules, "update")
        self.assertIn("npm install -g justopen@latest", self.called())

    def test_terminal_still_opens_if_o_was_deleted(self):
        (self.home / ".zshrc").write_text(f"{framework.BEGIN}\nif [ -r /gone/o.zsh ]; then source /gone/o.zsh; fi\n{framework.END}\n")
        self.assertEqual(self.zsh("print fine")[1], "")

    def test_own_command(self):
        self.o("new", "hey", ok=True)
        self.assertIn("hello from hey", self.o("hey", ok=True))
        self.o("new", "kill", ok=False)
        self.assertIn("hey", self.o("_complete", ""))

    def test_bash(self):
        self.o("setup", "bash", ok=True)
        d = self.folder("bashdir")
        r = subprocess.run(["/bin/bash", "-lic" if MAC else "-ic",
                            "o cd bashdir; pwd; COMP_WORDS=(o plug); COMP_CWORD=1; _o_complete; echo $COMPREPLY"],
                           env=self.env, capture_output=True, text=True, cwd=self.home, stdin=subprocess.DEVNULL)
        self.assertIn(str(d), r.stdout, r.stderr)
        self.assertIn("plugin", r.stdout)

    def test_install_and_update(self):
        origin, dest = self.home / "origin", self.home / ".justopen"
        shutil.copytree(ROOT, origin, ignore=shutil.ignore_patterns(".git", "__pycache__", ".installed"))
        self.git(origin, "init", "-q", "-b", "main")
        self.git(origin, "add", "-A"); self.git(origin, "commit", "-qm", "one")

        def install():
            return subprocess.run(["sh", str(ROOT / "tools/install.sh")], capture_output=True, text=True,
                                  env={**self.env, "O_REMOTE": f"file://{origin}"})

        def mine(*a):
            r = subprocess.run([str(dest / "bin/o"), *a], env=self.env, capture_output=True, text=True)
            return r.stdout + r.stderr
        r = install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(str(dest), (self.home / ".zshrc").read_text())
        self.assertIn("up to date", mine("update"))
        (origin / "VERSION").write_text("9.9.9\n")
        self.git(origin, "commit", "-qam", "two")
        self.assertIn("updated", mine("update"))
        self.assertIn("9.9.9", mine("version"))
        (dest / "VERSION").write_text("edited")
        self.assertIn("local edits", mine("update"))
        self.assertIn("already", install().stdout)


class Picker(Base):
    def keys(self, *keys, args=("-n",)):
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.home)
            os.execve(str(ROOT / "bin/o"), ["o", *args], self.env)
        text = b""

        def read(secs):
            nonlocal text
            end = time.time() + secs
            while time.time() < end:
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        text += os.read(fd, 65536)
                    except OSError:
                        return
        read(1.5)
        for k in keys:
            os.write(fd, k)
            read(0.4)
        read(1)
        os.waitpid(pid, 0)
        return re.sub(rb"\x1b\[[0-9;?]*[A-Za-z]", b"", text).decode(errors="replace")

    def test_type_and_enter(self):
        self.assertIn("would open: Calculator", self.keys(b"calculator", b"\r"))

    def test_a_language_that_is_not_installed(self):
        self.env.update(LANG="xx_YY.UTF-8", LC_ALL="xx_YY.UTF-8")
        self.assertIn("would open: Calculator", self.keys(b"calculator", b"\r"))

    def test_a_pick_is_remembered(self):
        away = tempfile.mkdtemp(prefix="o-away-")
        self.addCleanup(shutil.rmtree, away, True)
        far = (self.home / "Library" if MAC else Path(away)) / "qqz-plans"  # only a search of the whole computer finds this one
        far.mkdir(parents=True)
        for tool in ("mdfind", "plocate"):
            (self.bin / tool).write_text(f'#!/bin/sh\necho "{far}"\n')
            (self.bin / tool).chmod(0o755)
        self.assertIn("remembered: o qqz", self.keys(b"\r", args=("qqz",)))
        for tool in ("mdfind", "plocate"):
            (self.bin / tool).write_text("#!/bin/sh\n")
        self.assertIn("qqz-plans", self.o("-n", "qqz", ok=True))

    def test_escape_opens_nothing(self):
        self.assertNotIn("would", self.keys(b"calc", b"\x1b"))


class Window(Base):
    """o look, o mirror, o record and friends, in a real terminal."""
    def tty(self, cmd, *steps, wait=20, env=None):
        """Run in a terminal; each step is (text to wait for, keys to send). Returns all output and the exit code."""
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.home)
            os.execvpe(cmd[0], cmd, {**self.env, "COLORTERM": "truecolor", "SHELL": "/bin/sh", **(env or {})})
        seen, steps = b"", list(steps)
        end = time.time() + wait
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    data = b""
                if not data:
                    break
                seen += data
            if steps and steps[0][0].encode() in seen:
                os.write(fd, steps.pop(0)[1])
                time.sleep(0.2)
        else:
            os.kill(pid, 9)
        code = os.waitpid(pid, 0)[1]
        self.assertFalse(steps, f"never saw {steps[:1]} in {seen[-400:]}")
        return seen.decode(errors="replace"), code

    def look(self, *args):
        text, code = self.tty([str(ROOT / "bin/o"), "look", *args])
        self.assertEqual(code, 0, text)
        return text

    def test_colors(self):
        self.assertIn("\033]11;#282a36\007", self.look("colors", "dracula"))
        self.assertIn("dracula", self.o("look", ok=True))
        new_window = self.tty(["zsh", "-c", f"O_CONFIG={self.config}; . {ROOT}/shell/look.sh"])[0]
        self.assertIn("\033]4;1;#ff5555\007", new_window)
        self.assertEqual("", self.zsh(f"O_CONFIG={self.config}; . {ROOT}/shell/look.sh")[0])  # not into a pipe
        self.look("colors", "github-light", "nord")
        self.assertTrue((self.config / "look/colors.dark").exists())
        self.assertIn("\033]111\007", self.look("colors", "off"))
        self.assertFalse(list((self.config / "look").glob("colors*")))
        self.assertIn("no colours called", self.o("look", "colors", "zzz", ok=False))
        from justopen.look import SCHEMES
        for name, s in SCHEMES.items():
            self.assertEqual(19, len([c for c in s if re.fullmatch("[0-9a-f]{6}", c)]), name)

    def test_colour_files_from_elsewhere(self):
        import plistlib
        lines = ["background = #101010", "foreground = eeeeee"] + [f"palette = {i}=#0000{i:02x}" for i in range(16)]
        (self.home / "a theme").write_text("\n".join(lines))
        self.assertIn("]4;15;#00000f", self.look("colors", "a theme"))
        c = {"Red Component": 1.0, "Green Component": 0.5, "Blue Component": 0}
        keys = ["Background Color", "Foreground Color"] + [f"Ansi {i} Color" for i in range(16)]
        (self.home / "b.itermcolors").write_bytes(plistlib.dumps({k: c for k in keys}))
        self.assertIn("]11;#ff8000", self.look("colors", "b.itermcolors"))
        (self.home / "c").write_text("hello")
        self.assertIn("not a colour scheme", self.o("look", "colors", "c", ok=False))

    def test_cursor_notify_and_start(self):
        self.assertIn("\033[6 q", self.look("cursor", "bar", "steady"))
        self.assertIn("bar steady", self.o("look", ok=True))
        self.o("look", "cursor", "round", ok=False)
        self.o("look", "notify", "2m", ok=True)
        self.assertEqual("120", (self.config / "look/notify").read_text())
        self.o("look", "notify", "soon", ok=False)
        self.o("look", "start", "last", ok=True)
        there = self.folder("there")
        (self.config / "look/last").write_text(f"{there}\n")
        for shell in ("zsh", "bash"):
            r = subprocess.run([shell, "-c", f'unset SHLVL; O_CONFIG={self.config}; SHLVL=1; . {ROOT}/shell/look.sh; pwd'],
                               env=self.env, cwd=self.home, capture_output=True, text=True)
            self.assertEqual(str(there), r.stdout.strip(), r.stderr)
        self.assertIn("Apple's Terminal", self.o("look", "font", "14", ok=False))
        self.assertIn("look has no", self.o("look", "wobble", ok=False))

    def test_a_long_command_sends_a_notification(self):
        self.o("setup", "zsh", ok=True)
        self.o("look", "notify", "1s", ok=True)
        self.o("look", "cursor", "bar", ok=True)
        text, _ = self.tty(["zsh", "-i"], ("133;A", b"sleep 1.3; false\r"), ("133;D;1", b"exit\r"))
        self.assertIn("\033[5 q", text)
        end = time.time() + 5
        while "sleep" not in self.called() and time.time() < end:
            time.sleep(0.1)
        self.assertRegex(self.called(), r"display notification.* Failed after 1s sleep" if MAC else r"notify-send .*sleep.* Failed after 1s")

    @only_mac
    def test_hotkey(self):
        app = {"__CFBundleIdentifier": "com.example.term"}
        self.assertIn("don't know the key", self.o("look", "hotkey", "ctrl+zz", ok=False, env=app))
        self.assertIn("use a key with", self.o("look", "hotkey", "a", ok=False, env=app))
        plist = self.home / "Library/LaunchAgents/dev.justopen.hotkey.plist"
        self.assertFalse(plist.exists())
        self.o("look", "hotkey", "ctrl+opt+cmd+shift+f9", ok=True, env=app)
        self.assertIn("com.example.term", plist.read_text())
        self.assertIn("launchctl bootstrap", self.called())
        self.assertIn("brings Terminal up", self.o("look", "hotkey", "ctrl+opt+cmd+shift+f9", "terminal", ok=True, env=app))
        self.assertIn("com.apple.Terminal", plist.read_text())
        self.assertIn("no app called", self.o("look", "hotkey", "ctrl+opt+cmd+shift+f9", "zzqqxx", ok=False, env=app))
        self.o("look", "hotkey", "off", ok=True)
        self.assertFalse(plist.exists())

    @only_mac
    def test_mirror_and_pictures(self):
        (self.home / "Desktop").mkdir()
        text, code = self.tty([str(ROOT / "bin/o"), "mirror", "ascii"], ("q quit", b"s"), ("saved", b"x"), ("letters: 0 and 1", b"c"), ("color: blocks", b"q"),
                              wait=120, env={"O_MIRROR_TEST": "1"})  # a drawn face; tests never touch the camera
        self.assertEqual(code, 0, text[-300:])
        self.assertTrue(text.rstrip().endswith("\033[?1049l"))
        self.assertGreater(len(next((self.home / "Desktop").glob("mirror *.txt")).read_text().splitlines()), 10)
        text, _ = self.tty([str(ROOT / "bin/o"), "mirror", "ascii"], ("space freeze", b""), ("\033[?2026l\033[?2026h", b"q"),
                           env={"O_MIRROR_TEST": "dark"})  # a dim, grainy room still uses the whole range
        self.assertGreater(len(re.findall(r"[*#MW&8%B@$]", text)), 500)
        text, _ = self.tty([str(ROOT / "bin/o"), "mirror", "blue", "MISS", "YOU"], ("letters: words", b"q"), env={"O_MIRROR_TEST": "1"})
        self.assertIn("MISS YOU", re.sub(r"\033\[[\d;]*m", "", text))
        self.assertIn("needs a terminal", self.o("mirror", ok=False))
        self.assertIn("▀", self.o("show", "/System/Library/CoreServices/DefaultDesktop.heic", ok=True)
                      if os.path.exists("/System/Library/CoreServices/DefaultDesktop.heic") else "▀")
        self.assertIn("not a picture", self.o("show", str(ROOT / "README.md"), ok=False))
        self.assertIn("iPhone Mirroring" if os.path.exists("/System/Applications/iPhone Mirroring.app") else "",
                      self.o("-n", "iphone", "mirroring"))

    def test_record_and_replay(self):
        text, _ = self.tty([str(ROOT / "bin/o"), "record", "demo"], ("$ ", b"echo he''llo\r"), ("hello", b"exit\r"))
        self.assertIn("Saved", text)
        tape = self.config / "recordings/demo"
        self.assertEqual(0o600, tape.stat().st_mode & 0o777)
        self.assertIn("hello", self.tty([str(ROOT / "bin/o"), "replay", "demo"])[0])
        self.assertIn("demo", self.o("replay", ok=True))
        self.o("replay", "nope", ok=False)
        self.assertIn("letters", self.o("record", "../x", ok=False))

    def test_split(self):
        self.tty([str(ROOT / "bin/o"), "split", "down"])
        self.assertIn("split-window -v -c", self.called())
        self.o("split", ok=True, env={"TMUX": "x"})
        self.assertIn(f"tmux split-window -h -c {self.home}", self.called())


class Linux(Base):
    """The Linux side, also checked on a Mac by telling Python it runs on Linux."""
    def lin(self, *args, ok=True):
        code = "import sys; sys.platform = 'linux'; sys.path.insert(0, sys.argv.pop(1)); from justopen.cli import main; sys.exit(main(sys.argv[1:]))"
        r = subprocess.run([sys.executable, "-c", code, str(ROOT / "lib"), *args], env=self.lenv, capture_output=True, text=True,
                           cwd=self.home, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def setUp(self):
        super().setUp()
        share = self.home / ".local/share/applications"
        share.mkdir(parents=True, exist_ok=True)
        for name in ("xdg-open", "code", "firefox", "xclip", "apt-get", "sudo", "notify-send"):
            f = self.bin / name
            f.write_text(f'#!/bin/sh\necho "{name} $*" >> "{self.calls}"\n')
            f.chmod(0o755)
        (share / "code.desktop").write_text("[Desktop Entry]\nName=Visual Studio Code\nExec=code --new %F\nType=Application\n[Desktop Action x]\nExec=wrong\n")
        (share / "ff.desktop").write_text("[Desktop Entry]\nName=Firefox Web Browser\nExec=firefox %u\n")
        (share / "hidden.desktop").write_text("[Desktop Entry]\nName=Hidden\nExec=x\nNoDisplay=true\n")
        self.lenv = {**self.env, "XDG_DATA_DIRS": str(self.home / "none"), "XDG_DATA_HOME": str(self.home / ".local/share")}

    def test_opening(self):
        d = self.folder("shop", report__txt="x")
        self.lin("vsc")
        self.lin("vsc", "shop")
        self.lin("shop", "in", "vsc")
        self.lin("firefox", "github.com")
        self.lin("github.com")
        self.lin("report.txt")
        self.assertEqual(self.called().replace(" \n", "\n").splitlines(), ["code --new", f"code --new {d}", f"code --new {d}", "firefox https://github.com",
                                                      "xdg-open https://github.com", f"xdg-open {d}/report.txt"])
        self.assertNotIn("Hidden", self.lin("apps"))

    def test_trash_and_zip(self):
        d = self.folder("old", a__txt="keep")
        self.lin("zip", str(d))
        shutil.move(f"{d}.zip", self.home / "x.zip")
        self.lin("extract", str(self.home / "x.zip"))
        self.assertEqual((self.home / "x/old/a.txt").read_text(), "keep")
        from justopen import desktop
        old, desktop.DATA = desktop.DATA, self.home / "share"
        self.addCleanup(setattr, desktop, "DATA", old)
        path = os.environ["PATH"]
        os.environ["PATH"] = str(self.bin)
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        self.assertIsNone(desktop.trash([str(d)]))
        self.assertEqual((self.home / "share/Trash/files/old/a.txt").read_text(), "keep")
        self.assertIn(f"Path={d}", (self.home / "share/Trash/info/old.trashinfo").read_text())

    def test_a_file_newer_than_the_index_is_found(self):
        (self.bin / "plocate").write_text("#!/bin/sh\necho /etc/hosts\n")
        (self.bin / "plocate").chmod(0o755)
        self.folder("deep", hosts__txt="x")
        out = self.lin("find", "hosts")
        self.assertIn("deep/hosts.txt", out)
        self.assertIn("/etc/hosts", out)

    def test_a_started_app_outlives_o(self):
        app = self.home / "app"
        app.write_text(f'#!/bin/sh\nsleep 1.5; echo warning >&2 || exit 1; echo warning >&2 && echo alive > "{self.home}/alive"\n')
        app.chmod(0o755)
        (self.home / ".local/share/applications/slow.desktop").write_text(f"[Desktop Entry]\nName=Slowpoke\nExec={app}\n")
        self.lin("slowpoke")
        time.sleep(1.8)
        self.assertTrue((self.home / "alive").exists())

    def test_everyday_commands(self):
        self.lin("copy", "hi")
        self.lin("install", "jq")
        self.lin("install", "--reinstall", "jq", ok=False)
        self.assertIn("xclip -selection clipboard", self.called())
        self.assertRegex(self.called(), r"apt-get install jq")
        self.lin("note", "call", "home")
        self.assertIn("call home", next((self.home / "notes").glob("*.md")).read_text())
        self.lin("settings", ok=False)
        self.assertIn("only works on a Mac", self.lin("mirror", ok=False))
        self.assertNotIn("this Mac", self.lin("help"))


class Keys(Base):
    """Real key presses in a real terminal: what people coming from Oh My Zsh expect."""
    def press(self, shell, *keys):
        self.o("setup", shell, ok=True)
        history = self.home / f".{shell}_history"  # where macOS keeps it, whatever HISTFILE says
        history.write_text("export ONE=1\nls\nexport TWO=2\npwd\n")
        pid, fd = pty.fork()
        if pid == 0:
            os.chdir(self.home)
            os.execve(f"/bin/{shell}", [shell, "-il" if MAC else "-i"], self.env)
        text = b""

        def read(secs):
            nonlocal text
            end = time.time() + secs
            while time.time() < end:
                if select.select([fd], [], [], 0.05)[0]:
                    try:
                        text += os.read(fd, 65536)
                    except OSError:
                        return
        read(3)
        for k in (*keys, b"exit\r"):
            os.write(fd, k)
            read(0.6)
        os.close(fd)
        os.waitpid(pid, 0)
        return text.decode(errors="replace")

    def test_up_searches_history_for_what_was_typed(self):
        for shell, up in (("zsh", b"\x1bOA"), ("bash", b"\x1b[A")):
            self.assertIn("got-2", self.press(shell, b"export", up, b"\x05; echo got-$TWO\r"), shell)
            self.assertIn("got-1", self.press(shell, b"export", up, up, b"\x05; echo got-$ONE\r"), shell)

    def test_folder_shortcuts(self):
        (self.home / "projects/alpha").mkdir(parents=True)
        out = self.press("zsh", b"cd PROJ\t\r", b"alpha\r", b"/usr\r", b"2\r", b"echo in-${PWD##*/}\r", b"take a/b\r", b"echo in-${PWD##*/}\r")
        self.assertIn("in-projects", out)
        self.assertIn("in-b", out)


if __name__ == "__main__":
    unittest.main()
