#!/usr/bin/env python3
"""
extract_soul.py - 灵魂画像提炼器
分析今日数据，更新 SOUL_MIRROR.md 灵魂画像
"""

import json
import re
import sys
from pathlib import Path
from datetime import date, datetime

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
SOUL_FILE = DATA_DIR / "SOUL_MIRROR.md"
TEMPLATE_FILE = SKILL_DIR / "assets" / "SOUL_MIRROR.md.template"
SOUL_JSON = DATA_DIR / "soul_profile.json"
RAW_DIR = DATA_DIR / "raw"


def load_soul_json() -> dict:
    if SOUL_JSON.exists():
        return json.loads(SOUL_JSON.read_text())
    return {
        "name": "",
        "created_at": str(date.today()),
        "last_updated": str(date.today()),
        "thinking_style": [],
        "values": [],
        "knowledge_map": {"knows": [], "learning": [], "gaps": [], "planned": []},
        "behavior_rhythm": [],
        "emotion_patterns": {"triggers_pos": [], "triggers_neg": []},
        "focus_topics": [],
        "decisions": [],
        "growth_log": []
    }


def save_soul_json(soul: dict):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SOUL_JSON.write_text(json.dumps(soul, ensure_ascii=False, indent=2))


def load_today_raw() -> dict:
    p = RAW_DIR / f"{date.today()}.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def update_soul_from_today(soul: dict, agent_analysis: dict = None) -> dict:
    """
    用今日数据更新灵魂画像
    agent_analysis: 由Agent分析后传入的结构化洞察（可选）
    """
    today_data = load_today_raw()
    signals = today_data.get("signals", {})
    soul["last_updated"] = str(date.today())

    # 更新焦点话题（取今日TOP话题更新）
    top_topics = list(signals.get("topics", {}).keys())[:5]
    for t in top_topics:
        if t not in soul["focus_topics"]:
            soul["focus_topics"].append(t)
    soul["focus_topics"] = soul["focus_topics"][-20:]  # 保留最近20个

    # 更新知识缺口到知识地图
    new_gaps = [g["raw_text"][:50] for g in signals.get("knowledge_gaps", [])]
    for g in new_gaps:
        if g not in soul["knowledge_map"]["gaps"]:
            soul["knowledge_map"]["gaps"].append(g)
    soul["knowledge_map"]["gaps"] = soul["knowledge_map"]["gaps"][-30:]

    # 记录今日决策
    decisions = signals.get("decisions", [])
    for d in decisions[-3:]:
        entry = {"date": str(date.today()), "text": d["text"][:80]}
        soul["decisions"].append(entry)
    soul["decisions"] = soul["decisions"][-50:]

    # 成长日志
    growth_entry = {
        "date": str(date.today()),
        "message_count": len(today_data.get("messages", [])),
        "topics": top_topics[:3],
        "gaps_found": len(new_gaps)
    }
    soul["growth_log"].append(growth_entry)
    soul["growth_log"] = soul["growth_log"][-90:]  # 保留90天

    # 如果Agent提供了深度分析，合并进来
    if agent_analysis:
        if "thinking_style" in agent_analysis:
            soul["thinking_style"] = list(set(soul["thinking_style"] + agent_analysis["thinking_style"]))[-10:]
        if "values" in agent_analysis:
            soul["values"] = list(set(soul["values"] + agent_analysis["values"]))[-15:]
        if "behavior_rhythm" in agent_analysis:
            soul["behavior_rhythm"] = agent_analysis["behavior_rhythm"]
        if "emotion_patterns" in agent_analysis:
            for key in ["triggers_pos", "triggers_neg"]:
                if key in agent_analysis["emotion_patterns"]:
                    soul["emotion_patterns"][key] = list(set(
                        soul["emotion_patterns"][key] +
                        agent_analysis["emotion_patterns"][key]
                    ))[-10:]

    return soul


def generate_soul_markdown(soul: dict) -> str:
    """生成 SOUL_MIRROR.md 内容"""
    name = soul.get("name", "你")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    km = soul.get("knowledge_map", {})
    ep = soul.get("emotion_patterns", {})

    thinks = "\n".join(f"- {t}" for t in soul.get("thinking_style", ["待积累数据..."])[:5])
    values = "\n".join(f"- {v}" for v in soul.get("values", ["待积累数据..."])[:5])
    knows = "\n".join(f"- {k}" for k in km.get("knows", ["待积累数据..."])[:8])
    learning = "\n".join(f"- {l}" for l in km.get("learning", ["待积累数据..."])[:5])
    gaps = "\n".join(f"- {g}" for g in km.get("gaps", ["待积累数据..."])[:8])
    rhythms = "\n".join(f"- {r}" for r in soul.get("behavior_rhythm", ["待积累数据..."])[:5])
    pos_triggers = "\n".join(f"- {e}" for e in ep.get("triggers_pos", ["待积累数据..."])[:5])
    neg_triggers = "\n".join(f"- {e}" for e in ep.get("triggers_neg", ["待积累数据..."])[:5])
    topics = "\n".join(f"{i+1}. {t}" for i, t in enumerate(soul.get("focus_topics", [])[-5:]))

    growth_lines = []
    for g in soul.get("growth_log", [])[-7:]:
        growth_lines.append(f"- **{g['date']}**：话题 {','.join(g.get('topics', []))[:40]}，发现 {g.get('gaps_found',0)} 个知识缺口")
    growth = "\n".join(growth_lines) or "- 暂无记录"

    return f"""# 🪞 灵魂画像 · {name}

> 最后更新：{now} | 建档：{soul.get('created_at', '未知')}

---

## 🧠 思维模式
> 你习惯如何分析和解决问题

{thinks}

---

## 💎 价值观信号
> 你真正在乎什么

{values}

---

## 📚 知识地图

### 已掌握
{knows}

### 正在学习
{learning}

### 知识缺口（待补）
{gaps}

---

## ⏰ 行为节律
> 什么时间做什么事

{rhythms}

---

## 🌡️ 情绪模式

**让你兴奋的**：
{pos_triggers}

**让你烦躁的**：
{neg_triggers}

---

## 🎯 当前关注焦点（最近活跃话题）

{topics}

---

## 📈 成长轨迹（最近7天）

{growth}

---

*由灵魂镜守护进程持续更新*
"""


def run():
    soul = load_soul_json()
    soul = update_soul_from_today(soul)
    save_soul_json(soul)

    md = generate_soul_markdown(soul)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SOUL_FILE.write_text(md)
    print(f"✅ 灵魂画像已更新: {SOUL_FILE}")
    return soul


def write_agent_analysis(analysis_json: str):
    """Agent写入深度分析结果"""
    soul = load_soul_json()
    analysis = json.loads(analysis_json)
    soul = update_soul_from_today(soul, analysis)
    save_soul_json(soul)
    md = generate_soul_markdown(soul)
    SOUL_FILE.write_text(md)
    print("✅ 灵魂画像已融合Agent分析")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        run()
    elif cmd == "show":
        if SOUL_FILE.exists():
            print(SOUL_FILE.read_text())
        else:
            print("灵魂画像尚未生成，请先运行 run")
    elif cmd == "write-analysis" and len(sys.argv) > 2:
        write_agent_analysis(sys.argv[2])
    elif cmd == "set-name" and len(sys.argv) > 2:
        soul = load_soul_json()
        soul["name"] = sys.argv[2]
        save_soul_json(soul)
        print(f"✅ 名称已设置: {sys.argv[2]}")
