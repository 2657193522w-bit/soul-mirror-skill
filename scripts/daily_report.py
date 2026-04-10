#!/usr/bin/env python3
"""
daily_report.py - 每日汇报生成器
整合今日所有数据，生成日报，推送到飞书
"""

import json
import sys
from pathlib import Path
from datetime import date, datetime

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
REPORTS_DIR = DATA_DIR / "daily_reports"
TEMPLATE_FILE = SKILL_DIR / "assets" / "daily_report.template.md"

sys.path.insert(0, str(Path(__file__).parent))
from config_manager import load_config
from collect_conversations import get_today_summary
from find_gaps import get_top_gaps
from active_learner import get_today_results, format_for_report


def load_today_raw() -> dict:
    p = DATA_DIR / "raw" / f"{date.today()}.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def generate_report() -> str:
    """生成今日日报 Markdown"""
    today = str(date.today())
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 汇总数据
    summary = get_today_summary()
    today_data = load_today_raw()
    signals = today_data.get("signals", {})

    # 今日的你
    top_topics = summary.get("top_topics", [])
    topics_str = "、".join(top_topics) if top_topics else "暂无明显焦点"

    actions = signals.get("actions", [])
    actions_str = "\n".join(f"  - {a['text'][:60]}" for a in actions[:3]) or "  - 暂无记录"

    decisions = signals.get("decisions", [])
    decisions_str = "\n".join(f"  - {d['text'][:60]}" for d in decisions[:3]) or "  - 暂无记录"

    emotions = signals.get("emotions", [])
    pos_count = sum(1 for e in emotions if e["type"] == "positive")
    neg_count = sum(1 for e in emotions if e["type"] == "negative")
    if pos_count > neg_count * 2:
        mood = "😊 积极/专注"
    elif neg_count > pos_count * 2:
        mood = "😤 有些烦躁/遇到阻力"
    else:
        mood = "😐 平稳"

    # 知识缺口表格
    top_gaps = get_top_gaps(5)
    if top_gaps:
        gap_rows = []
        for g in top_gaps:
            prio = g["priority_score"]
            if prio >= 4:
                prio_icon = "🔴 高"
            elif prio >= 2:
                prio_icon = "🟡 中"
            else:
                prio_icon = "🟢 低"
            gap_rows.append(f"| {g['raw_text'][:30]}... | 来自提问 | {prio_icon} |")
        gaps_table = "\n".join(gap_rows)
    else:
        gaps_table = "| 今日暂无新缺口 | — | — |"

    # 学习成果
    today_results = get_today_results()
    learning_content = format_for_report(today_results)

    # 明日预测（基于当前知识缺口和行动）
    prediction = "继续深入当前焦点话题"
    if top_gaps:
        prediction = f"可能会继续探索「{top_gaps[0]['raw_text'][:20]}」相关内容"

    preparation = "已为你预备相关学习资料，见上方学习成果"
    suggestions_list = top_topics[:2] + ([top_gaps[0]["raw_text"][:20]] if top_gaps else [])
    suggestions = "、".join(suggestions_list[:3]) if suggestions_list else "持续关注当前方向"

    # 分身洞察
    msg_count = summary.get("message_count", 0)
    q_count = summary.get("question_count", 0)
    gap_count = summary.get("gap_count", 0)

    if q_count > 5:
        insight = f"今天你提了 {q_count} 个问题，探索欲很强。这是成长最快的状态，保持这种好奇心。"
    elif len(top_topics) >= 3:
        insight = f"今天你同时关注了多个领域（{topics_str}），注意保持专注深度，不要只是广度扫描。"
    elif actions:
        insight = f"今天你做了不少事，执行力不错。记得定期回顾，沉淀经验。"
    else:
        insight = f"今天对话较少，没关系。明天继续，分身一直在观察和准备。"

    report = f"""# 🪞 灵魂镜日报 · {today}

---

## 🧠 今日的你

- **主要关注**：{topics_str}
- **做了什么**：
{actions_str}
- **决策了什么**：
{decisions_str}
- **情绪基调**：{mood}
- **对话总量**：{msg_count} 条 | 提问 {q_count} 次

---

## 🕳️ 今日知识缺口

| 缺口主题 | 发现来源 | 优先级 |
|---------|---------|--------|
{gaps_table}

---

## 📚 分身学习成果

{learning_content}

---

## 🔮 明日预测

- **大概率会遇到**：{prediction}
- **提前准备**：{preparation}
- **建议关注**：{suggestions}

---

## 💡 分身对你说

> {insight}

---

*由灵魂镜守护进程自动生成 · {now}*
"""

    return report


def save_report(report: str) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    p = REPORTS_DIR / f"{date.today()}.md"
    p.write_text(report)
    print(f"✅ 日报已保存: {p}")
    return p


def get_feishu_push_content(report: str) -> str:
    """生成推送到飞书的简化版本（避免太长）"""
    lines = report.split("\n")
    # 取前60行推送
    short = "\n".join(lines[:60])
    if len(lines) > 60:
        short += f"\n\n...（完整日报已存档，回复「看日报」查看全文）"
    return short


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "generate"
    if cmd == "generate":
        report = generate_report()
        save_report(report)
        print("\n--- 日报预览（前30行）---")
        print("\n".join(report.split("\n")[:30]))
    elif cmd == "show":
        p = REPORTS_DIR / f"{date.today()}.md"
        if p.exists():
            print(p.read_text())
        else:
            print("今日日报尚未生成")
    elif cmd == "push-content":
        report = generate_report()
        save_report(report)
        print(get_feishu_push_content(report))
