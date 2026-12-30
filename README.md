# justopen

[Website](https://justopen.dev/) · [Changelog](CHANGELOG.md)

Type just `o` and a few letters. Your computer does the rest.

```
o                       live picker: type to filter, arrows, Enter
o vsc                   open an app by its name, short name or initials
o vsc portfolio         open a project in that app; `o portfolio in vsc` works too
o youtube               open a website by name; about 100 are built in
o youtube lofi beats    search it
o safari gmail          open a page in a certain browser
o gmail, teams, vsc     open several things at once
o github.com            any address works     o 3000   open localhost:3000
o portfolio             open a project: editor + dev server + browser tabs
o find invoice          find a file anywhere on this computer
o kill 3000             stop whatever is on port 3000
o cd proj               jump to a folder by part of its name
```

Small typos are fine (`o yutube`), and when you pick something from the list, o remembers it for next time.
`o apps` and `o sites` show every name you can use.

`o help` lists everything. `o -n <anything>` shows what would happen without doing it.

## Install

macOS or Linux, with zsh or bash. On Linux you need `git`, `python3` and, for the full shell, `zsh`. Pick one:

**Homebrew**

```sh
brew tap bored-apes/justopen https://github.com/bored-apes/justopen
brew install bored-apes/justopen/justopen
o setup
```

**npm**

```sh
npm install -g justopen
o setup
```

**Neither**

```sh
sh -c "$(curl -fsSL https://raw.githubusercontent.com/bored-apes/justopen/main/tools/install.sh)"
```

Then open a new terminal window and type `o`. `o setup` adds three lines to your `.zshrc` (or `.bash_profile`), after
saving a backup. `o update` updates it, whichever way you installed it.

## Coming from Oh My Zsh

```sh
o switch
```

That is all. Your `plugins=(...)`, `ZSH_THEME`, custom folder, aliases, keys and even the `omz` command keep working: every
Oh My Zsh plugin and theme is built in, 397 plugins and 162 themes with ours. One line in `.zshrc` changes, a backup is
saved, and `o switch back` undoes it. Without `o switch`, o leaves Oh My Zsh alone and only adds itself on top.

What you get on top of what you know:

- a window that opens faster, and a prompt that never waits for git
- new tools get Tab completion in the next window, without deleting any cache
- `o plugin find aws`, `o plugin info git` and `o plugin load docker` to search, read about and try plugins
- `tips`, a plugin that tells you when there is a shorter way to type what you just typed
- and everything `o` opens

## Make it yours

| | |
|---|---|
| `o plugin list` | see plugins; `o plugin list all` shows all 397, `o plugin find aws` searches them |
| `o plugin info git` | what a plugin does, with every shortcut |
| `o plugin enable docker` | turn one on; `o plugin load docker` tries it in this window only |
| `o plugin add someone/their-plugin` | add a plugin from GitHub |
| `o theme preview` | see the themes; `o theme preview all` shows all 162 |
| `o theme set neon` | pick one; `o theme use neon` tries it in this window only |
| `o add docs "https://docs.example.com/search?q={q}"` | make a search shortcut: `o docs login` |
| `o add e "sublime text"` | give an app your own short name: `o e portfolio` |
| `o start <project>` | set up a workspace; after that, just `o <project>` |
| `o new deploy` | write your own command: `o deploy` |
| `o update auto` | keep o up to date by itself |

A plugin or theme that both have, like `clean`, is ours by that name and theirs as `omz/clean`.

Your files live in `~/.config/o`: extra shell settings in `custom/*.zsh`, themes in `themes/`, plugins in `plugins/`,
commands in `commands/`. Updates never touch them.

## Your terminal, your way

These work in the terminal you already use:

| | |
|---|---|
| `o mirror` | see yourself live, drawn in characters. `c` changes the colours, `x` the letters, `space` freezes, `s` saves it as text, `q` quits |
| `o mirror blue miss you` | draw yourself with your own words; also `green`, `pink`, `ascii`, `blocks` |
| `o look` | see every setting below, and what it is now |
| `o look colors nord` | change all the colours; `o look colors` shows the 13 built in |
| `o look colors github-light nord` | one for light mode, one for dark (checked when a window opens) |
| `o look colors ~/Downloads/mine.itermcolors` | use a colour file you downloaded |
| `o look cursor bar` | or `block`, `underline`; add `steady` to stop the blinking |
| `o look font "SF Mono" 14` | in Apple's Terminal only |
| `o look notify 30s` | a notification when a long command ends and you are in another app (zsh) |
| `o look start last` | new windows open in the folder you used last |
| ``o look hotkey ctrl+` `` | one key brings your terminal up from anywhere, and hides it again; add a name to use another app: ``o look hotkey ctrl+` safari`` |
| `o split` | two terminals in one window; needs tmux (`o install tmux`) |
| `o show photo.jpg` | draw a picture in the terminal |
| `o record`, `o replay` | keep what the screen shows, and play it back |

Add `off` to undo a setting: `o look colors off`. In zsh, o also marks where each command starts, so terminals that support
it can jump from prompt to prompt. See-through windows, blur and drawing speed belong to the terminal app itself.

On Linux the same commands use what your desktop has: `xdg-open`, `plocate`, `notify-send`, `playerctl`, `nmcli` and so on, and
say which one is missing. `o mirror`, the hotkey and the font setting are for the Mac so far, and `o show` uses `chafa`.

### Writing a theme

A theme is a `<name>.zsh-theme` file that sets `PROMPT`. You can use `$O_GIT` (branch), `$O_GIT_DIRTY` (`*`),
`$O_GIT_SYNC` (`↑1↓2`) and `$O_TOOK` (how long the last command took).
Inside `${...}` write colours as `$o_fg[red]` and `$o_bg[blue]`: `${O_GIT:+ $o_fg[red]$O_GIT}`.

## What it can and can't touch

- o runs as you. It never asks for your password. Only plugins you turn on (like `flushdns` in `mac`) and `o install` on Linux use `sudo`.
- Restart, shut down, log out, stopping processes and emptying the Trash ask first. `o trash` can be undone.
- A guess never runs anything: scripts and installers are shown in their folder, and commands need their exact name.
- macOS asks for permission the first time o controls another app. To search protected folders, give your terminal
  Full Disk Access (`o settings privacy`).
- The mirror uses the camera only while it is open. Pictures stay on this Mac, and `s` saves text, not a photo.
- Recordings hold everything the screen showed, passwords too if they were visible. Only you can read them.
- `o look hotkey` adds a small helper that starts when you log in. `o look hotkey off` removes it.
- No tracking. o only goes online when you ask: opening sites, `o update` (or `o update auto`), adding plugins,
  `o install`, `o upgrade`, `o ip public`.
- Plugins are code that runs in your terminal. Add ones you trust.

## Something wrong?

`o doctor` checks the setup. `o uninstall` removes o and cleans your shell settings.

## Develop

See [CONTRIBUTING.md](CONTRIBUTING.md). No dependencies: the Python that ships with Apple's tools (3.9+) and zsh.

MIT license. The plugins and themes in [omz/](omz/README.md) were written by the contributors of
[Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh) and others, and are included under their licenses. Not affiliated with Oh My Zsh.
