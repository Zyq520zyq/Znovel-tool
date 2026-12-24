# novel-continuation

一个面向长篇小说续写的 Agent Skill：把大纲作为只读的长期任务，把已写章节压缩成结构化摘要，并持续维护人物状态、时间线、未解线索和伏笔表。

它适合放在支持 [Anthropic Agent Skills](https://modelscope.cn/skills) 协议的宿主中使用，例如 ModelScope 的 MS-Agent / Agent Playground。章节正文由宿主模型生成，Python 脚本负责上下文拼装、校验和持久化；脚本本身不调用任何模型 API。

## 解决什么问题

长篇小说续写常见的失败模式：

- 每次把前文全塞进上下文，越写越贵，最后超限。
- 前文只有模糊摘要，人物知道什么、不知道什么逐渐矛盾。
- 伏笔埋了就忘，或者提前泄底。
- 模型自由发挥，偏离大纲。
- 改了正文但没有同步摘要和状态，下一次续写接不上。

这个 Skill 用固定的章节任务序列解决：

```text
get_context -> plan -> write -> review -> archive(summary) -> save -> status
```

## 快速开始

要求：Python 3.10+。依赖只有 PyYAML；MS-Agent 的 `requirements/framework.txt` 已经包含 `pyyaml`。

```powershell
python -m pip install -r requirements.txt

# 1. 用示例大纲初始化项目
python scripts/init_project.py `
  --outline resources/outline.example.yaml `
  --project ./my_novel

# 2. 查看第 1 章上下文
python scripts/get_context.py --project ./my_novel

# 3. 把正文写到 draft.md，把摘要写到 summary.json
python scripts/save_chapter.py `
  --project ./my_novel `
  --text-file ./draft.md `
  --summary-file ./summary.json `
  --dry-run

# 4. 确认后正式保存
python scripts/save_chapter.py `
  --project ./my_novel `
  --text-file ./draft.md `
  --summary-file ./summary.json

# 5. 查看进度
python scripts/status.py --project ./my_novel
```

第一次使用时，可以直接复制 `resources/chapter_summary.example.json` 作为第 1 章摘要模板。

## 目录结构

```text
novel-continuation/
  SKILL.md                          # Skill 入口说明
  reference.md                      # 提示词与审稿模板
  requirements.txt
  PUBLISH.md                        # 发布到 ModelScope 的逐步指引
  LICENSE
  scripts/
    common.py                       # 共享校验与状态逻辑
    init_project.py                 # 初始化项目
    get_context.py                  # 生成当前章上下文
    save_chapter.py                 # 校验并保存一章
    status.py                       # 查看进度
  resources/
    outline.example.yaml
    chapter_summary.example.json
    chapter_summary.schema.json
    state.schema.json
  tests/
    test_workflow.py
    test_manifest.py
```

## 核心设计

### 只读大纲

`outline.yaml` 在初始化时复制进项目并记录 SHA-256。后续 `get_context` 和 `save_chapter` 都会校验哈希；大纲被改动时会拒绝继续，避免旧状态和新大纲错位。

### 分层上下文

`get_context` 返回：

- 当前章节的大纲切片；
- 最近 N 章摘要（默认 3）；
- 当前篇章摘要；
- 人物状态与知情/不知情列表；
- 相关未回收伏笔（过期/即将到期优先）；
- 未解线索、最近事实、上一章末尾片段。

不返回全部历史正文。

### 伏笔账本

每个伏笔有固定 id 和状态机：

```text
planned -> planted -> hinted -> resolved
                  \-> dropped
```

- 大纲可以声明 `plant` 和 `payoff` 章节。
- 本章有 `plant` 时，摘要必须覆盖；本章有 `payoff` 时，摘要必须标记 `resolved`。
- `resolved` / `dropped` 为终态，不能回退。
- 伏笔项不删除，保留证据和回收章节，方便审计。

### 人物状态

每个人物维护：

- `state`：当前处境/目标/情绪；
- `knows`：已经知道的信息；
- `does_not_know`：必须保持无知的信息。

章节摘要在保存时更新这些字段。

## 在 MS-Agent / Agent Playground 中使用

### 发布到 ModelScope 后（推荐）

1. 按 [PUBLISH.md](PUBLISH.md) 把 Skill 上传到 ModelScope Skills 中心。
2. 打开 Agent Playground，在 Agent 配置里点 **添加 Skills** → **从Skills中心添加**，选择 `novel-continuation`。
3. 在对话里发：“请使用 novel-continuation 技能，先读 resources/outline.example.yaml 的格式，然后帮我续写下一章。”

### 本地 MS-Agent（Python SDK）

把本目录加入 agent 配置的 `skills.sources`：

```python
import asyncio

from omegaconf import OmegaConf
from ms_agent import LLMAgent

async def main():
    config = OmegaConf.create({
        "skills": {
            "sources": [
                {"type": "local", "path": "./novel-continuation"},
            ],
        },
    })
    agent = LLMAgent(config=config)
    await agent.run(
        "请使用 novel-continuation 技能，读取 ./my_novel/outline.yaml 和现有状态，续写下一章。"
    )

asyncio.run(main())
```

当前 MS-Agent 源码用 `skills.sources` 配置本地来源，`path` 指向 Skill 根目录；目录名就是 `skill_id`。安装：`python -m pip install -U ms-agent`，并先设置 `MODELSCOPE_API_KEY`。具体参数以你安装的 MS-Agent 版本为准。也可以把本 Skill 发布到 ModelScope Skills 中心后再通过 `modelscope skills add` 安装。

发布步骤、页面按钮和常见报错见 [PUBLISH.md](PUBLISH.md)。

## 测试

```powershell
python -m unittest discover -s tests -v
```

测试会完整走一遍：初始化示例项目 -> 取上下文 -> 保存第 1 章（先 dry-run）-> 保存第 2 章 -> 拒绝缺少回收第 3 章伏笔的摘要 -> 第 3 章完成 -> 状态显示完成。测试还会确认大纲文件未被修改，并校验 `SKILL.md` frontmatter、目录名与 `name` 对齐、唯一 `SKILL.md`、资源解析，以及 MS-Agent 名称/描述长度限制。

## 已验证

- `python -m unittest discover -s tests -v`：8 个测试通过。
- 用 MS-Agent 当前源码的 `SkillSchemaParser` 解析本目录：`skill_id` 和 `name` 均为 `novel-continuation`，`validation_errors=[]`。
- 按 [PUBLISH.md](PUBLISH.md) 的流程用示例大纲跑通第 1 章：dry-run 无警告，正式保存后 `current_chapter=2`，`F001` 为 `planted`。

## 发布到 ModelScope

Skill 根目录必须包含 `SKILL.md`。推荐流程：

1. 把本目录推送到 GitHub 仓库，确保 `SKILL.md` 在仓库根目录。
2. 打开 ModelScope Skills 中心，选择“创建 Skill / 从 GitHub 导入”。
3. 填写仓库地址、Skill 名称和简介，提交后等待平台解析 `SKILL.md`。
4. 在 Agent Playground 中选择该 Skill 进行试用。

具体上传点击步骤见项目交付说明或对话中的逐步指引。

## 已知边界

- 本版本不自动迁移“大纲哈希变化”后的旧状态；改大纲前请先备份并与维护者确认迁移方案。
- 本版本不允许覆盖已保存章节；需要重写时先保留备份，再扩展脚本或手动回退。
- 摘要和状态校验在本地完成，不依赖模型 API。
