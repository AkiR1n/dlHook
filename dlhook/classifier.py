from __future__ import annotations

from pathlib import Path

from dlhook.config import Config, Rule


def classify(filename: str, config: Config) -> Rule | None:
    # dotfile 检查
    if config.ignore_dotfiles and filename.startswith("."):
        return None

    suffix = Path(filename).suffix.lower()  # 含点，如 ".part"
    if suffix in config.ignore_suffixes:
        return None

    ext = suffix.lstrip(".")
    if not ext:
        return None

    for rule in config.rules:
        if ext in rule.extensions:
            return rule

    return None
