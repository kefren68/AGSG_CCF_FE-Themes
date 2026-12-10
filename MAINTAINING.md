# Maintaining the list

How a theme is published. The launcher reads `themes_index.txt` from this repository (`main` branch) and downloads each package from the release with the tag **`themes`**.

## Publish or update themes

1. Put the finished theme folders (with `meta.txt` and `CREDITS.txt`) in a folder, for example your launcher `themes/` folder or a pulled pull request in `themes/`.
2. Copy the current index into the output folder, so that it is updated and not replaced:

   ```
   mkdir -p release && cp themes_index.txt release/
   ```
3. Build (check + zip + index line) only the themes that changed:

   ```
   python3 tools/theme_pack.py build <folder with the themes> release --require-meta \
     --base-url https://github.com/kefren68/AGSG_CCF_FE-Themes/releases/download/themes  NameOfTheme [OtherTheme ...]
   ```

   The zip is called `Name-<version>.zip`: a new version is a new address, so the old package keeps working until the index is updated. Raise `version` in `meta.txt` when you change a theme.
4. On GitHub open **Releases → themes → Edit** and add the new `.zip` files from `release/` (the release is created the first time with the tag `themes`; do not mark it as a pre-release). Wait until the upload finishes.
5. Copy `release/themes_index.txt` to the root of the repository, commit and push. The launcher sees the change on its next download.
6. Remove from the release the old packages that nobody needs any more.

## Take a theme out

Delete its line from `themes_index.txt`, commit and push, and remove its package from the release.

## Test the launcher against a local copy

`gsgccffe_test/theme_tools/test_download.sh start` (in the launcher project) starts a local server with a test index; see `tools/README.md`.

## Rules for a pull request

- The check "Validate themes" must be green.
- Read `CREDITS.txt` and `meta.txt`: the license must be stated, the sources must be named, and nothing may be used without the right to share it.
- Never accept music, and never accept anything that is not a data file.
