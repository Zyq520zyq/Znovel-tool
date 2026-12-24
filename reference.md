# Reference：提示词与审稿模板

本文件给宿主模型使用。脚本不负责生成文学内容；下面是推荐的分阶段提示词。

## 0. 总原则

- 一次只写当前一章。不要用自由发挥的 ReAct 循环替代固定流程。
- 动笔前先运行 `get_context.py`，只使用返回的上下文和当前章大纲。
- `outline.yaml` 是唯一长期任务源；`state.json` 是唯一状态源。
- 正文、摘要、状态三者必须一致：正文里没有发生的，不要写进摘要；摘要里说发生的，正文要有依据。
- 摘要里的 `evidence` 应该是正文原句或非常接近原句的摘录，方便未来核对。
- 如果不确定，停下来问用户；不要自行补完重大设定。

## 1. 章节规划提示词

```text
你是长篇小说续写助手。下面是一个小说项目的当前上下文（JSON）。
请为第 {chapter} 章生成一个可执行的分场计划，只返回 JSON，不要写正文。

要求：
1. 严格遵循 chapter.goal、chapter.beats、must_include、must_not。
2. 本章开始时人物只能知道 characters.*.knows 里的信息；不知道 does_not_know 里的信息。
3. 如果 chapter.plant 不为空，必须安排具体场景把这些伏笔自然埋下。
4. 如果 chapter.payoff 不为空，必须安排回收，并说明靠什么证据/动作让读者信服。
5. 不要引入未在大纲中出现的主要人物、主要地点或重大新设定。
6. 字数目标：{word_target} 个中文字符。
7. 计划要能直接指导写作，不要写抽象的主题分析。

返回 JSON：
{
  "chapter": {chapter},
  "scenes": [
    {
      "scene": "场景名",
      "purpose": "这一场推进什么",
      "characters": ["人物"],
      "conflict": "冲突",
      "outcome": "结果",
      "plant": ["F001"],
      "payoff": []
    }
  ],
  "plant": ["F001"],
  "payoff": [],
  "continuity_checks": ["检查点"],
  "risks": ["风险"]
}
```

## 2. 章节写作提示词

```text
你是小说写手。根据下面的上下文和分场计划，写第 {chapter} 章正文。

硬约束：
- 视角：{pov}；时态：{tense}；语言：{language}。
- 风格：{style}。
- 字数目标：约 {word_target} 个中文字符。
- 必须出现：{must_include}。
- 禁止出现：{must_not}。
- 本章大纲 goal：{goal}
- 本章 beats：{beats}
- 人物当前状态：{characters}
- 上一章结尾：{previous_tail}
- 相关伏笔：{foreshadowing}
- 未解线索：{open_threads}

写作要求：
1. 只输出正文，不要输出章节说明、提示词解释、字数统计或“本章完”。
2. 用具体动作、对话和细节推进，不要用总结性叙述代替场景。
3. 人物不能说出/使用其 does_not_know 的信息。
4. 伏笔要自然出现，不要在正文中标注“这是伏笔”。
5. 本章结尾留出推动下一章的钩子，但不要提前写下一章内容。
6. 不要新增未在大纲中定义的主要人物或重大设定；次要人物可以出现，但要控制篇幅。
```

## 3. 审稿提示词

```text
你是小说编辑。根据当前章大纲、上下文和正文，做一次严格审稿。
只返回 JSON，不要改正文。

检查项：
1. 是否完成 chapter.goal 和 chapter.beats？
2. must_include 是否出现？must_not 是否被违反？
3. 是否与最近章节摘要、人物状态、时间线矛盾？
4. 人物是否使用了不该知道的信息？
5. chapter.plant 是否真的埋下？chapter.payoff 是否真的回收？
6. 字数是否接近 word_target？
7. 文风是否与 style 一致？有没有明显的 AI 腔、重复、说明文式对话？

返回：
{
  "verdict": "pass" | "revise",
  "score": 0,
  "issues": [
    {"severity": "blocker" | "major" | "minor", "type": "outline|continuity|knowledge|foreshadowing|style|length", "detail": "具体问题", "suggestion": "修改建议"}
  ],
  "must_fix": ["必须修的问题"],
  "optional": ["可选优化"]
}
```

