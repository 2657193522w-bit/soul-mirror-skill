#!/usr/bin/env python3
"""
config_manager.py - 灵魂镜配置管理器
读写 soul_mirror_config.json，支持路径扩展和嵌套key操作
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime

SKILL_DIR = Path(__file__).parent.parent
CONFIG_PATH = SKILL_DIR / "data" / "soul_mirror_config.json"
TEMPLATE_CONFIG = SKILL_DIR / "assets" / "soul_mirror_config.json"


def load_config() -> dict:
    """加载配置，不存在则从模板初始化"""
    if not CONFIG_PATH.exists():
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        if TEMPLATE_CONFIG.exists():
            config = json.loads(TEMPLATE_CONFIG.read_text())
        else:
            config = {}
        save_config(config)
        return config
    return json.loads(CONFIG_PATH.read_text())


def save_config(config: dict):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2))


def get(key_path: str, default=None):
    """获取嵌套key，用.分隔，如 modules.active_learner.enabled"""
    config = load_config()
    keys = key_path.split(".")
    val = config
    for k in keys:
        if isinstance(val, dict) and k in val:
            val = val[k]
        else:
            return default
    return val


def set_value(key_path: str, value):
    """设置嵌套key"""
    config = load_config()
    keys = key_path.split(".")
    obj = config
    for k in keys[:-1]:
        obj = obj.setdefault(k, {})
    obj[keys[-1]] = value
    save_config(config)
    print(f"✅ 已设置 {key_path} = {value}")


def show_status():
    """显示所有模块运行状态"""
    config = load_config()
    daemon = config.get("daemon_mode", False)
    print(f"\n🪞 灵魂镜状态 · {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*40}")
    print(f"守护模式：{'🟢 开启' if daemon else '🔴 关闭（手动触发）'}")
    if config.get("active_hours", {}).get("enabled"):
        ah = config["active_hours"]
        print(f"活跃时段：{ah['start']} - {ah['end']}")
    print(f"\n模块状态：")
    for name, cfg in config.get("modules", {}).items():
        status = "🟢 开启" if cfg.get("enabled") else "🔴 关闭"
        print(f"  {name:<30} {status}")
    print(f"\nCron计划：")
    for name, expr in config.get("schedule", {}).items():
        print(f"  {name:<12} {expr}")
    print()


def enable_daemon():
    set_value("daemon_mode", True)
    print("🟢 守护模式已开启，分身将主动持续工作")


def disable_daemon():
    set_value("daemon_mode", False)
    print("🔴 守护模式已关闭，切换为手动触发模式")


def set_user(open_id: str, name: str = ""):
    config = load_config()
    config.setdefault("user", {})["open_id"] = open_id
    if name:
        config["user"]["name"] = name
    save_config(config)
    print(f"✅ 用户已设置: {name or open_id}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        show_status()
    elif cmd == "enable-daemon":
        enable_daemon()
    elif cmd == "disable-daemon":
        disable_daemon()
    elif cmd == "set" and len(sys.argv) >= 4:
        set_value(sys.argv[2], sys.argv[3])
    elif cmd == "get" and len(sys.argv) >= 3:
        print(get(sys.argv[2]))
    elif cmd == "set-user" and len(sys.argv) >= 3:
        set_user(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    else:
        print("用法: config_manager.py [status|enable-daemon|disable-daemon|set <key> <val>|get <key>|set-user <open_id> [name]]")
