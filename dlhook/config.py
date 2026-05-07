from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Rule:
    name: str
    extensions: list[str]  # 小写，不含点
    target: str

    @classmethod
    def from_dict(cls, d: dict) -> Rule:
        exts = d.get("extensions", [])
        if not isinstance(exts, list) or len(exts) == 0:
            raise ValueError(f"规则 '{d.get('name', '?')}' 的 extensions 不能为空")
        return cls(
            name=d.get("name", d["target"]),
            extensions=[e.lower().lstrip(".") for e in exts],
            target=d["target"],
        )


@dataclass(frozen=True)
class Config:
    watch_dir: Path
    recursive: bool
    debounce_seconds: float
    ignore_suffixes: set[str]
    ignore_dotfiles: bool
    ignore_patterns: list[str]
    rules: list[Rule]
    on_conflict: str
    create_targets: bool
    log_file: Path
    log_level: str
    log_max_size_mb: int
    log_backup_count: int


def _expand_path(path: str) -> Path:
    return Path(os.path.expandvars(path.replace("~", str(Path.home())))).expanduser()


def _find_config_path(cli_path: str | None) -> Path:
    if cli_path:
        return Path(cli_path)
    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        p = Path(xdg) / "dlhook" / "config.yaml"
        if p.exists():
            return p
    p = Path.home() / ".config" / "dlhook" / "config.yaml"
    if p.exists():
        return p
    # 回退到项目自带配置
    project_cfg = Path(__file__).parent.parent / "config.yaml"
    if project_cfg.exists():
        return project_cfg
    raise FileNotFoundError("找不到配置文件，请将 config.yaml 放入 ~/.config/dlhook/")


def load_config(cli_path: str | None = None) -> Config:
    path = _find_config_path(cli_path)
    with open(path) as f:
        raw = yaml.safe_load(f)

    watch = raw.get("watch", {})
    ignore = raw.get("ignore", {})
    log = raw.get("log", {})

    rules = [Rule.from_dict(r) for r in raw.get("rules", [])]
    if not rules:
        raise ValueError("rules 列表不能为空")

    return Config(
        watch_dir=_expand_path(watch.get("directory", "~/Downloads")),
        recursive=watch.get("recursive", False),
        debounce_seconds=float(watch.get("debounce_seconds", 3)),
        ignore_suffixes={
            s if s.startswith(".") else f".{s}"
            for s in ignore.get("suffixes", [])
        },
        ignore_dotfiles=ignore.get("dotfiles", True),
        ignore_patterns=ignore.get("patterns", []),
        rules=rules,
        on_conflict=raw.get("on_conflict", "rename"),
        create_targets=raw.get("create_targets", True),
        log_file=_expand_path(log.get("file", "~/.local/share/dlhook/dlhook.log")),
        log_level=log.get("level", "info"),
        log_max_size_mb=int(log.get("max_size_mb", 10)),
        log_backup_count=int(log.get("backup_count", 3)),
    )
