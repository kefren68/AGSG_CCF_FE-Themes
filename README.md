# AGSG_CCF_FE-Themes

Themes for the **AGSG CCF FE** launcher for the Atari GameStation Go.

This is an unofficial community project. It is not affiliated with, or endorsed by, Atari or My Arcade.

## Get themes

In the launcher (version 1.8 or newer):

1. Press SELECT, then open the **THEME** tab.
2. Go to the last row, **"+ Download more themes..."**, and press A.
3. Choose a theme and press A again. It is downloaded, checked and installed. It appears in the theme list right away.

You need a WiFi connection. If you replace a theme that is already installed, your own `theme.cfg` is kept next to the new one as `theme.cfg.bak_<date>`, and the launcher asks whether you want to keep a backup copy of the old theme.

## What is here

| | |
|---|---|
| `themes_index.txt` | The list the launcher reads. It is generated, do not edit it by hand. |
| Releases (tag `themes`) | The theme packages (`Name-version.zip`). |
| `themes/` | Themes proposed by contributors (pull requests). |
| `tools/theme_pack.py` | Checks a theme and builds its package and index line. |

## Licenses

**The scripts and the documentation of this repository** (`tools/`, `.github/`, README, CONTRIBUTING, MAINTAINING) are released under the [MIT License](LICENSE). The themes are not covered by it.

Every theme has its own license, written in its `meta.txt` and `CREDITS.txt`. Most of the themes published here reuse images from other themes released under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), so they are published under the same license: **share and adapt with credit, no commercial use**.

Themes never include music. Put your own music files in the theme's `music/` folder if you want them.

## Contribute a theme

Read [CONTRIBUTING.md](CONTRIBUTING.md). In short: a theme made of data files only, a `meta.txt`, a `CREDITS.txt`, a clear license, nothing you do not have the right to share.
