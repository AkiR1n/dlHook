# dlHook

Download folder auto-organizer using Linux `inotify`. Watches a directory
(default `~/Downloads`) and moves files into category subdirectories by
extension — works regardless of which tool initiated the download.

## How it works

dlHook listens for two inotify events to catch every download tool:

| Tool | Write pattern | Event captured |
|------|--------------|----------------|
| Chrome / Chromium | `file.crdownload` → rename to `file.ext` | `IN_MOVED_TO` |
| Firefox | `file.part` → close fd | `IN_CLOSE_WRITE` |
| wget / curl / aria2 | direct `file.ext` → close fd | `IN_CLOSE_WRITE` |

A debounce timer (default 3 s) prevents partial files from being moved.
Temporary suffixes (`.part`, `.crdownload`, `.aria2`, `.tmp`, etc.) are
always ignored.

## Installation

```bash
# Dependencies
sudo pacman -S python-watchdog

# Clone and install config
git clone https://github.com/AkiR1n/dlHook.git
cd dlHook
mkdir -p ~/.config/dlhook
cp config.yaml ~/.config/dlhook/
```

Edit `~/.config/dlhook/config.yaml` to customize rules and target directories.

## Usage

```bash
# Validate config
python3 -m dlhook --test

# Preview what --scan would do
python3 -m dlhook --scan --dry-run

# Organize existing files
python3 -m dlhook --scan

# Run as daemon (watches for new downloads)
python3 -m dlhook

# Install as user service (auto-start on login)
cp dlhook.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now dlhook.service
```

## Default rules (9 categories)

| Category | Extensions |
|----------|------------|
| DiskImage | iso, img, dmg, vhd, vmdk, qcow2, bin |
| Executable | exe, msi, msix, appx, appimage, deb, rpm, pkg.tar.zst, vsix |
| Document | docx, doc, pdf, xlsx, xls, pptx, ppt, odt, ods, xmind, md, txt, csv, html, json, conf, lcf, epro, epro2 |
| Picture | jpg, jpeg, png, gif, bmp, webp, svg, tiff, ico, heic, avif |
| Archive | zip, rar, 7z, tar, gz, xz, bz2, zst, lz4, lzma, cab |
| Video | mp4, mkv, avi, mov, webm, flv, wmv, m4v |
| Audio | mp3, flac, wav, ogg, aac, opus, wma, m4a |
| Torrent | torrent |
| Script | sh, bash, fish, zsh, py, rb, pl, lua, js, ts, cmd |

Rules are evaluated in order — first match wins. Edit `config.yaml` to
reorder, add, or remove rules.

## Configuration

See the shipped `config.yaml` for all options. Key settings:

```yaml
watch:
  directory: ~/Downloads
  debounce_seconds: 3

on_conflict: rename   # rename | overwrite | skip
create_targets: true   # auto-create category subdirectories
```

## Files skipped by default

- Dotfiles (`.hidden`)
- Temporary download suffixes (`.part`, `.crdownload`, `.aria2`, `.tmp`, `.partial`, `.!ut`, `.bc!`)
- Files with no extension (`Makefile`, `README`)
- Directories
