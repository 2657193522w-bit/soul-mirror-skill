#!/usr/bin/env python3
"""
daemon_setup.py - 守护进程安装/卸载
安装/移除 cron 定时任务，管理灵魂镜后台运行
"""

import sys
import os
import subprocess
from pathlib import Path
from datetime import datetime

SKILL_DIR = Path(__file__).parent.parent
CRON_TAG = "# soul-mirror-daemon"


def get_agent_name() -> str:
    """从环境变量或配置获取agent名称"""
    return os.environ.get("OPENCLAW_AGENT", "brainstorm_expert")


def build_cron_jobs(schedule: dict, agent: str) -> list:
    """构建cron条目列表"""
    jobs = []

    # 每小时采集
    collect = schedule.get("collect", "0 * * * *")
    jobs.append(
        f'{collect} openclaw agent {agent} run "灵魂镜：执行每小时对话采集，静默采集飞书今日消息写入原始数据" {CRON_TAG}'
    )

    # 每天分析（22:00）
    analyze = schedule.get("analyze", "0 22 * * *")
    jobs.append(
        f'{analyze} openclaw agent {agent} run "灵魂镜：执行每日分析流程，分析今日数据提取知识缺口更新灵魂画像" {CRON_TAG}'
    )

    # 每天主动学习（22:30）
    learn = schedule.get("learn", "30 22 * * *")
    jobs.append(
        f'{learn} openclaw agent {agent} run "灵魂镜：执行主动学习流程，针对今日TOP3知识缺口主动搜索学习整理摘要" {CRON_TAG}'
    )

    # 每天日报推送（23:00）
    report = schedule.get("report", "0 23 * * *")
    jobs.append(
        f'{report} openclaw agent {agent} run "灵魂镜：生成并推送今日日报到飞书" {CRON_TAG}'
    )

    # 每周反思（周日20:00）
    reflect = schedule.get("reflect", "0 20 * * 0")
    jobs.append(
        f'{reflect} openclaw agent {agent} run "灵魂镜：执行周度深度反思，生成周报推送飞书" {CRON_TAG}'
    )

    return jobs


def get_current_crontab() -> str:
    try:
        result = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
        return result.stdout if result.returncode == 0 else ""
    except Exception:
        return ""


def install_daemon(schedule: dict = None):
    """安装守护进程cron任务"""
    if schedule is None:
        schedule = {
            "collect": "0 * * * *",
            "analyze": "0 22 * * *",
            "learn": "30 22 * * *",
            "report": "0 23 * * *",
            "reflect": "0 20 * * 0"
        }

    agent = get_agent_name()
    new_jobs = build_cron_jobs(schedule, agent)

    # 先移除旧的soul-mirror任务
    current = get_current_crontab()
    lines = [l for l in current.splitlines() if CRON_TAG not in l]

    # 加入新任务
    lines.append(f"\n# ===== 灵魂镜守护进程 (soul-mirror) =====")
    lines.extend(new_jobs)
    lines.append(f"# 安装时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    new_crontab = "\n".join(lines) + "\n"

    # 写入crontab
    proc = subprocess.run(
        ["crontab", "-"],
        input=new_crontab,
        text=True,
        capture_output=True
    )

    if proc.returncode == 0:
        print("✅ 灵魂镜守护进程已启动！")
        print(f"\n已安装 {len(new_jobs)} 个定时任务：")
        for j in new_jobs:
            print(f"  {j[:80]}")
        print("\n分身将主动工作，无需你触发任何操作 🧠")
    else:
        print(f"❌ 安装失败: {proc.stderr}")
        print("请手动将以下内容添加到 crontab -e：")
        for j in new_jobs:
            print(f"  {j}")


def uninstall_daemon():
    """移除守护进程cron任务"""
    current = get_current_crontab()
    lines = [l for l in current.splitlines() if CRON_TAG not in l
             and "灵魂镜守护进程" not in l and "soul-mirror" not in l]
    # 清理空行
    while lines and not lines[-1].strip():
        lines.pop()
    new_crontab = "\n".join(lines) + "\n"

    proc = subprocess.run(["crontab", "-"], input=new_crontab, text=True, capture_output=True)
    if proc.returncode == 0:
        print("✅ 灵魂镜守护进程已停止，已切换为手动触发模式")
    else:
        print(f"❌ 卸载失败: {proc.stderr}")


def show_status():
    current = get_current_crontab()
    soul_jobs = [l for l in current.splitlines() if CRON_TAG in l]
    if soul_jobs:
        print(f"🟢 守护进程运行中，共 {len(soul_jobs)} 个定时任务：")
        for j in soul_jobs:
            print(f"  {j[:80]}")
    else:
        print("🔴 守护进程未安装（手动触发模式）")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "install":
        install_daemon()
    elif cmd == "uninstall":
        uninstall_daemon()
    elif cmd == "status":
        show_status()
    else:
        print("用法: daemon_setup.py [install|uninstall|status]")
