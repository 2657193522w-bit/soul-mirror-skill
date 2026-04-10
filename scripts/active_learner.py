#!/usr/bin/env python3
"""
active_learner.py - 主动学习引擎
针对TOP知识缺口主动搜索学习，生成摘要
实际搜索由Agent通过web_search工具完成，本脚本管理学习任务队列
"""

import json
import sys
from pathlib import Path
from datetime import date, datetime

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
LEARNING_FILE = DATA_DIR / "learning_results.json"

sys.path.insert(0, str(Path(__file__).parent))
from config_manager import get
from find_gaps import get_top_gaps, mark_learned


def load_results() -> list:
    if LEARNING_FILE.exists():
        return json.loads(LEARNING_FILE.read_text())
    return []


def save_results(results: list):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LEARNING_FILE.write_text(json.dumps(results, ensure_ascii=False, indent=2))


def get_learning_queue() -> list:
    """获取今日待学习任务"""
    limit = get("modules.active_learner.daily_topics_limit") or 3
    return get_top_gaps(limit)


def write_learning_result(gap_id: str, topic: str, summary: str,
                          key_points: list, links: list, level: str = ""):
    """由Agent调用，写入学习结果"""
    results = load_results()

    result = {
        "id": f"learn_{date.today()}_{len(results)}",
        "gap_id": gap_id,
        "topic": topic,
        "date": str(date.today()),
        "summary": summary,
        "key_points": key_points,
        "links": links,
        "entry_level": level,  # 从什么水平入手
        "created_at": datetime.now().isoformat()
    }

    results.insert(0, result)
    save_results(results[:200])  # 保留最近200条

    # 标记gap为已学习
    mark_learned(gap_id, summary[:100])

    print(f"✅ 学习结果已写入: {topic}")
    return result


def get_today_results() -> list:
    """获取今日学习成果"""
    results = load_results()
    today = str(date.today())
    return [r for r in results if r.get("date") == today]


def format_for_report(results: list) -> str:
    """格式化学习结果用于日报"""
    if not results:
        return "今日暂无主动学习成果"

    lines = []
    for r in results:
        lines.append(f"### 📖 {r['topic']}")
        lines.append(f"**核心是**：{r['summary']}")
        if r.get("entry_level"):
            lines.append(f"**入门建议**：{r['entry_level']}")
        if r.get("key_points"):
            lines.append("**你需要知道**：")
            for kp in r["key_points"][:3]:
                lines.append(f"  - {kp}")
        if r.get("links"):
            lines.append("**参考资料**：")
            for link in r["links"][:2]:
                lines.append(f"  - {link}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "queue"
    if cmd == "queue":
        tasks = get_learning_queue()
        print(json.dumps(tasks, ensure_ascii=False, indent=2))
    elif cmd == "today":
        results = get_today_results()
        print(format_for_report(results))
    elif cmd == "write":
        # write gap_id topic summary
        if len(sys.argv) >= 4:
            write_learning_result(sys.argv[2], sys.argv[3], sys.argv[4],
                                  json.loads(sys.argv[5]) if len(sys.argv) > 5 else [],
                                  json.loads(sys.argv[6]) if len(sys.argv) > 6 else [])
