#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 kefren68
"""
theme_pack.py - validates AGSG CCF FE themes and builds the zip packages + index
for the "download themes" feature.

  theme_pack.py validate <themes_dir> [name ...]   check themes, print problems
  theme_pack.py build    <themes_dir> <out_dir> [name ...] [--base-url URL]
                         validate, then write <out_dir>/<id>.zip for every valid theme
                         and <out_dir>/themes_index.txt (one line per theme)
  theme_pack.py checkzip <file.zip>                re-check a built zip (same rules the launcher must apply)

With --base-url the index lists the zips as <URL>/<file>.zip (for example a GitHub Releases folder); without it
the file name only, and the launcher looks for the zip next to the index.

The theme's music/ folder is NOT packed by default (the rights belong to the composers); add --with-music to keep it.

A theme is a folder <themes_dir>/<Name>/ with theme.cfg at its root. If <Name>_V/ exists
next to it, it is the theme's vertical (portrait) version and travels in the same zip.
Optional <Name>/meta.txt (key=value lines): author, version, license, min_launcher, credits, description.
Use --require-meta for community submissions.

Only data files are allowed (images, fonts, sounds, music, text). Anything that could run
(scripts, binaries, shared libraries, or a file that only pretends to be an image) is an error.
Python 3 standard library only.
"""
import hashlib, os, re, stat, sys, zipfile

# ---- limits (tune here) ----------------------------------------------------
MAX_FILE_BYTES   = 30 * 1024 * 1024     # one file
MAX_TOTAL_BYTES  = 120 * 1024 * 1024    # whole theme, unpacked (Name + Name_V)
MAX_FILES        = 1500
MAX_PATH_LEN     = 120
MAX_NAME_LEN     = 40
EXCLUDE_MUSIC    = True     # the music/ folder is not packed (rights of the composers); --with-music keeps it
MAX_META_VALUE   = 120

DATA_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.ttf', '.otf',
            '.wav', '.ogg', '.mp3', '.mp4', '.txt', '.cfg'}
# Not packed (editing leftovers / launcher runtime state): reported as a warning, never an error
SKIP_NAMES = {'music_last.txt', 'thumbs.db', '.ds_store', 'desktop.ini'}
SKIP_EXT   = {'.xcf', '.psd', '.kra', '.ai', '.bak', '.orig', '.tmp', '.old', '.blend'}
# Never allowed
EXEC_EXT   = {'.sh', '.so', '.exe', '.dll', '.py', '.bin', '.elf', '.out', '.bat', '.cmd', '.js',
              '.pl', '.rb', '.a', '.o', '.lua', '.php', '.jar', '.apk', '.desktop', '.service'}

NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9 _.\-]*$')
META_KEYS = ('author', 'version', 'license', 'min_launcher', 'credits', 'description')


def magic_ok(path, ext):
    """Cheap content check: the file must look like what its extension says."""
    try:
        with open(path, 'rb') as f:
            h = f.read(16)
    except OSError:
        return False, 'unreadable'
    if h[:4] == b'\x7fELF' or h[:2] == b'#!' or h[:2] == b'MZ':
        return False, 'executable content'
    if ext in ('.png', '.jpg', '.jpeg', '.gif', '.webp'):   # the launcher loads images by content, so any image format is fine under any image extension
        return (h[:8] == b'\x89PNG\r\n\x1a\n' or h[:3] == b'\xff\xd8\xff' or h[:4] == b'GIF8'
                or (h[:4] == b'RIFF' and h[8:12] == b'WEBP')), 'not an image'
    if ext == '.wav':  return h[:4] == b'RIFF' and h[8:12] == b'WAVE', 'not a WAV'
    if ext == '.ogg':  return h[:4] == b'OggS', 'not an OGG'
    if ext == '.mp3':  return h[:3] == b'ID3' or (h[0:1] == b'\xff' and (h[1] & 0xe0) == 0xe0), 'not an MP3'
    if ext == '.mp4':  return h[4:8] == b'ftyp', 'not an MP4'
    if ext == '.ttf':  return h[:4] in (b'\x00\x01\x00\x00', b'true'), 'not a TTF'
    if ext == '.otf':  return h[:4] == b'OTTO', 'not an OTF'
    if ext in ('.txt', '.cfg'):
        try:
            with open(path, 'rb') as f:
                data = f.read(2 * 1024 * 1024 + 1)
            if len(data) > 2 * 1024 * 1024: return False, 'text file larger than 2 MB'
            if b'\x00' in data: return False, 'binary data in a text file'
            data.decode('utf-8')
        except UnicodeDecodeError:
            return False, 'text file is not UTF-8'
        return True, ''
    return False, 'unknown type'


