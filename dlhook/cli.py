from __future__ import annotations

import argparse
import logging
import logging.handlers
import sys

from dlhook.config import load_config
from dlhook.classifier import classify


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="dlhook", description="dlHook -- 下载文件夹自动整理工具"
    )
    parser.add_argument("--config", help="配置文件路径")
    parser.add_argument("--test", action="store_true", help="验证配置并退出")
    parser.add_argument("--list-rules", action="store_true", help="打印规则列表并退出")
    parser.add_argument(
        "--dry-run", action="store_true", help="试运行模式，只记日志不移动文件"
    )
    parser.add_argument(
        "--scan", action="store_true", help="扫描并整理目录中已有文件"
    )
    args = parser.parse_args()

    config = load_config(args.config)

    if args.test:
        print("配置有效。")
        print(f"监控目录: {config.watch_dir}")
        print(f"递归监控: {config.recursive}")
        print(f"防抖时间: {config.debounce_seconds}s")
        print(f"规则数量: {len(config.rules)}")
        print(f"冲突策略: {config.on_conflict}")
        return

    if args.list_rules:
        for i, rule in enumerate(config.rules, 1):
            print(f"{i}. {rule.name}: {', '.join(rule.extensions)} -> {rule.target}/")
        return

    # 设置日志
    from dlhook.mover import logger as m_logger

    config.log_file.parent.mkdir(parents=True, exist_ok=True)
    handler = logging.handlers.RotatingFileHandler(
        str(config.log_file),
        maxBytes=config.log_max_size_mb * 1024 * 1024,
        backupCount=config.log_backup_count,
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s",
                          datefmt="%Y-%m-%d %H:%M:%S")
    )
    root_logger = logging.getLogger("dlhook")
    root_logger.setLevel(getattr(logging, config.log_level.upper(), logging.INFO))
    root_logger.addHandler(handler)
    # 同时输出到 stderr
    if sys.stderr.isatty():
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        root_logger.addHandler(console)

    if args.dry_run:
        import dlhook.mover as mover

        def dry_move(src, rule, cfg):
            dest_dir = src.parent / rule.target
            dest = dest_dir / src.name
            root_logger.info("DRY-RUN 将移动: %s -> %s/", src.name, rule.target)
            return dest
        mover.move_file = dry_move

    # 扫描模式
    if args.scan:
        console = logging.StreamHandler(sys.stderr)
        console.setFormatter(logging.Formatter("[%(levelname)s] %(message)s"))
        root_logger.addHandler(console)
        from dlhook.scan import scan_directory
        processed, skipped = scan_directory(config)
        if not processed and not skipped:
            print(f"目录 {config.watch_dir} 中没有可处理的文件")
        else:
            print(f"扫描完成: 已处理 {processed} 个, 跳过 {skipped} 个")
        return

    # 启动 watcher
    from dlhook.watcher import DebounceWatcher
    import signal

    watcher = DebounceWatcher(config)
    watcher.start()

    def shutdown(signum, frame):
        root_logger.info("收到信号 %s，正在退出...", signum)
        watcher.stop()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    # 保持主线程存活
    try:
        signal.pause()
    except AttributeError:
        # Windows 不支持 signal.pause
        import time
        while watcher._running:
            time.sleep(1)
