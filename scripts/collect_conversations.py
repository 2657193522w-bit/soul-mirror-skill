#!/usr/bin/env python3
"""
collect_conversations.py - 对话采集器
通过 OpenClaw 飞书API采集今日对话，提取关键信号写入原始数据
每小时由守护进程调用，静默运行不推送消息
"""

import json
import os
import sys
import subprocess
from pathlib import Path
from datetime import datetime, date

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
RAW_DIR = DATA_DIR / "raw"

sys.path.insert(0, str(Path(__file__).parent))
from config_manager import load_config, get


def ensure_dirs():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "daily_reports").mkdir(parents=True, exist_ok=True)


def get_today_raw_path() -> Path:
    return RAW_DIR / f"{date.today()}.json"


def load_today_raw() -> dict:
    p = get_today_raw_path()
    if p.exists():
        return json.loads(p.read_text())
    return {
        "date": str(date.today()),
        "collected_at": [],
        "messages": [],
        "signals": {
            "questions": [],       # 你问的问题
            "topics": {},          # 话题频率
            "emotions": [],        # 情绪信号
            "decisions": [],       # 决策记录
            "actions": [],         # 行动记录
            "knowledge_gaps": []   # 知识缺口
        }
    }


def save_today_raw(data: dict):
    get_today_raw_path().write_text(
        json.dumps(data, ensure_ascii=False, indent=2)
    )


def extract_signals(messages: list) -> dict:
    """从消息列表中提取关键信号"""
    signals = {
        "questions": [],
        "topics": {},
        "emotions": [],
        "decisions": [],
        "actions": [],
        "knowledge_gaps": []
    }

    # 问题检测关键词
    question_keywords = ["怎么", "如何", "什么是", "为什么", "不懂", "不知道",
                        "怎样", "能否", "可以吗", "是什么", "有没有", "帮我"]
    # 情绪关键词
    emotion_pos = ["太棒了", "厉害", "有意思", "喜欢", "兴奋", "好的", "不错", "牛"]
    emotion_neg = ["烦", "麻烦", "不对", "错了", "问题", "失败", "没用", "差"]
    # 决策关键词
    decision_keywords = ["决定", "选择", "打算", "计划", "要做", "方案", "确定"]
    # 行动关键词
    action_keywords = ["完成", "做了", "已经", "搞定", "实现", "部署", "发布", "写了"]

    for msg in messages:
        content = msg.get("content", "")
        sender_type = msg.get("sender_type", "user")

        # 只分析用户发的消息（不分析AI回复）
        if sender_type != "user":
            continue

        # 检测问题/知识缺口
        for kw in question_keywords:
            if kw in content:
                signals["questions"].append({
                    "text": content[:100],
                    "keyword": kw,
                    "time": msg.get("time", "")
                })
                signals["knowledge_gaps"].append({
                    "raw_text": content[:100],
                    "keyword": kw,
                    "priority_score": 0
                })
                break

        # 提取话题（简单词频）
        words = content.replace("，", " ").replace("。", " ").replace("？", " ").split()
        for word in words:
            if len(word) >= 2:
                signals["topics"][word] = signals["topics"].get(word, 0) + 1

        # 检测情绪
        for kw in emotion_pos:
            if kw in content:
                signals["emotions"].append({"type": "positive", "keyword": kw, "text": content[:50]})
        for kw in emotion_neg:
            if kw in content:
                signals["emotions"].append({"type": "negative", "keyword": kw, "text": content[:50]})

        # 检测决策
        for kw in decision_keywords:
            if kw in content:
                signals["decisions"].append({"text": content[:100], "keyword": kw})

        # 检测行动
        for kw in action_keywords:
            if kw in content:
                signals["actions"].append({"text": content[:100], "keyword": kw})

    # 话题排序，只保留TOP20
    signals["topics"] = dict(
        sorted(signals["topics"].items(), key=lambda x: x[1], reverse=True)[:20]
    )

    return signals


