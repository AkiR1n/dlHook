from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import Callable

from watchdog.events import (
    EVENT_TYPE_CLOSED,
    EVENT_TYPE_MOVED,
    FileSystemEvent,
    FileSystemEventHandler,
)
from watchdog.observers import Observer

from dlhook.config import Config
from dlhook.classifier import classify
from dlhook.mover import move_file

logger = logging.getLogger("dlhook")


class DebounceWatcher:
    def __init__(self, config: Config):
        self.config = config
        self._observer: Observer | None = None
        self._timers: dict[Path, threading.Timer] = {}
        self._lock = threading.Lock()
        self._running = False

    def start(self) -> None:
        handler = _Handler(self._on_event)
        self._observer = Observer()
        self._observer.schedule(
            handler, str(self.config.watch_dir), recursive=self.config.recursive
        )
        self._running = True
        self._observer.start()
        logger.info(
            "dlHook 已启动，监控目录: %s (递归=%s, 防抖=%ss)",
            self.config.watch_dir,
            self.config.recursive,
            self.config.debounce_seconds,
        )

    def stop(self) -> None:
        self._running = False
        # 取消所有待处理 timer
        with self._lock:
            for timer in self._timers.values():
                timer.cancel()
            self._timers.clear()
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
        logger.info("dlHook 已停止")

    def _on_event(self, event: FileSystemEvent) -> None:
        if event.event_type == EVENT_TYPE_MOVED:
            path = Path(event.dest_path)
        elif event.event_type == EVENT_TYPE_CLOSED:
            path = Path(event.src_path)
        else:
            return

        if path.is_dir():
            return

        self._schedule(path)

    def _schedule(self, path: Path) -> None:
        with self._lock:
            if path in self._timers:
                self._timers[path].cancel()
            timer = threading.Timer(
                self.config.debounce_seconds, self._fire, args=[path]
            )
            timer.daemon = True
            timer.start()
            self._timers[path] = timer

    def _fire(self, path: Path) -> None:
        with self._lock:
            self._timers.pop(path, None)

        if not path.exists():
            logger.debug("文件已消失: %s", path.name)
            return

        try:
            rule = classify(path.name, self.config)
            if rule is None:
                return
            move_file(path, rule, self.config)
        except Exception:
            logger.exception("处理文件 %s 时发生错误", path)


class _Handler(FileSystemEventHandler):
    def __init__(self, callback: Callable[[FileSystemEvent], None]):
        super().__init__()
        self._callback = callback

    def on_any_event(self, event: FileSystemEvent) -> None:
        self._callback(event)
