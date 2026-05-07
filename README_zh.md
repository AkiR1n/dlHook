# dlHook

基于 Linux `inotify` 的下载文件夹自动整理工具。监控指定目录（默认 `~/Downloads`），根据文件后缀自动移动到对应分类子目录 — 不依赖任何特定下载工具。

## 原理

dlHook 同时监听两种 inotify 事件来覆盖所有下载工具：

| 工具 | 写入模式 | 捕获事件 |
|------|----------|----------|
| Chrome / Chromium | `file.crdownload` → 重命名为 `file.ext` | `IN_MOVED_TO` |
| Firefox | `file.part` → 关闭文件描述符 | `IN_CLOSE_WRITE` |
| wget / curl / aria2 | 直接写 `file.ext` → 关闭 | `IN_CLOSE_WRITE` |

防抖机制（默认 3 秒）避免文件还在写入时被移动。临时后缀（`.part`、`.crdownload`、`.aria2`、`.tmp` 等）始终忽略。

## 安装

```bash
# 安装依赖
sudo pacman -S python-watchdog

# 克隆并安装配置
git clone https://github.com/AkiR1n/dlHook.git
cd dlHook
mkdir -p ~/.config/dlhook
cp config.yaml ~/.config/dlhook/
```

编辑 `~/.config/dlhook/config.yaml` 自定义规则。

## 使用

```bash
# 验证配置
python3 -m dlhook --test

# 预览扫描效果
python3 -m dlhook --scan --dry-run

# 整理已有文件
python3 -m dlhook --scan

# 启动守护进程（监控新下载）
python3 -m dlhook

# 安装为用户服务（开机自启）
cp dlhook.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now dlhook.service
```

## 默认规则（9 个分类）

| 分类 | 后缀 |
|------|------|
| DiskImage | iso, img, dmg, vhd, vmdk, qcow2, bin |
| Executable | exe, msi, msix, appx, appimage, deb, rpm, pkg.tar.zst, vsix |
| Document | docx, doc, pdf, xlsx, xls, pptx, ppt, odt, ods, xmind, md, txt, csv, html, json, conf, lcf, epro, epro2 |
| Picture | jpg, jpeg, png, gif, bmp, webp, svg, tiff, ico, heic, avif |
| Archive | zip, rar, 7z, tar, gz, xz, bz2, zst, lz4, lzma, cab |
| Video | mp4, mkv, avi, mov, webm, flv, wmv, m4v |
| Audio | mp3, flac, wav, ogg, aac, opus, wma, m4a |
| Torrent | torrent |
| Script | sh, bash, fish, zsh, py, rb, pl, lua, js, ts, cmd |

规则按顺序匹配，首次命中即停止。编辑 `config.yaml` 可增删改排序。

## 配置

完整选项见项目自带的 `config.yaml`。关键设置：

```yaml
watch:
  directory: ~/Downloads
  debounce_seconds: 3

on_conflict: rename   # rename（加 _1,_2）| overwrite（覆盖）| skip（跳过）
create_targets: true   # 自动创建分类子目录
```

## 默认跳过

- 隐藏文件（`.` 开头）
- 临时下载后缀（`.part`、`.crdownload`、`.aria2`、`.tmp`、`.partial`、`.!ut`、`.bc!`）
- 无后缀文件（如 `Makefile`、`README`）
- 目录