def merge_signals(existing: dict, new_signals: dict) -> dict:
    """合并新旧信号"""
    result = existing.copy()

    result["questions"].extend(new_signals["questions"])
    result["knowledge_gaps"].extend(new_signals["knowledge_gaps"])
    result["emotions"].extend(new_signals["emotions"])
    result["decisions"].extend(new_signals["decisions"])
    result["actions"].extend(new_signals["actions"])

    # 话题频率合并
    for topic, count in new_signals["topics"].items():
        result["topics"][topic] = result["topics"].get(topic, 0) + count
    result["topics"] = dict(
        sorted(result["topics"].items(), key=lambda x: x[1], reverse=True)[:30]
    )

    # 去重questions（基于text）
    seen = set()
    deduped = []
    for q in result["questions"]:
        key = q["text"][:50]
        if key not in seen:
            seen.add(key)
            deduped.append(q)
    result["questions"] = deduped[-50:]  # 最多保留50条

    return result


def run_collection():
    """主采集流程，由cron调用"""
    ensure_dirs()
    config = load_config()

    if not config.get("modules", {}).get("conversation_collector", {}).get("enabled", True):
        print("conversation_collector 已关闭，跳过")
        return

    now = datetime.now().strftime("%H:%M")
    print(f"[{datetime.now()}] 开始采集对话...")

    # 读取今日已有数据
    today_data = load_today_raw()
    today_data["collected_at"].append(now)

    # 调用 OpenClaw 工具采集飞书消息（通过子进程调用agent）
    # 实际运行时由SKILL.md中的Agent调用 feishu_im_user_search_messages
    # 这里写入占位，实际信号由Agent写入
    collect_marker = {
        "collected_at": now,
        "status": "pending_agent_collection",
        "note": "由灵魂镜Agent采集后写入"
    }
    today_data.setdefault("collection_log", []).append(collect_marker)

    save_today_raw(today_data)
    print(f"[{datetime.now()}] 采集完成，数据写入 {get_today_raw_path()}")


def write_messages(messages: list):
    """由Agent调用，写入采集到的消息并提取信号"""
    ensure_dirs()
    today_data = load_today_raw()

    # 去重（基于message_id）
    existing_ids = {m.get("id") for m in today_data.get("messages", [])}
    new_msgs = [m for m in messages if m.get("id") not in existing_ids]

    today_data["messages"].extend(new_msgs)

    # 提取信号
    new_signals = extract_signals(new_msgs)
    today_data["signals"] = merge_signals(today_data["signals"], new_signals)
    today_data["last_updated"] = datetime.now().isoformat()

    save_today_raw(today_data)
    print(f"✅ 写入 {len(new_msgs)} 条新消息，信号已更新")
    return today_data["signals"]


def get_today_summary() -> dict:
    """获取今日数据摘要"""
    ensure_dirs()
    today_data = load_today_raw()
    signals = today_data.get("signals", {})
    return {
        "date": today_data["date"],
        "message_count": len(today_data.get("messages", [])),
        "question_count": len(signals.get("questions", [])),
        "gap_count": len(signals.get("knowledge_gaps", [])),
        "top_topics": list(signals.get("topics", {}).keys())[:5],
        "emotion_summary": {
            "positive": sum(1 for e in signals.get("emotions", []) if e["type"] == "positive"),
            "negative": sum(1 for e in signals.get("emotions", []) if e["type"] == "negative")
        },
        "decisions": signals.get("decisions", [])[-5:],
        "actions": signals.get("actions", [])[-5:]
    }


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "collect"
    if cmd == "collect":
        run_collection()
    elif cmd == "summary":
        s = get_today_summary()
        print(json.dumps(s, ensure_ascii=False, indent=2))
    elif cmd == "write" and len(sys.argv) > 2:
        msgs = json.loads(sys.argv[2])
        write_messages(msgs)
