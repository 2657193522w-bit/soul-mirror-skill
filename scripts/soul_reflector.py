#!/usr/bin/env python3
"""
soul_reflector.py - 周度/深度反思引擎
每周深度分析灵魂变化，生成反思报告
"""

import json
import sys
from pathlib import Path
from datetime import date, datetime, timedelta

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
REPORTS_DIR = DATA_DIR / "daily_reports"
REFLECT_DIR = DATA_DIR / "reflections"


def load_week_raw() -> list:
    """加载最近7天的原始数据"""
    results = []
    for i in range(7):
        d = date.today() - timedelta(days=i)
        p = RAW_DIR / f"{d}.json"
        if p.exists():
            results.append(json.loads(p.read_text()))
    return results


def load_soul_json() -> dict:
    p = DATA_DIR / "soul_profile.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def load_gaps() -> list:
    p = DATA_DIR / "knowledge_gaps.json"
    if p.exists():
        return json.loads(p.read_text())
    return []


def load_learning_results() -> list:
    p = DATA_DIR / "learning_results.json"
    if p.exists():
        return json.loads(p.read_text())
    return []


def analyze_week() -> dict:
    """分析本周数据"""
    week_data = load_week_raw()
    soul = load_soul_json()
    gaps = load_gaps()
    learns = load_learning_results()

    # 统计
    total_messages = sum(len(d.get("messages", [])) for d in week_data)
    total_questions = sum(len(d.get("signals", {}).get("questions", [])) for d in week_data)
    total_gaps = sum(len(d.get("signals", {}).get("knowledge_gaps", [])) for d in week_data)

    # 合并话题频率
    all_topics: dict = {}
    for d in week_data:
        for topic, count in d.get("signals", {}).get("topics", {}).items():
            all_topics[topic] = all_topics.get(topic, 0) + count
    top_topics = sorted(all_topics.items(), key=lambda x: x[1], reverse=True)[:10]

    # 情绪趋势
    pos_total = 0
    neg_total = 0
    for d in week_data:
        for e in d.get("signals", {}).get("emotions", []):
            if e["type"] == "positive":
                pos_total += 1
            else:
                neg_total += 1

    # 本周学到了什么
    week_ago = str(date.today() - timedelta(days=7))
    week_learns = [l for l in learns if l.get("date", "") >= week_ago]

    # 本周新增缺口 vs 已学
    pending = sum(1 for g in gaps if g["status"] == "pending")
    learned_this_week = sum(1 for g in gaps if g["status"] == "learned" and
                           g.get("learned_at", "") >= week_ago)

    return {
        "period": f"{date.today() - timedelta(days=6)} ~ {date.today()}",
        "stats": {
            "total_messages": total_messages,
            "total_questions": total_questions,
            "total_gaps_found": total_gaps,
            "gaps_learned": learned_this_week,
            "gaps_pending": pending,
            "learning_sessions": len(week_learns)
        },
        "top_topics": [{"topic": t, "count": c} for t, c in top_topics[:5]],
        "mood_trend": {
            "positive": pos_total,
            "negative": neg_total,
            "ratio": round(pos_total / (pos_total + neg_total + 0.01), 2)
        },
        "week_learned": week_learns,
        "soul_snapshot": {
            "focus_topics": soul.get("focus_topics", [])[-5:],
            "thinking_style": soul.get("thinking_style", [])[:3],
            "values": soul.get("values", [])[:3]
        }
    }


def generate_weekly_report(analysis: dict) -> str:
    """生成周报 Markdown"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    stats = analysis["stats"]
    topics = analysis["top_topics"]
    mood = analysis["mood_trend"]
    soul = analysis["soul_snapshot"]
    learns = analysis["week_learned"]

    topics_str = "\n".join(f"  {i+1}. **{t['topic']}**（{t['count']}次）"
                           for i, t in enumerate(topics[:5]))

    if mood["ratio"] >= 0.7:
        mood_desc = "😊 整体积极，状态不错"
    elif mood["ratio"] >= 0.4:
        mood_desc = "😐 有起伏，但总体平稳"
    else:
        mood_desc = "😤 这周有些阻力，注意调节"

    learns_str = ""
    for l in learns[:3]:
        learns_str += f"\n### 📖 {l['topic']}\n{l['summary']}\n"
    if not learns_str:
        learns_str = "本周主动学习记录待积累"

    gaps_insight = f"""本周发现 **{stats['total_gaps_found']}** 个知识缺口，
已学习 **{stats['gaps_learned']}** 个，
还剩 **{stats['gaps_pending']}** 个待学习"""

    # 三个建议
    suggestions = []
    if stats["gaps_pending"] > 10:
        suggestions.append(f"知识缺口积压较多（{stats['gaps_pending']}个），下周集中消化TOP3")
    if stats["total_questions"] > 20:
        suggestions.append(f"提问频繁（{stats['total_questions']}次），说明你在快速探索，保持！")
    if topics:
        suggestions.append(f"「{topics[0]['topic']}」是本周最高频话题，值得深入系统学习")
    if not suggestions:
        suggestions.append("持续保持当前节奏，分身会继续陪伴")

    sugg_str = "\n".join(f"{i+1}. {s}" for i, s in enumerate(suggestions))

    return f"""# 🪞 灵魂镜周报 · {analysis['period']}

---

## 📊 本周数据

| 指标 | 数值 |
|------|------|
| 对话总量 | {stats['total_messages']} 条 |
| 提问次数 | {stats['total_questions']} 次 |
| 新增知识缺口 | {stats['total_gaps_found']} 个 |
| 已学习缺口 | {stats['gaps_learned']} 个 |
| 主动学习次数 | {stats['learning_sessions']} 次 |

---

## 🎯 本周最关注的事

{topics_str or "  暂无数据"}

---

## 🌡️ 情绪趋势

{mood_desc}
正向信号 {mood['positive']} 次 / 负向信号 {mood['negative']} 次

---

## 📚 本周学习成果

{learns_str}

---

## 🕳️ 知识缺口进展

{gaps_insight}

---

## 🪞 你这周的灵魂快照

- **当前专注**：{', '.join(soul['focus_topics']) or '待积累'}
- **思维特征**：{', '.join(soul['thinking_style']) or '待积累'}
- **核心价值**：{', '.join(soul['values']) or '待积累'}

---

## 💡 分身给你的3个建议

{sugg_str}

---

*由灵魂镜守护进程每周自动生成 · {now}*
"""


def run():
    REFLECT_DIR.mkdir(parents=True, exist_ok=True)
    analysis = analyze_week()
    report = generate_weekly_report(analysis)
    p = REFLECT_DIR / f"{date.today()}_weekly.md"
    p.write_text(report)
    print(f"✅ 周报已生成: {p}")
    return report


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        report = run()
        print("\n--- 周报预览 ---")
        print("\n".join(report.split("\n")[:40]))
    elif cmd == "show":
        p = REFLECT_DIR / f"{date.today()}_weekly.md"
        if p.exists():
            print(p.read_text())
        else:
            print("周报尚未生成，运行 run 生成")
