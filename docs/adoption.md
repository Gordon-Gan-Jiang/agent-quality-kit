# Adoption

## 1. Choose the installation path

| 目标 | 推荐方式 | 是否修改目标工程 | 是否包含项目规则 |
|---|---|---|---|
| 团队项目固定版本接入 | `scripts/manage_project.py` | 是，只修改受管理资产 | 是 |
| 在 Codex Plugins Directory 中发现和安装 | repo marketplace | 否 | 否 |
| 给当前用户全局安装 Skill 和沟通规则 | `scripts/install.py` | 否，修改用户级配置 | 是，全局规则 |
| 在一个目标项目中自包含分发插件 | 复制插件包 + 项目 `.codex/config.toml` | 是，手工复制 | 否 |

项目级生命周期是“线路 B”：

```text
init → doctor → sync → doctor → uninstall
```

它和 Codex 插件安装是两个不同层次：

- 插件安装负责让 Codex 发现能力，缓存在用户级目录；
- 项目安装负责把项目需要的 Skill、`AGENTS.md` 规则和版本清单写进工程；
- 两者可以并存，但不要同时依赖同名全局 Skill 和项目 Skill。

## 2. Project-level installation

在 `agent-quality-kit` 仓库中执行：

```bash
git clone https://github.com/Gordon-Gan-Jiang/agent-quality-kit.git
cd agent-quality-kit
```

先预览目标项目的变更：

```bash
python3 scripts/manage_project.py init --project /path/to/project
```

确认后应用：

```bash
python3 scripts/manage_project.py init --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

目标项目会得到：

```text
target-project/
├── .agents/
│   └── skills/
│       └── tech-comm/
│           ├── SKILL.md
│           ├── agents/openai.yaml
│           └── references/
├── AGENTS.md
└── .agent-quality-kit/
    └── install.json
```

`init` 是幂等的：

- 已有 `install.json` 时不会重复安装，只提示使用 `sync`；
- 已有同名 Skill 但没有安装清单时，默认拒绝覆盖；
- 使用 `--force` 才会先备份再替换；
- `AGENTS.md` 中只更新本工具的受管理块，保留其他内容。

### 2.1 `AGENTS.md` managed block

项目块由 `core/AGENTS.fragment.md` 和 `core/project-AGENTS.fragment.md` 合并而成，因此项目级安装不依赖用户级全局规则。它使用独立标记，不与 specflow 或其他工具共用：

```markdown
<!-- BEGIN agent-quality-kit-project -->
# Global technical communication contract

1. Answer the question the user actually asked; put the conclusion before the supporting detail.
2. Match answer length to task complexity. Do not turn a simple question into a heading-heavy template.
...
10. Project `AGENTS.md` instructions, the user's current request, and security or business constraints override this contract.

## Technical expression

- Follow the global technical communication contract.
- This project's commands, architecture boundaries, data contracts, and acceptance criteria take precedence over generic writing advice.
...
<!-- END agent-quality-kit-project -->
```

如果目标项目已经有 specflow 块，两者会同时保留。卸载本工具时只删除自己的块。

### 2.2 Install manifest

`.agent-quality-kit/install.json` 记录：

- kit 版本；
- 托管文件列表；
- 每个文件的 SHA-256；
- `AGENTS.md` 受管理块的 SHA-256；
- 首次安装时间和最近同步时间。

它是 `sync` 和 `doctor` 判断“上游变更”“本地修改”和“冲突”的依据。不要把本机绝对路径写进这个文件。

目标项目通常应该提交：

```text
.agents/skills/tech-comm/
AGENTS.md
.agent-quality-kit/install.json
```

冲突备份 `.agent-quality-kit/backups/` 不应提交。如果目标项目的 `.gitignore` 忽略了 `.agents/`，需要调整忽略规则，确保托管 Skill 可以随项目审查；否则团队成员只能各自运行安装器。

## 3. Upgrade

升级分两步：更新工具仓库，再同步目标项目。

```bash
cd /path/to/agent-quality-kit
git pull

python3 scripts/manage_project.py sync --project /path/to/project
python3 scripts/manage_project.py sync --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

`sync` 默认是 dry-run，先显示计划，不修改文件。

### 3.1 v0.2.0 skill rename migration

`v0.2.0` changes the explicit skill name from `technical-communication` to `tech-comm`. Existing projects with a `v0.1.x` manifest are migrated by `sync`:

1. Run `sync` without `--apply` and confirm the plan adds `tech-comm` files and removes the old managed files;
2. Run `sync --apply`;
3. Run `doctor` and verify the manifest now points to `.agents/skills/tech-comm`.

User-created files inside the old skill directory are preserved. If a legacy managed file was modified locally, `sync` refuses to delete or replace it until `--force` is used; `--force` backs it up under `.agent-quality-kit/backups/sync-*`.

同步判断规则：

| 当前文件 | 上游文件 | 行为 |
|---|---|---|
| 未修改 | 有变化 | 更新 |
| 本地修改 | 无变化 | 保留，并提示本地修改 |
| 本地修改 | 有变化 | 冲突，默认中止 |
| 文件缺失 | 存在 | 重新安装 |
| 上游删除 | 本地未修改 | 删除托管文件 |
| 上游删除 | 本地修改 | 冲突，默认中止 |

确认要覆盖冲突时：

```bash
python3 scripts/manage_project.py sync --project /path/to/project --apply --force
```