def safe_rel(rel):
    """Relative path (with '/') that is safe to extract."""
    if not rel or rel.startswith('/') or '\\' in rel or rel.endswith('/'): return False
    parts = rel.split('/')
    for p in parts:
        if p in ('', '.', '..') or p.startswith('.'): return False
        if any(ord(c) < 32 or ord(c) == 127 for c in p): return False
    return len(rel) <= MAX_PATH_LEN


def scan_folder(root, prefix, exclude_music=None):
    """Returns (files, errors, warnings). files = [(zip_name, abs_path, size)]"""
    files, errs, warns, music_skipped = [], [], [], []
    if exclude_music is None: exclude_music = EXCLUDE_MUSIC
    for dp, dns, fns in os.walk(root, followlinks=False):
        dns.sort(); fns.sort()
        for d in list(dns):
            ap = os.path.join(dp, d)
            if os.path.islink(ap):
                errs.append('%s: symbolic link to a folder' % os.path.relpath(ap, root)); dns.remove(d)
            elif d.startswith('.'):
                warns.append('%s/: hidden folder skipped' % os.path.relpath(ap, root)); dns.remove(d)
        for fn in fns:
            ap = os.path.join(dp, fn)
            rel = os.path.relpath(ap, root).replace(os.sep, '/')
            low = fn.lower(); ext = os.path.splitext(low)[1]
            st = os.lstat(ap)
            if exclude_music and rel.split('/')[0].lower() == 'music':
                music_skipped.append(rel); continue
            if stat.S_ISLNK(st.st_mode):
                errs.append('%s: symbolic link' % rel); continue
            if not stat.S_ISREG(st.st_mode):
                errs.append('%s: not a regular file' % rel); continue
            if low in SKIP_NAMES or ext in SKIP_EXT or fn.startswith('.'):
                warns.append('%s: not packed (leftover/state file)' % rel); continue
            if ext in EXEC_EXT:
                errs.append('%s: executable/script type not allowed' % rel); continue
            if ext not in DATA_EXT:
                errs.append('%s: file type "%s" not allowed' % (rel, ext or '(none)')); continue
            if not safe_rel(rel):
                errs.append('%s: unsafe or too long path/name' % rel); continue
            if st.st_size > MAX_FILE_BYTES:
                errs.append('%s: %.1f MB is over the %d MB per-file limit' % (rel, st.st_size / 1048576, MAX_FILE_BYTES >> 20)); continue
            ok, why = magic_ok(ap, ext)
            if not ok:
                errs.append('%s: %s' % (rel, why)); continue
            files.append((prefix + '/' + rel, ap, st.st_size))
    if music_skipped:
        warns.append('music/: %d file(s), %.1f MB not packed (music is not distributed)' % (len(music_skipped), sum(os.path.getsize(os.path.join(root, m)) for m in music_skipped if os.path.isfile(os.path.join(root, m))) / 1048576))
    return files, errs, warns


def read_meta(path):
    meta, errs = {}, []
    if not os.path.isfile(path): return None, errs
    with open(path, encoding='utf-8') as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith('#'): continue
            if '=' not in line: errs.append('meta.txt line %d: expected key=value' % n); continue
            k, v = line.split('=', 1); k = k.strip().lower(); v = v.strip()
            if k not in META_KEYS: errs.append('meta.txt: unknown key "%s"' % k); continue
            if len(v) > MAX_META_VALUE or '|' in v: errs.append('meta.txt: bad value for "%s" (too long or contains |)' % k); continue
            meta[k] = v
    return meta, errs


def version_ok(v): return bool(re.match(r'^\d+(\.\d+){0,2}$', v or ''))


