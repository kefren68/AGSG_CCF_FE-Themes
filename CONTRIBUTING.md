# Contributing a theme

Thank you for sharing a theme. Every theme that enters the list is installed on other people's devices, so a few rules apply. A maintainer reviews each pull request.

## 1. What you may submit

- A theme that is **your own work**, or that reuses material whose license allows redistribution. Say where everything comes from.
- **No music.** Do not add a `music/` folder: music is never distributed through this list, and the check rejects it.
- No logos, photos, fonts or images that you do not have the right to share. Brands and logos belong to their owners; if you reuse them, say so in `CREDITS.txt`.
- Nothing offensive, and nothing that is not suitable for a general audience.

## 2. How a theme is organized

```
themes/
  MyTheme/              <- the theme (name: letters, digits, space, _ . -  ; up to 40 characters)
    theme.cfg           <- required
    meta.txt            <- required
    CREDITS.txt         <- required
    bg/ images/ logos/ controllers/ systems/ fonts/ sounds/ ...
  MyTheme_V/            <- optional: the vertical (portrait) version. Only the files that differ from the main theme.
```

Look at an installed theme of the launcher for the exact folders and file names.

### meta.txt

```
author=Your name or nickname
version=1.0
license=CC BY-NC-SA 4.0
min_launcher=1.8
credits=what you reused, from whom (short)
```

`version` and `min_launcher` are numbers like `1.0` or `1.2.3`. Do not use the `|` character.

### CREDITS.txt

Plain text: who made what, links to the original works, the license (name and link) and what you changed. If you reuse material under a "share alike" license such as CC BY-SA or CC BY-NC-SA, your theme must be published under the same license.

## 3. What is accepted inside a theme

- Images: png, jpg, webp, gif. Fonts: ttf, otf. Sounds: wav, ogg, mp3. Video: mp4. Text: txt, cfg.
- At most 30 MB per file, 120 MB per theme, 1500 files. Please keep your theme as small as you can.
- No scripts, programs, libraries, links (symbolic links), hidden files or odd file names. Every file must really be what its extension says.

## 4. Check it before you send it

```
python3 tools/theme_pack.py validate themes --require-meta MyTheme
```

It must say `ok` for your theme. The same check runs automatically on every pull request.

## 5. Send it

Fork this repository, add your theme folder under `themes/`, and open a pull request. A maintainer will review it, build the package and publish it. If something needs to change you will be told in the pull request.

## Removing a theme

If you made a theme and want it removed, or you own material in a theme and do not want it distributed, open an issue. It will be taken out of the list.
