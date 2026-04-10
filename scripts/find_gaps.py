#!/usr/bin/env python3
"""
find_gaps.py - 知识缺口识别器
分析今日采集数据，识别知识缺口并按优先级排序
"""

import json
import sys
from pathlib import Path
from datetime import date, datetime

SKILL_DIR = Path(__file__).parent.parent
DATA_DIR = SKILL_DIR / "data"
GAPS_FILE = DATA_DIR / "knowledge_gaps.json"
RAW_DIR = DATA_DIR / "raw"


def load_gaps() -> list:
    if GAPS_FILE.exists():
        return json.loads(GAPS_FILE.read_text())
    return []


def save_gaps(gaps: list):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    GAPS_FILE.write_text(json.dumps(gaps, ensure_ascii=False, indent=2))


def load_today_raw() -> dict:
    p = RAW_DIR / f"{date.today()}.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def score_gap(gap: dict, existing_gaps: list) -> float:
    """
    知识缺口优先级评分
    = 紧迫度 × 频率 × 兴趣度
    """
    text = gap.get("raw_text", "")
    keyword = gap.get("keyword", "")

    # 紧迫度：包含「现在」「今天」「马上」「急」
    urgency_words = ["现在", "今天", "马上", "急", "立刻", "尽快", "赶紧"]
    urgency = 2.0 if any(w in text for w in urgency_words) else 1.0

    # 频率：在历史gaps中出现几次
    frequency = sum(1 for g in existing_gaps if gap.get("raw_text", "")[:20] in g.get("raw_text", ""))
    frequency = min(frequency + 1, 5)  # 1-5分

    # 兴趣度：包含感叹词、积极词
    interest_words = ["好想", "很想", "一直想", "一直不懂", "想学", "想了解", "有意思", "感兴趣"]
    interest = 2.0 if any(w in text for w in interest_words) else 1.0

    return urgency * frequency * interest


def analyze_gaps() -> list:
    """分析今日数据，返回优先级排序的知识缺口列表"""
    today_data = load_today_raw()
    existing_gaps = load_gaps()

    raw_gaps = today_data.get("signals", {}).get("knowledge_gaps", [])
    if not raw_gaps:
        print("今日暂无新知识缺口")
        return []

    # 评分
    new_gaps = []
    today_str = str(date.today())
    for g in raw_gaps:
        score = score_gap(g, existing_gaps)
        new_gaps.append({
            "id": f"gap_{today_str}_{len(new_gaps)}",
            "date": today_str,
            "raw_text": g.get("raw_text", "")[:100],
            "keyword": g.get("keyword", ""),
            "priority_score": round(score, 2),
            "status": "pending",   # pending / learning / learned
            "learned_summary": ""
        })

    # 合并到历史gaps（去重）
    existing_texts = {g["raw_text"][:30] for g in existing_gaps}
    truly_new = [g for g in new_gaps if g["raw_text"][:30] not in existing_texts]

    all_gaps = truly_new + existing_gaps

    # 按分数排序
    all_gaps.sort(key=lambda x: x["priority_score"], reverse=True)

    # 最多保留100条未学习的
    pending = [g for g in all_gaps if g["status"] == "pending"][:100]
    learned = [g for g in all_gaps if g["status"] == "learned"][-50:]
    final = pending + learned

    save_gaps(final)
    print(f"✅ 发现 {len(truly_new)} 个新知识缺口，共 {len(pending)} 个待学习")
    return final


def get_top_gaps(n: int = 3) -> list:
    """获取TOP N待学习缺口"""
    gaps = load_gaps()
    return [g for g in gaps if g["status"] == "pending"][:n]


def mark_learned(gap_id: str, summary: str):
    """标记缺口已学习"""
    gaps = load_gaps()
    for g in gaps:
        if g["id"] == gap_id:
            g["status"] = "learned"
            g["learned_summary"] = summary
            g["learned_at"] = datetime.now().isoformat()
            break
    save_gaps(gaps)
    print(f"✅ 已标记 {gap_id} 为已学习")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "analyze"
    if cmd == "analyze":
        gaps = analyze_gaps()
        print(f"\n📋 TOP 3 待学习缺口：")
        for g in gaps[:3]:
            print(f"  [{g['priority_score']}] {g['raw_text'][:60]}")
    elif cmd == "top":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 3
        gaps = get_top_gaps(n)
        print(json.dumps(gaps, ensure_ascii=False, indent=2))
    elif cmd == "mark-learned":
        mark_learned(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
