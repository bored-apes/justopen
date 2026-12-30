"""The website's demo must answer like the real command. Needs node; skipped without it."""
import contextlib, io, json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))
from justopen import cli, core, names  # noqa: E402

TRY = """vsc atlas|atlas vsc|atlas cursor|novel zed|pixel-engine code|atla vsc|portfolo vsc|redit zed|ramen vsc|yutube zed|atlas preview|atlas in cursor|code atlas|atlas with zed|finder atlas|xcode pixel-engine|vsc novel|atlas vsc|atlas|pixel-engine
novel|goa|invoice march|invoice march in preview|preview invoice april|vsc|ps|ppt|qt|gc|tg|bks|vs code|visual studio|xl budget
yutube lofi beats|youtube lofi beats|yt|yt lofi|gh justopen|github torvalds/linux|safari gmail|gmail in arc|chrome github react|wiki ramen
gmail, teams, vsc portfolio|slack, spotify|github.com|localhost:3000|3000|you@example.com|portfolio|prtfolio|portfolo in vsc|holiday
budget|boarding pass|ramen|notes|sem 6|downloads|dl|gmail|claude|maps coffee near me|blender|opera github|figma|fig|hotstar|netfilx
disk utility|du|word brief|excel budget|vlc final|zzzqqq|vsc zzzqqq|netflix dark|spotify|spotify night drive|aurora|wallpapers in finder
shop in vsc|vsc shop|roadmap|northwind|clients in vsc|vsc northwind|chat gpt|chatgpt hello there|reddit mac apps|redit mac apps|tiny""".replace("\n", "|").split("|")


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Demo(unittest.TestCase):
    maxDiff = None

    def node(self, code):
        r = subprocess.run(["node", "-e", f"const E=require({json.dumps(str(ROOT / 'site/engine.js'))});{code}"],
                           capture_output=True, text=True, env={**os.environ, "TRY": json.dumps(TRY)})
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_names_are_current(self):
        text = (ROOT / "site/engine.js").read_text()
        # the site names no terminal apps, so those lines are left out there
        hidden = ("Terminal |", "iTerm |", "Warp |", "Ghostty |")
        self.assertIn("\n".join(x for x in names._APPS.split("\n") if not x.startswith(hidden)), text)
        self.assertIn(names._SITES, text)

    def test_no_terminal_apps_are_named(self):
        for f in (ROOT / "site").iterdir():
            found = re.findall(r"ghostty|iterm|\bwarp\b|kitty|alacritty|wezterm|oh.?my.?zsh|\bomz\b|\bTerminal\b(?! *[|{])", f.read_text(), re.I)
            self.assertEqual([], [x for x in found if x != "terminal"], f.name)

    def test_same_answers(self):
        sample = self.node("console.log(JSON.stringify(E.SAMPLE))")
        demo = self.node("console.log(JSON.stringify(JSON.parse(process.env.TRY).map(t=>E.makeMac(E.SAMPLE).run(t,false).lines)))")
        home = Path(os.path.realpath(tempfile.mkdtemp(prefix="o-site-")))
        self.addCleanup(shutil.rmtree, home, True)
        real = lambda p: p.replace("~", str(home), 1)  # noqa: E731
        for p in sample["files"]:
            if p.startswith("~"):
                f = Path(real(p))
                f.parent.mkdir(parents=True, exist_ok=True)
                f.mkdir(exist_ok=True) if p.endswith("/") else f.touch()

        def mdfind(cmd, **_):
            q = cmd[1].split('"*')[1].split('*"')[0].lower()
            paths = [real(p).rstrip("/") for p in sample["files"]]
            return mock.Mock(stdout="\n".join(p for p in paths if q in os.path.basename(p).lower()))
        folders = {p.rstrip("/") for p in sample["files"] if p.endswith("/")}
        isdir = os.path.isdir
        apps = [("app", n, f"/Applications/{n}.app") for n in sample["apps"]]
        spaces = {k: {**v, "dir": real(v["dir"])} for k, v in sample["workspaces"].items()}
        load = lambda path, default: spaces if path.name == "workspaces.json" else default  # noqa: E731
        with mock.patch.multiple(core, ON_MAC=True, HOME=home, apps=lambda: apps, load=load,
                                 FILE_ROOTS=[home / d for d in ("Desktop", "Documents", "Downloads")]), \
                mock.patch.multiple(cli, ON_MAC=True, HOME=home, apps=lambda: apps, load=load), \
                mock.patch.object(core.subprocess, "run", mdfind), mock.patch.dict(os.environ, HOME=str(home)), \
                mock.patch.object(core, "simple_commands", lambda: []), \
                mock.patch.object(os.path, "isdir", lambda p: str(p) in folders or isdir(p)):
            for text, got in zip(TRY, demo):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), self.subTest(text):
                    ctx = mock.Mock(do=core.Opener(True, {}), usage={}, tty=False)
                    cli.open_words(text.split(), ctx, dict(core.DEFAULTS))
                    want = out.getvalue().replace(str(home), "~").splitlines()
                    self.assertEqual([x.replace("→ ", "would open: ", 1) if x.startswith("→ ") else x for x in got], want)


if __name__ == "__main__":
    unittest.main()