`--force` 会先备份冲突文件到 `.agent-quality-kit/backups/sync-*`。

### 3.1 Upgrade checklist

1. 先在工具仓库运行 `bash scripts/check.sh`；
2. 在目标项目运行 `sync` dry-run；
3. 检查冲突和删除项；
4. 使用 `--apply`；
5. 运行 `doctor`；
6. 提交目标项目中的 `.agents`、`AGENTS.md` 和 `.agent-quality-kit/install.json` 变更；
7. 如果团队使用 CI，在 CI 中运行 `doctor` 并拒绝托管资产漂移。

## 4. Uninstall and rollback

先预览：

```bash
python3 scripts/manage_project.py uninstall --project /path/to/project
```

应用：

```bash
python3 scripts/manage_project.py uninstall --project /path/to/project --apply
```

只删除安装清单中登记的文件和本工具的 `AGENTS.md` 管理块。用户新增文件、其他工具的块和手写规则都会保留。

如果托管文件或管理块被本地修改，默认拒绝卸载。确认后再使用：

```bash
python3 scripts/manage_project.py uninstall --project /path/to/project --apply --force
```

回滚时也可以使用 `.agent-quality-kit/backups/` 中的备份。

## 5. Codex plugin installation

插件路线适合个人在 Codex 页面中发现和安装能力，不负责把项目规则写入工程。

仓库中的 `.agents/plugins/marketplace.json` 是仓库级 marketplace：

```json
{
  "name": "agent-quality-kit",
  "interface": {
    "displayName": "Agent Quality Kit"
  },
  "plugins": [
    {
      "name": "engineering-communication",
      "source": {
        "source": "local",
        "path": "./plugins/engineering-communication"
      },
      "policy": {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL"
      },
      "category": "Developer Tools"
    }
  ]
}
```

`source.path` 相对于 marketplace 根目录解析，必须以 `./` 开头并留在仓库内部。

### 5.1 Open the local repo

1. 在 Codex 中打开本仓库并信任项目；
2. 重启 ChatGPT desktop app；
3. 打开 **Plugins Directory**；
4. 选择 **Agent Quality Kit**；
5. 安装 **Engineering Communication**。

如果桌面端没有显示 marketplace，可以在终端注册来源后重启：

```bash
codex plugin marketplace add /absolute/path/to/agent-quality-kit
codex plugin marketplace list
codex plugin list
```

远端来源建议固定 tag：

```bash
codex plugin marketplace add Gordon-Gan-Jiang/agent-quality-kit --ref v0.2.0
```

### 5.2 Enable it for one project

在目标项目的 `.codex/config.toml` 中写入：

```toml
[plugins."engineering-communication@agent-quality-kit"]
enabled = true
```

Codex 只加载受信任项目的项目级配置。设置 `enabled = false` 会关闭该项目中的启用状态，但不会删除已安装的插件文件。

插件安装的是 `tech-comm` Skill，不会自动修改目标项目的 `AGENTS.md`。需要项目规则时，使用第 2 节的项目级安装器。

## 6. Global script installation

先预览：

```bash
python3 scripts/install.py --print
```

应用：

```bash
python3 scripts/install.py --apply
```

安装后的布局：

```text
${CODEX_HOME:-~/.codex}/AGENTS.md
${CODEX_HOME:-~/.codex}/skills/tech-comm -> <repo>/plugins/engineering-communication/skills/tech-comm
```

全局规则使用全局受管理标记：

```markdown
<!-- BEGIN agent-quality-kit -->
...
<!-- END agent-quality-kit -->
```

重复执行安装会替换该块，不会覆盖标记块之外的内容。已有同名 Skill 会先重命名为带时间戳的备份。

如果只想安装 Skill，不修改全局 `AGENTS.md`：

```bash
python3 scripts/install.py --apply --no-agents
```

## 7. Add project rules

项目级安装器已经会写入 `core/project-AGENTS.fragment.md`。如果采用手工安装，把该片段合并到目标项目的 `AGENTS.md`。项目规则应保留自己的：

- 常用命令；
- 架构边界；
- 数据契约；
- 验收标准；
- 已知坑。

不要把项目的长篇事实文档复制到全局规则。

## 8. Validate

```bash
python3 scripts/validate_kit.py
python3 -m unittest discover -s tests -v
python3 scripts/manage_project.py doctor --project /path/to/project
```

如果安装了 `agnix`，建议再运行：

```bash
agnix .
```

## 9. Baseline first

在启用 Skill 前，先记录 15 个真实任务的当前输出、token、延迟和人工评分。不要在没有基线的情况下只凭主观感觉判断“变好了”。

## 10. A/B evaluation

建议至少四组：

```text
A: 当前基线
B: 只加全局规则
C: 全局规则 + tech-comm
D: 全局规则 + 多个 Skill
```

每个任务至少 3 次。复杂任务和存在明显方差的类别跑 5 次。

## 11. Version pinning

跨项目使用时，不要直接依赖浮动分支。给能力包打 tag：

```bash
git tag v0.2.0
```

项目在 `.agent-quality-kit/install.json` 和仓库提交中记录版本。升级前重新跑评测和 `validate_kit.py`。

## 12. Optional next steps

只有满足以下条件才增加专项 Skill：

- 有明确的、与主 Skill 不重叠的触发描述；
- 有至少 3 个真实评测案例；
- 显式调用时质量有明显提升；
- 自动触发不会污染简单问答；
- 成本和延迟可接受。
