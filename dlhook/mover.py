from __future__ import annotations

import logging
import shutil
from pathlib import Path

from dlhook.config import Config, Rule

logger = logging.getLogger("dlhook")


def _find_available_name(path: Path) -> Path:
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    n = 1
    while True:
        candidate = parent / f"{stem}_{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1


def move_file(src: Path, rule: Rule, config: Config) -> Path | None:
    target_dir = src.parent / rule.target
    if config.create_targets:
        target_dir.mkdir(parents=True, exist_ok=True)

    dest = target_dir / src.name

    if dest.exists():
        if config.on_conflict == "skip":
            logger.info("跳过 %s: 目标已存在", src.name)
            return None
        elif config.on_conflict == "overwrite":
            dest.unlink()
        else:  # rename
            dest = _find_available_name(dest)

    shutil.move(str(src), str(dest))
    logger.info("已移动: %s -> %s/", src.name, rule.target)
    return dest
