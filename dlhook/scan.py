from __future__ import annotations

import logging
import os
from pathlib import Path

from dlhook.config import Config
from dlhook.classifier import classify
from dlhook.mover import move_file

logger = logging.getLogger("dlhook")


def scan_directory(config: Config) -> tuple[int, int]:
    """扫描监控目录中已有文件并分类移动。返回 (已处理数, 跳过数)。"""
    watch_dir = config.watch_dir
    if not watch_dir.is_dir():
        logger.error("监控目录不存在: %s", watch_dir)
        return 0, 0

    entries = sorted(
        watch_dir.iterdir(), key=lambda e: (e.is_dir(), e.name.lower())
    )
    processed = 0
    skipped = 0

    for entry in entries:
        if entry.is_dir():
            continue

        rule = classify(entry.name, config)
        if rule is None:
            skipped += 1
            continue

        try:
            result = move_file(entry, rule, config)
            if result:
                processed += 1
            else:
                skipped += 1
        except Exception:
            logger.exception("处理文件 %s 时发生错误", entry.name)
            skipped += 1

    logger.info("扫描完成: 已处理 %d 个文件, 跳过 %d 个文件", processed, skipped)
    return processed, skipped
