# 发布到魔搭（ModelScope）Skills 中心

本文件记录当前可用的发布路径。ModelScope 前端文案可能随版本微调，但入口和字段基本一致；如果页面与本文不同，按相同含义找按钮即可。

## 上传前检查

确认 `novel-continuation/` 根目录：

- 只有 1 个 `SKILL.md`，且位于根目录；
- 目录名与 `SKILL.md` 的 `name` 一致（当前都叫 `novel-continuation`；MS-Agent 用目录名作为 `skill_id`）；
- `SKILL.md` 的 frontmatter 至少有 `name` 和 `description`；
- 包含 `scripts/`、`resources/`、`reference.md`、`requirements.txt`；
- 不包含 `__pycache__/`、`.test-tmp/`、`.venv/`；
- 如果走 GitHub：仓库必须是 **public**。

> 说明：ModelScope CLI 目前 `modelscope skills` 只有 `add`（下载/安装），没有创建或上传子命令；发布仍需在 Skills 创建页操作。

当前 Skill 的关键信息：

```yaml
name: novel-continuation
description: 根据结构化大纲续写长篇小说，维护章节摘要、人物状态、时间线和伏笔表。用户要求续写下一章、压缩前文、检查伏笔、更新人物状态或继续写小说时使用。
```

## 路线 A：从 GitHub 导入（需要自动同步时选）

### A1. 先把代码放到 GitHub

在浏览器打开 `https://github.com/new`，新建一个空仓库，例如 `novel-continuation`，选择 **Public**，不要勾选自动生成 README。请用你自己的 GitHub 账号创建；如果使用别人的仓库，平台可能要求归属证明或认领审核。然后把本地目录推上去：

```powershell
cd C:\Users\zyq\Documents\deepseek-harness\default-workspace\novel-continuation
git init
git add .
git commit -m "feat: add novel continuation agent skill"
git branch -M main
git remote add origin https://github.com/<你的GitHub用户名>/novel-continuation.git
git push -u origin main
```

如果本机没有 GitHub 登录凭据，`git push` 时会提示登录，或让你填写 Personal Access Token（PAT）。不要把 token 写进仓库文件。

如果 PowerShell 提示“git 不是可识别的命令”，说明本机没有安装 Git，可以：