只有 `verdict=pass` 或所有 `blocker` 都解决后，才进入归档。

## 4. 归档提示词（生成 summary JSON）

```text
你是小说归档员。阅读正文，生成第 {chapter} 章的结构化摘要 JSON。
只返回 JSON，不要写解释。

要求：
1. chapter 必须等于 {chapter}。
2. summary 用 2-4 句话概括本章主要事件与结果。
3. events 按时间顺序列出关键事件。
4. character_updates 只写本章发生变化的人物：
   - state：人物在章末的状态；
   - knows_add / knows_remove：人物获知/遗忘的信息；
   - does_not_know_add / does_not_know_remove：需要保持无知的边界。
5. new_characters 只写本章首次出现、后续还需要记住的人物。
6. new_facts 每条都必须有 evidence（正文原句）。
7. timeline_events 记录可定位的时间点、事件和 evidence。
8. foreshadowing_updates：
   - id 只能使用 state 中已有 id；
   - 状态只能按 planned -> planted/hinted/dropped，planted -> hinted/resolved/dropped，hinted -> resolved/dropped；
   - planted/hinted/resolved 必须带 evidence（正文原句）；
   - 本章 outline 的 plant 必须覆盖；payoff 必须为 resolved。
9. threads_add / threads_resolve 写未解线索的变化；resolve 的内容必须与 state.open_threads 中的文本一致。
10. arc_summary 可选，用 1-2 句话更新当前篇章摘要。
```

## 5. 最小 summary 模板

```json
{
  "chapter": 1,
  "summary": "2-4 句话概括本章",
  "events": ["关键事件 1", "关键事件 2"],
  "character_updates": [
    {
      "name": "林舟",
      "state": "章末状态",
      "knows_add": ["新知道的信息"],
      "knows_remove": []
    }
  ],
  "new_characters": [],
  "new_facts": [
    {"fact": "需要长期记住的事实", "evidence": "正文原句"}
  ],
  "timeline_events": [
    {"time": "傍晚", "event": "发生了什么事", "evidence": "正文原句"}
  ],
  "foreshadowing_updates": [
    {"id": "F001", "status": "planted", "evidence": "正文原句"}
  ],
  "threads_add": ["新的未解线索"],
  "threads_resolve": [],
  "arc_summary": "当前篇章摘要"
}
```

## 6. 常见失败处理

| 情况 | 处理 |
| --- | --- |
| `save_chapter` 报“本章大纲要求埋设伏笔 Fxxx” | 正文确实没埋，或摘要漏了；补正文/补摘要，不要删大纲。 |
| `save_chapter` 报状态迁移非法 | 检查伏笔当前 status；只能按状态机前进；不能把 resolved 改回 planted。 |
| 摘要引用了未知人物 | 先确认大纲里是否有人物；首次出现的人物放 `new_characters`，或先请用户改大纲。 |
| 摘要 `threads_resolve` 找不到 | 必须与 `state.open_threads` 原文一致；不要改写线索措辞。 |
| `get_context` 报 outline hash 不一致 | 大纲被改过。停下来向用户说明，备份项目并讨论迁移；不要直接重初始化。 |
| `save_chapter` 返回字数警告 | 若低于目标 50%，回到写作阶段扩写；若用户接受短章，说明原因后再保存。 |
| `must_not` 警告 | 通常需要改正文；如果只是词面误伤，向用户解释。 |

## 7. 上下文预算建议

- 默认 `get_context`：最近 3 章摘要 + 上一章 800 字 + 当前章大纲。足够写大多数章节。
- 如果出现“人物动机记不清”，不要加全文；用 `grep` 在特定章节中搜索关键词，再只读该段。
- 如果伏笔太多，优先看 `overdue`、`due_soon` 和 `importance=major`。
- 每次保存后运行 `status.py`，用输出确认 `current_chapter` 和未回收伏笔，再决定下一章。