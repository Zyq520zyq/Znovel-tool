---
name: novel-continuation
description: 根据结构化大纲续写长篇小说，维护章节摘要、人物状态、时间线和伏笔表。用户要求续写下一章、压缩前文、检查伏笔、更新人物状态或继续写小说时使用。
---

# 小说续写（Novel Continuation）

## 目标

把大纲当作不可随意改写的长期任务，把已写正文压缩成可检索的状态。每次只处理当前一章，避免把整本小说塞进上下文。

本 Skill **不调用模型 API**。章节计划、正文和摘要 JSON 都由宿主模型生成；脚本只负责上下文拼装、校验和持久化。这样同一套 Skill 可以放进 MS-Agent、Agent Playground 或其他支持 Agent Skills 的宿主。

## 适用场景

- 用户说“继续写第 N 章”“按大纲续写”“把前文压缩一下再写”。
- 用户要检查哪些伏笔该回收、人物知道什么、当前时间线。
- 用户给出章节正文和摘要，要求保存进度。

`tests/`、`README.md`、`PUBLISH.md` 只用于开发验证和发布；执行小说续写时不需要读取或运行它们，只需按本文件流程使用 `reference.md` 和 `resources/`。

## 项目目录

一个小说项目包含以下文件：

```text
my_novel/
  outline.yaml          # 只读大纲，初始化后不要改
  state.json            # 唯一可变状态，由脚本维护
  chapters/
    ch001.md
  summaries/
    ch001.json
  logs/
    events.jsonl
    state_before_ch001.json
```

## 标准工作流

以下命令中的 `scripts/...` 相对于本 Skill 根目录；`--project` 指向小说项目目录。  
如果宿主没有把当前目录设在 Skill 根目录，先确认包含 `SKILL.md` 的目录，再 `cd` 过去或用绝对路径调用脚本；`python` 命令不存在时改用 `python3`。

### 1. 初始化（只在项目开始时做一次）

先按 `resources/outline.example.yaml` 的格式准备 `outline.yaml`，然后运行：

```bash
python scripts/init_project.py --outline ./outline.yaml --project ./my_novel
```

初始化会复制大纲、计算 SHA-256、创建空状态，并把所有伏笔初始化为 `planned`。  
**不要用 `--force` 重来**，除非用户明确同意；旧状态会备份到 `logs/`。

### 2. 取上下文

```bash
python scripts/get_context.py --project ./my_novel
```

输出 JSON 中包含：

- 当前章节的大纲切片（goal、beats、must_include、must_not、plant、payoff、word_target）
- 最近 3 章摘要、篇章摘要
- 人物当前状态与知情/不知情列表
- 与本章相关的未回收伏笔（含 `overdue`、`due_soon`）
- 未解线索、最近事实、上一章末尾 800 字

需要压缩上下文时，用 `--recent`、`--tail-chars`、`--lookahead` 调小；不要直接读取所有历史章节。  
`get_context` 是只读的，可以安全重复运行。

### 3. 规划与写作（宿主模型）

严格按 `chapter.beats`、`must_include`、`must_not`、`word_target` 写作。  
**先读 `reference.md` 里的提示词模板**；需要时把它们作为系统/用户提示交给宿主模型。

硬规则：

1. `outline.yaml` 是只读的。大纲要改，先停下和用户确认，不要把改动偷偷写进正文。
2. 不直接手改 `state.json`，只通过 `save_chapter.py` 更新。
3. 不发明新的伏笔 id；只能使用 `state.json` 里已有的 id。
4. 大纲在本章要求 `plant` 的伏笔，摘要必须给出 `planted`/`hinted`/`resolved` 更新；要求 `payoff` 的，必须给出 `resolved` 更新。保存脚本会强制检查。
5. 人物不知道某事时，不要让他/她说出来或按已知行动；检查 `does_not_know`。
6. 不要在正文里写“本章完”“以下是第 N 章”等元信息。

### 4. 生成章节摘要 JSON

保存前，先生成符合 `resources/chapter_summary.schema.json` 的 JSON。最小示例见 `resources/chapter_summary.example.json`。

关键字段：

```json
{
  "chapter": 1,
  "summary": "本章发生了什么",
  "events": ["事件 1", "事件 2"],
  "foreshadowing_updates": [
    {"id": "F001", "status": "planted", "evidence": "正文中的原句"}
  ]
}
```

- `summary`：本章摘要，供后续压缩上下文使用。
- `events`：本章关键事件列表。
- `character_updates`：人物状态变化（`state`、`knows_add`、`knows_remove` 等）。
- `new_characters`：本章首次出现的人物；主要新人物仍应优先写进大纲。
- `new_facts`：需要长期记住的事实，必须带 `evidence`。
- `timeline_events`：时间线事件。
- `foreshadowing_updates`：伏笔状态变化；`planted`/`hinted`/`resolved` 必须带 `evidence`。
- `threads_add` / `threads_resolve`：未解线索的添加/解决。
- `arc_summary`：可选，更新篇章摘要。

### 5. 保存（先 dry-run）

```bash
python scripts/save_chapter.py --project ./my_novel \
  --text-file ./draft.md --summary-file ./summary.json --dry-run
```

确认无误后去掉 `--dry-run`：

```bash
python scripts/save_chapter.py --project ./my_novel \
  --text-file ./draft.md --summary-file ./summary.json
```

保存脚本会：

- 校验摘要的章节号、伏笔 id 与状态迁移；
- 校验 `plant`/`payoff` 是否被摘要覆盖；
- 写入 `chapters/chNNN.md`、`summaries/chNNN.json`、`state.json`；
- 备份旧状态并写 `logs/events.jsonl`；
- 返回 `next_chapter` 和 `warnings`。

如果返回校验错误，改正文或摘要后重试，**不要绕过脚本改 state**。  
如果返回警告（字数、must_include、must_not、人物未出现、伏笔过期），判断是否需要修订；警告不阻止保存，但应在进入下一章前处理或向用户说明。

### 6. 查看状态

```bash
python scripts/status.py --project ./my_novel
python scripts/status.py --project ./my_novel --json
```

`status` 会显示下一章、未回收伏笔（过期/即将到期）、未解线索和上一章摘要。

## 上下文压缩策略

- 每章保存“结构化摘要”，不是全文摘要。
- `get_context` 默认只注入：当前章大纲 + 最近 3 章摘要 + 篇章摘要 + 相关伏笔 + 上一章尾部。
- 不要一次读取 `chapters/` 下所有正文；需要查某章细节时再单独读取对应文件。
- 人物状态只保留“当前状态 + 知道什么 + 不知道什么”，不保留完整履历。
- 伏笔默认只注入未回收项和本章相关项；已回收项保存在 `state.json` 中供审计。

## 参考

- 提示词与审稿模板：`reference.md`
- 大纲示例：`resources/outline.example.yaml`
- 摘要示例：`resources/chapter_summary.example.json`
- 摘要 Schema：`resources/chapter_summary.schema.json`
- 状态 Schema：`resources/state.schema.json`
- 环境要求：Python 3.10+、PyYAML（`pip install -r requirements.txt`）。若运行时报 `ModuleNotFoundError: No module named 'yaml'`，先执行 `python -m pip install -r requirements.txt`。