def check_theme(themes_dir, name, require_meta=False):
    """Returns dict(name, files, unpacked, meta, has_v, errors, warnings)"""
    r = dict(name=name, files=[], dirs=[], unpacked=0, meta={}, has_v=False, errors=[], warnings=[])
    root = os.path.join(themes_dir, name)
    if not NAME_RE.match(name) or len(name) > MAX_NAME_LEN or name.lower().endswith('_v'):
        r['errors'].append('bad theme name (letters, digits, space, _ . - ; max %d chars; may not end with _V)' % MAX_NAME_LEN)
        return r
    if os.path.islink(root): r['errors'].append('theme folder is a symbolic link'); return r
    if not os.path.isfile(os.path.join(root, 'theme.cfg')): r['errors'].append('theme.cfg missing at the theme root')
    files, errs, warns = scan_folder(root, name)
    r['errors'] += errs; r['warnings'] += warns
    if EXCLUDE_MUSIC and os.path.isdir(os.path.join(root, 'music')) and not os.path.islink(os.path.join(root, 'music')):
        r['dirs'].append(name + '/music/')       # an empty music/ folder travels with the theme (the launcher keeps the user's music in it)
    vroot = os.path.join(themes_dir, name + '_V')
    if os.path.isdir(vroot):
        if os.path.islink(vroot): r['errors'].append('%s_V is a symbolic link' % name)
        else:
            r['has_v'] = True
            f2, e2, w2 = scan_folder(vroot, name + '_V')
            files += f2; r['errors'] += e2; r['warnings'] += w2
            if EXCLUDE_MUSIC and os.path.isdir(os.path.join(vroot, 'music')) and not os.path.islink(os.path.join(vroot, 'music')):
                r['dirs'].append(name + '_V/music/')
    r['files'] = files
    r['unpacked'] = sum(s for _, _, s in files)
    if len(files) > MAX_FILES: r['errors'].append('%d files is over the %d files limit' % (len(files), MAX_FILES))
    if r['unpacked'] > MAX_TOTAL_BYTES:
        r['errors'].append('%.1f MB unpacked is over the %d MB limit' % (r['unpacked'] / 1048576, MAX_TOTAL_BYTES >> 20))
    meta, merrs = read_meta(os.path.join(root, 'meta.txt'))
    r['errors'] += merrs
    if meta is None:
        (r['errors'] if require_meta else r['warnings']).append('meta.txt missing (author, version, license, min_launcher, credits)')
        meta = {}
    else:
        for k in ('author', 'version', 'license', 'credits'):
            if k not in meta: (r['errors'] if require_meta else r['warnings']).append('meta.txt: "%s" missing' % k)
        if 'version' in meta and not version_ok(meta['version']): r['errors'].append('meta.txt: version must look like 1.0 or 1.2.3')
        if 'min_launcher' in meta and not version_ok(meta['min_launcher']): r['errors'].append('meta.txt: min_launcher must look like 1.7 or 1.7.2')
    if require_meta and not os.path.isfile(os.path.join(root, 'CREDITS.txt')):
        r['errors'].append('CREDITS.txt missing (who made what, license text/link, changes made)')
    r['meta'] = meta
    return r


def theme_id(name): return re.sub(r'[^A-Za-z0-9._-]+', '_', name)


