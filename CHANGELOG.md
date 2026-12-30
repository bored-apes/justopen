# Changelog

## 1.3.0

- New: **everything from Oh My Zsh is here.** All of its plugins, themes, shortcuts, keys and settings now work in justopen,
  with nothing to download. Four plugins with a stricter license are fetched when you turn them on
- New: `o switch` lets justopen run a shell that was set up for Oh My Zsh. It changes one line: your `plugins=(...)`,
  `ZSH_THEME`, custom folder and aliases keep working, and so does the `omz` command. `o switch back` undoes it
- New: works on **Linux** as well as on the Mac
- New plugins: tips (tells you the shorter way), notes, todo, backup, images, video, tunnel, zones, sizes, tidy, pr, autols,
  modern and goodpaste
- New themes: rail, dusk, mint, ember, ocean, paper, mono, logbook, tree, badge, sides and teach
- New: `o plugin find`, `o plugin info`, `o plugin load` and `o theme use` to search, read about and try things in one window
- Changed: the git, docker, brew, history, python and node plugins now have every Oh My Zsh shortcut. Where a name meant
  something else here, it changed: `gst` is `git status` (was stash: `gsta`), `gcm` switches to the main branch (was commit:
  `gcmsg`), `gca` is `git commit -a` (was amend: `gc!`), `glog` shows the whole history
- Fixed: your own prompt, shortcuts and vi keys in `.zshrc` were overridden. Run `o setup` once to move the justopen lines up
- Fixed: tools and plugins you added later never got their Tab completion
- Fixed: the prompt waited for git in big projects. Now it appears at once and the branch follows
- Fixed: a failed automatic update was tried again in every new window. Now once a day
- Fixed: the docker plugin took over `d`, which lists your recent folders. The short name for docker is now `dk`
- Fixed: plain `o` crashed when the computer's language setting was not installed
- The first `o mirror` now says that getting ready can take a minute

## 1.2.0

- New: `o mirror` shows you live from your camera, drawn in characters, in six colour styles or with your own words
- New: `o look` changes the terminal itself: 13 colour schemes (or a colour file you downloaded), cursor, font,
  notifications when a long command ends, opening where you left off, and one key that brings your terminal up from anywhere
- New: `o split`, `o show <picture>`, `o record` and `o replay`
- Fixed: with Homebrew, `o update` could miss a version released in the last day
- Fixed: `o atlas vsc` now finds a folder anywhere on the Mac, like `o vsc atlas` does
- Fixed: both also work when Desktop, Documents and Downloads have no folders in them

## 1.1.1

- Fixed: `1` to `9` went to the wrong folder once you had visited more than two

## 1.1.0

- One name everywhere: just-o is now **justopen** on GitHub, Homebrew, npm and the website. The command is still `o`
- Open about 100 websites by name or short name, and search most of them: `o youtube`, `o youtube lofi beats`
- Open a project, file or page with an app, in either order: `o vsc shop`, `o shop in vsc`, `o safari gmail`
- Short names for well-known apps, and an install hint when an app is missing
- Open several things at once: `o gmail, teams, vsc`
- Small typos are corrected, and picks from the list are remembered
- `o apps` and `o sites` list every name; `o add e "sublime text"` makes your own
- Short names open the installed app when there is one: `o claude` and `o maps` now open the apps, not the websites
- zsh: `take`, `d`, `1` to `9`, and more keys and aliases people know from Oh My Zsh
- bash: Up and Down search history for what you typed, and Tab ignores upper and lower case

## 1.0.0

- Open apps, files, folders, websites and searches by typing `o` and a few letters
- Live picker, with search across the whole Mac
- Workspaces: editor, dev server and browser tabs from one word
- Commands for files, processes, network, sound, display, settings and power
- zsh framework: plugins, themes, completion, history, updates
- Works on top of Oh My Zsh, and can load its plugins and themes
- bash support for the `o` command, folder jumping and completion
- Install with Homebrew, npm or one curl command
