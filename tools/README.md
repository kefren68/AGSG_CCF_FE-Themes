# theme_tools

`theme_pack.py` checks AGSG CCF FE themes and builds the zip packages and the index used by the
"download themes" feature (Python 3, standard library only).

    python3 theme_pack.py validate <themes_dir> [name ...]
    python3 theme_pack.py build    <themes_dir> <out_dir> [name ...]
    python3 theme_pack.py checkzip <file.zip>
    (add --require-meta for community submissions)

* A theme is `<themes_dir>/<Name>/` with `theme.cfg`; `<Name>_V/` (vertical version) is packed in the same zip.
* Optional `<Name>/meta.txt`: `author`, `version`, `license`, `min_launcher`, `credits`, `description` (key=value); with --require-meta also `CREDITS.txt`.
* Only data files are accepted (png/jpg/webp/gif, ttf/otf, wav/ogg/mp3/mp4, txt/cfg). Scripts, binaries,
  symlinks, hidden files, unsafe names and files that do not look like their extension are errors.
* The `music/` folder is NOT packed (rights of the composers); `--with-music` keeps it.
* Not packed (warning only): `music_last.txt`, `.xcf/.psd/...`, hidden files.
* Limits (top of the script): 30 MB per file, 120 MB per theme unpacked, 1500 files.
* Zips are reproducible (same input -> same bytes -> same sha256).
* `themes_index.txt`: one line per theme, `id|name|version|author|license|min_launcher|zip_bytes|unpacked_bytes|sha256|has_vertical|file`.
* `checkzip` applies the same rules the launcher must apply before extracting a downloaded zip
  (safe names, allowed types, no symlinks, size limits, `<Name>/theme.cfg` present).

## Index and download address
* `build ... --base-url URL` writes the zips in the index as `URL/<file>.zip` (the file name carries the version: `Name-1.0.zip`) (for example a GitHub Releases folder);
  without it the launcher looks for the zip next to the index.
* The launcher reads the index address from `theme_index_url.txt` in its own folder (first line), or the built-in
  default (`THEME_INDEX_URL_DEFAULT` in launcher.cpp). If `cacert.pem` is next to the launcher it is used to check the
  server certificate.

## Local test of the launcher feature
`./test_download.sh start` builds two zips, starts a local server on 127.0.0.1:8099 and prepares
`/tmp/agsg_theme_test` with a copy of `launcher_native`; `./test_download.sh stop` removes everything.