def build_zip(res, out_dir):
    zid = theme_id(res['name'])
    ver = re.sub(r'[^0-9.]', '', res['meta'].get('version', ''))
    path = os.path.join(out_dir, zid + ('-' + ver if ver else '') + '.zip')   # the version is in the file name: a new version is a new address
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dname in sorted(res.get('dirs', [])):          # empty folders (music/), stored as directory entries
            zi = zipfile.ZipInfo(dname, date_time=(2020, 1, 1, 0, 0, 0))
            zi.external_attr = ((0o755 & 0xFFFF) << 16) | 0x10
            z.writestr(zi, b'')
        for zname, ap, _ in sorted(res['files']):          # sorted + fixed date = same input gives the same zip
            zi = zipfile.ZipInfo(zname, date_time=(2020, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = (0o644 & 0xFFFF) << 16
            with open(ap, 'rb') as f: z.writestr(zi, f.read(), compresslevel=9)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return path, os.path.getsize(path), h.hexdigest()


def check_zip(path):
    """Same checks the launcher must apply before it extracts anything."""
    errs = []
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        return ['not a valid zip']
    infos = z.infolist()
    if len(infos) > MAX_FILES: errs.append('too many entries')
    tops, total = set(), 0
    for i in infos:
        n = i.filename
        if n.endswith('/'): continue
        if not safe_rel(n): errs.append('unsafe name: %r' % n); continue
        ext = os.path.splitext(n.lower())[1]
        if ext not in DATA_EXT: errs.append('type not allowed: %s' % n)
        if i.file_size > MAX_FILE_BYTES: errs.append('too large: %s' % n)
        if (i.external_attr >> 16) & 0o170000 == 0o120000: errs.append('symlink entry: %s' % n)
        total += i.file_size; tops.add(n.split('/')[0])
    if total > MAX_TOTAL_BYTES: errs.append('unpacked size over the limit')
    if not tops: errs.append('empty zip')
    for t in tops:
        if t.endswith('_V'): continue   # the vertical version only holds the files that differ from the base theme
        if not any(i.filename == t + '/theme.cfg' for i in infos): errs.append('%s/theme.cfg missing' % t)
    return errs


def list_themes(themes_dir, wanted):
    names = [d for d in sorted(os.listdir(themes_dir)) if os.path.isdir(os.path.join(themes_dir, d))]
    names = [d for d in names if not d.lower().endswith('_v')]      # *_V travels with its base theme
    if wanted:
        miss = [w for w in wanted if w not in names]
        if miss: sys.exit('theme not found: ' + ', '.join(miss))
        names = [n for n in names if n in wanted]
    return names


def main(argv):
    base_url = ''
    for i, a in enumerate(argv):
        if a == '--base-url' and i + 1 < len(argv): base_url = argv[i + 1].rstrip('/')
    args = [a for i, a in enumerate(argv) if not a.startswith('--') and not (i > 0 and argv[i - 1] == '--base-url')]
    require_meta = '--require-meta' in argv
    global EXCLUDE_MUSIC
    if '--with-music' in argv: EXCLUDE_MUSIC = False
    if len(args) < 2: sys.exit(__doc__)
    cmd = args[0]
    if cmd == 'checkzip':
        errs = check_zip(args[1])
        for e in errs: print('  ERROR', e)
        print('OK' if not errs else 'FAILED'); return 1 if errs else 0
    if cmd not in ('validate', 'build'): sys.exit(__doc__)
    themes_dir = args[1]
    out_dir = None
    rest = args[2:]
    if cmd == 'build':
        if not rest: sys.exit(__doc__)
        out_dir, rest = rest[0], rest[1:]
        os.makedirs(out_dir, exist_ok=True)
    bad, lines = 0, []
    for name in list_themes(themes_dir, rest):
        res = check_theme(themes_dir, name, require_meta)
        tag = 'FAIL' if res['errors'] else 'ok  '
        print('[%s] %-24s %4d files  %7.1f MB%s' % (tag, name, len(res['files']), res['unpacked'] / 1048576, '  (+_V)' if res['has_v'] else ''))
        for e in res['errors']: print('        ERROR  ' + e)
        for w in res['warnings']: print('        warn   ' + w)
        if res['errors']: bad += 1; continue
        if cmd == 'build':
            path, size, sha = build_zip(res, out_dir)
            zerr = check_zip(path)
            if zerr:
                bad += 1; print('        ERROR  built zip failed its own check: ' + '; '.join(zerr)); os.remove(path); continue
            m = res['meta']
            lines.append('|'.join([theme_id(name), name, m.get('version', ''), m.get('author', ''), m.get('license', ''),
                                   m.get('min_launcher', ''), str(size), str(res['unpacked']), sha,
                                   '1' if res['has_v'] else '0', (base_url + '/' if base_url else '') + os.path.basename(path)]))
            print('        -> %s  %.1f MB, sha256 %s' % (os.path.basename(path), size / 1048576, sha[:16]))
    if cmd == 'build':
        # An index that is already in out_dir is updated, not replaced: the themes built now replace their own line (same id),
        # the other lines stay. To drop a theme from the index, delete its line by hand.
        idx_path = os.path.join(out_dir, 'themes_index.txt')
        merged = {}
        if os.path.isfile(idx_path):
            with open(idx_path, encoding='utf-8') as f:
                for l in f.read().splitlines():
                    if l.strip() and not l.startswith('#'): merged[l.split('|')[0]] = l
        for l in lines: merged[l.split('|')[0]] = l
        with open(idx_path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('# id|name|version|author|license|min_launcher|zip_bytes|unpacked_bytes|sha256|has_vertical|file\n')
            f.write('\n'.join(merged[k] for k in sorted(merged, key=str.lower)) + ('\n' if merged else ''))
        print('index: %d theme(s) built now, %d in the index, %d with problems' % (len(lines), len(merged), bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