- 安装 [Git for Windows](https://git-scm.com/download/win)，重开终端后再执行上面的命令；
- 或完全不用 Git：在 GitHub 新建公开仓库后，点 **Add file → Upload files**（或页面上的 **uploading an existing file**），把 `novel-continuation` 文件夹里的 `SKILL.md`、`scripts/`、`resources/`、`reference.md` 等**整个拖进去**，保持目录结构，最后点 **Commit changes**。注意不要把整个文件夹作为额外一层上传，确保 `SKILL.md` 在仓库根目录。

### A2. 在 ModelScope 创建 Skill

1. 打开并登录 `https://modelscope.cn/skills`。
2. 点右上角的 **新建 Skill**（如果页面显示 **开始创建**，点它也可）。
3. 进入创建页（也可以直接打开 `https://modelscope.cn/skills/create`）。
4. 顶部下拉框默认是 **从 Github仓库快速创建**，保持它；旁边还有 **自定义创建**，这里先不用。页面顶部会显示三步：**导入Github → 选择 Skills → 确认创建**。
5. 在 **Github仓库地址** 输入：
   ```text
   https://github.com/<你的GitHub用户名>/novel-continuation
   ```
6. 点 **下一步**。页面会请求 GitHub 解析，等待出现：
   ```text
   请从解析到的Skills中选择导入：
   ```
7. 在解析结果中勾选 `SKILL.md`（如果只解析出一个，通常会自动选中）。**自动同步** 保持 **开启**（以后改 GitHub 仓库，平台每周同步；详情页也可以手动“立即同步”）。
8. 点 **下一步**，进入 **确认创建** 步骤。确认页会带出解析结果。核对/填写：
   - **展示名称**：可填 `小说续写（Novel Continuation）`
   - **Skill 介绍**：可填 `根据结构化大纲续写长篇小说，维护章节摘要、人物状态、时间线和伏笔表。`
   - **Skill 类型 / 开源协议 / 标签 / 封面**：按页面默认或按需填写；没有封面可先跳过。
   - 英文名和路径通常由 `SKILL.md` 的 `name` 与仓库路径决定，保持 `novel-continuation`；如果页面允许编辑，不要改成带空格或中文的名字。
9. 点底部 **创建**。等待出现 **创建成功**，页面会跳到 `.../setting` 设置页。

如果页面提示 **该Github地址已对应有多个重复的Skill**，说明仓库里被扫描到多个 `SKILL.md`；回到 GitHub 确认仓库根目录只有本 Skill 的 `SKILL.md`，再重试。如果是你自己之前创建过同名 Skill，按页面提示选择继续或改名。

### A3. 发布后验证

在 Skill 详情页：

1. 看 **Skill 文件**，确认 `SKILL.md`、`scripts/`、`resources/` 都在；
2. 点 **前往实验场试用**，或在 Agent Playground 里添加本 Skill；
3. 安装命令（详情页顶部通常会显示）：

```bash
npx skills add https://modelscope.cn/skills/@<你的ModelScope用户名>/novel-continuation
```

或：

```bash
pip install --upgrade modelscope
modelscope skills add @<你的ModelScope用户名>/novel-continuation
```

## 路线 B：自定义创建（从本地上传文件夹，本机没有 Git 时推荐）

如果暂时不想用 GitHub、本机没有 Git，或 GitHub 解析失败，可以用本地上传。注意：自定义创建是快照，后续更新要重新上传；GitHub 导入更适合持续维护。

1. 打开 `https://modelscope.cn/skills/create`。
2. 顶部下拉框选择 **自定义创建**。
3. 在 **项目文件** 区域点击上传，选择整个 `novel-continuation` **文件夹**（不是只选 `SKILL.md`）。如果你拿到的是 `novel-continuation.zip`，先解压，再选择解压后的 `novel-continuation` 文件夹；不要直接上传 zip 文件。
4. 页面提示“根目录中必须且仅可包含1个SKILL.md文件”，确认浏览器选择的是 Skill 根目录，且根目录只有一份 `SKILL.md`。
5. 填写 **展示名称**、**Skill 介绍**、**Skill 类型**、**开源协议** 等页面字段。
6. 点 **创建**，等待 **创建成功**。

如果浏览器只弹出单文件选择框，优先回到路线 A；不要只上传一个 `SKILL.md`，否则 `scripts/` 和 `resources/` 会丢失。

## 在 Agent Playground 里试用

1. 打开 `https://modelscope.cn/agents/playground`。
2. 在 Agent 配置里找到 Skills 区域，点 **添加 Skills**。
3. 选择 **从Skills中心添加**，搜索 `novel-continuation`，添加。
4. 先确认技能和脚本能被找到：

```text
请使用 novel-continuation 技能，先阅读它的 SKILL.md（如果宿主提供 skill_view 就用它），告诉我 Skill 根目录、可执行脚本，以及 resources/outline.example.yaml 的位置。先不要写正文。
```

预期：Agent 能说出 `scripts/init_project.py`、`scripts/save_chapter.py` 等脚本，并找到示例大纲。

5. 让 Agent 初始化测试项目：

```text
用示例大纲 resources/outline.example.yaml 初始化一个测试项目 ./my_novel，然后运行 get_context 查看第 1 章上下文。
```

预期：出现 `my_novel/outline.yaml`、`my_novel/state.json`、`my_novel/chapters/`、`my_novel/summaries/`、`my_novel/logs/`；`get_context` 返回第 1 章信息。

6. 让 Agent 先规划、写正文、生成摘要，但只做 dry-run：

```text
按第 1 章大纲规划并写一版正文，保存为 ./draft.md；同时生成第 1 章摘要 JSON，保存为 ./summary.json。先只执行 save_chapter 的 --dry-run，不要正式保存，把结果给我看。
```

预期：`save_chapter --dry-run` 返回校验结果和 warnings，但 `my_novel/chapters/ch001.md` 还没有正式写入。

7. 确认后正式保存并查看进度：

```text
确认摘要无误，正式保存第 1 章，然后运行 status 查看进度。
```

预期：出现 `my_novel/chapters/ch001.md` 和 `my_novel/summaries/ch001.json`，`state.json` 的 `current_chapter` 变成 `2`。

如果第 4 步 Agent 说不能执行脚本或没有文件权限，检查 Agent 配置里是否启用了代码执行/文件工具；没有执行能力时，它只能读 `SKILL.md`，无法自动运行这套流程。

## 常见报错

| 页面提示 | 原因 | 处理 |
| --- | --- | --- |
| 当前来源地址指向的Skill.md文件中缺失 name 或 description 字段 | `SKILL.md` frontmatter 缺字段或 YAML 写错 | 检查文件最上方 `---` 块，确认 `name`、`description` 都有值 |
| 根目录中必须且仅可包含1个SKILL.md文件 | 上传了错误目录，或仓库有多个 `SKILL.md` | 只选 Skill 根目录；GitHub 仓库保持根目录唯一一份 |
| 请输入正确的Github仓库地址 | 地址不是 `https://github.com/...` 形式 | 使用公开仓库的 HTTPS 地址 |
| 当前来源地址指向的Github仓库或者目录未找到有效Skills | 仓库私有、地址错、`SKILL.md` 不在根目录 | 改为 Public；确认根目录有 `SKILL.md` |
| 该Github地址已对应有多个重复的Skill | 仓库扫描到多个 Skill | 只保留一个 `SKILL.md`，或按提示选择 |
| 自动同步开启后如何更新 | 平台每周自动同步，也可手动同步 | 详情页/设置页找“立即同步” |
| `ModuleNotFoundError: No module named 'yaml'` | 运行环境没装 PyYAML | 执行 `python -m pip install -r requirements.txt` |
| `python: command not found` 或 `python3: command not found` | 命令名或环境不同 | 改用存在的命令；确认 Python 3.10+ |
| `outline.yaml 与项目初始化时的内容不一致` | 初始化后改过大纲 | 恢复原大纲；或备份项目后用新大纲重新初始化（v0 不自动迁移） |
| `本章大纲要求埋设/回收伏笔 Fxxx...` | 摘要没有覆盖本章 `plant`/`payoff` | 在 `foreshadowing_updates` 里补上对应 id 和 `planted`/`resolved` 更新，重新 dry-run |
| `平台功能维护中，暂不支持自定义创建` | 自定义创建入口临时关闭 | 改用路线 A（GitHub 导入）；没有 Git 可用 GitHub 网页 Upload files |

## 更新 Skill

- **GitHub 导入**：改本地代码 → `git add/commit/push` → 在 ModelScope Skill 设置页点“立即同步”，或等待平台每周自动同步。
- **自定义创建**：重新上传整个 Skill 文件夹；页面会提示上传新文件并替换原有文件。