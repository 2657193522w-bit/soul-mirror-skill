---
name: soul-mirror
description: 灵魂镜 - 数字分身系统。持续观察用户与AI的对话，提炼性格/习惯/价值观，识别知识缺口，主动学习搜集资料，每日汇报给用户。默认守护模式：全自动后台运行，无需触发，像潜意识一样一直工作。

当以下情况时使用此 Skill：
(1) 用户说「初始化灵魂镜」「启动分身」「开始追踪」
(2) 用户说「分析今天的对话」「更新灵魂画像」「我的知识缺口」
(3) 用户说「开启/关闭守护模式」「查看灵魂镜状态」
(4) 用户说「看日报」「看周报」「今天学了什么」
(5) 守护进程自动触发（每小时采集、每日分析学习推送、每周反思）
(6) 用户说「我最近关注什么」「我的灵魂画像」「分身汇报」
---

# 🪞 灵魂镜 (Soul Mirror)

数字分身系统。默认守护模式，主动持续工作，无需触发。

## 数据目录

```
~/.openclaw/skills/soul-mirror/data/
├── raw/YYYY-MM-DD.json       # 每日原始采集数据
├── SOUL_MIRROR.md            # 灵魂画像（持续更新）
├── soul_profile.json         # 结构化灵魂档案
├── knowledge_gaps.json       # 知识缺口清单
├── learning_results.json     # 学习成果档案
├── daily_reports/            # 每日汇报存档
└── reflections/              # 周度反思存档
```

## 初始化（首次使用）

```
用户说「初始化灵魂镜」时：
1. 读取 assets/soul_mirror_config.json 模板
2. 复制到 data/soul_mirror_config.json
3. 获取用户 open_id：调用 feishu_get_user
4. 写入 config：python3 scripts/config_manager.py set-user <open_id> <name>
5. 安装守护进程：python3 scripts/daemon_setup.py install
6. 扫描近3天历史消息，建立初始灵魂档案（见「采集流程」）
7. 推送确认消息：「🪞 灵魂镜已上线，分身开始工作了」
```

## 守护进程任务（自动触发）

### 每小时采集（cron: `0 * * * *`）
```
1. 调用 feishu_im_user_search_messages，获取最近1小时消息
   参数：relative_time="last_1_hours", sender_type="all"
2. 处理消息格式：
   msgs = [{"id": m.message_id, "content": m.content, "time": m.create_time,
            "sender_type": "user"/"bot"} for m in messages]
3. 写入采集数据：python3 scripts/collect_conversations.py write '<msgs_json>'
4. 静默完成，不发任何消息
```

### 每日分析（cron: `0 22 * * *`）
```
1. 分析知识缺口：python3 scripts/find_gaps.py analyze
2. 更新灵魂画像（基础更新）：python3 scripts/extract_soul.py run
3. 深度分析（Agent分析今日对话，提炼思维/情绪/决策模式）：
   - 读取 data/raw/<today>.json 中的 messages 字段
   - 用以下prompt分析：
     「分析这些对话，提炼：
       thinking_style（思维模式特征，数组），
       values（价值观信号，数组），
       behavior_rhythm（行为节律，数组），
       emotion_patterns.triggers_pos（积极触发，数组），
       emotion_patterns.triggers_neg（消极触发，数组）
       返回JSON」
   - 写入：python3 scripts/extract_soul.py write-analysis '<json>'
```

### 每日主动学习（cron: `30 22 * * *`）
```
1. 获取学习队列：python3 scripts/active_learner.py queue
2. 对每个缺口（TOP3）：
   a. 提炼搜索关键词（从 raw_text 中提取核心词）
   b. web_search 搜索2次（「{keyword} 入门」和「{keyword} 实践」）
   c. 整合搜索结果，按 references/learning-workflow.md 格式提炼摘要
   d. 写入结果：python3 scripts/active_learner.py write \
        '<gap_id>' '<topic>' '<summary>' '<key_points_json>' '<links_json>'
3. 输出今日学习成果供日报使用
```

### 每日日报推送（cron: `0 23 * * *`）
```
1. 生成日报内容：python3 scripts/daily_report.py push-content
2. 读取用户open_id：python3 scripts/config_manager.py get user.open_id
3. 推送飞书消息（使用 message 工具）：
   channel: feishu
   to: user:<open_id>
   message: <日报内容>
```

### 每周反思（cron: `0 20 * * 0`）
```
1. 生成周报：python3 scripts/soul_reflector.py run
2. 读取周报内容：python3 scripts/soul_reflector.py show
3. 推送飞书消息
```

## 手动触发命令

| 用户说 | 执行 |
|-------|------|
| 「分析今天」 | 执行每日分析流程 |
| 「看日报」 | python3 scripts/daily_report.py show，回复内容 |
| 「看周报」 | python3 scripts/soul_reflector.py show，回复内容 |
| 「我的灵魂画像」 | python3 scripts/extract_soul.py show，回复内容 |
| 「知识缺口」 | python3 scripts/find_gaps.py top 10，格式化后回复 |
| 「今天学了什么」 | python3 scripts/active_learner.py today，回复内容 |
| 「灵魂镜状态」 | python3 scripts/daemon_setup.py status + config_manager.py status |
| 「关闭守护模式」 | python3 scripts/daemon_setup.py uninstall + config set |
| 「开启守护模式」 | python3 scripts/daemon_setup.py install |
| 「关闭[模块名]」 | python3 scripts/config_manager.py set modules.<name>.enabled false |
| 「日报改到[时间]」 | 更新config + 重新install daemon |

## 知识缺口识别规则

见 references/gap-analysis.md

## 主动学习工作流

见 references/learning-workflow.md

## 守护模式详细说明

见 references/daemon-mode.md

## 灵魂画像6个维度

1. **思维模式** — 分析/决策习惯
2. **价值观信号** — 在意什么、不在意什么
3. **知识地图** — 懂什么/学什么/缺什么
4. **行为节律** — 什么时间做什么
5. **情绪模式** — 兴奋/烦躁触发点
6. **当前焦点** — 最近高频关注主题

## 重要规则

- **采集时静默**：每小时采集不发任何消息，不打扰用户
- **日报主动推**：不等用户问，定时主动发送
- **学习要消化**：不转发原文，用用户视角提炼
- **画像持续更新**：每天增量更新，不清空历史
- **守护默认开启**：初始化后立即安装cron，无需用户手动开启
