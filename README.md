# Agent Quality Kit

[![Quality gates](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/blob/main/LICENSE)
[![Version](https://img.shields.io/badge/version-v0.2.0-2563EB.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/releases)

一个可跨项目复用的 Codex 沟通能力包。目标不是让模型“写得更像 AI”，而是让技术回答更容易判断：

- 结论是否先出现；
- 事实和推断是否分开；
- 证据、约束和取舍是否完整；
- 未执行、未查证的内容是否如实说明；
- 简单问题是否没有被扩写成模板。

## 设计原则

```text
薄全局规则
  → 项目事实与边界
  → 明确的 Skill 路由
  → 单一主 Skill + 按需 references
  → 确定性检查
  → A/B 评测
```

这不是一个“多装几个写作 Skill”的仓库。核心能力只有一个 `tech-comm` Skill，专项长文和润色能力应当在证明有增益后再增加。

## GitHub

- 仓库：[Gordon-Gan-Jiang/agent-quality-kit](https://github.com/Gordon-Gan-Jiang/agent-quality-kit)
- Issues：[问题反馈与需求](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/issues)
- Releases：[版本发布](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/releases)
- CI：[Quality Gates](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml)
- 相关工程实践：[TradingAgents-AShare](https://github.com/Gordon-Gan-Jiang/TradingAgents-AShare)

## 仓库结构

```text
agent-quality-kit/
├── plugins/engineering-communication/   # 可分发的 Codex 插件包
│   ├── plugin.json                      # 可移植 Agent Plugins 清单
│   ├── .codex-plugin/plugin.json        # Codex 兼容清单
│   ├── skills/tech-comm/                # 主 Skill 与按需 references
│   └── assets/                          # 插件图标
├── .agents/plugins/marketplace.json     # 仓库级插件市场
├── .codex/config.toml                   # 仅在本项目启用该插件
├── core/                                # 可合并进全局/项目 AGENTS.md 的片段
├── evals/                               # 回归任务、评分规则和门槛
├── scripts/                             # 校验、改写保真检查、全局/项目安装
├── tests/                               # 标准库 unittest
└── docs/                                # 架构、接入、任务拆分
```

### Codex 社区插件的通用做法

一个 Codex 插件通常把“可分发能力”和“仓库工程材料”分开：

- 插件根目录放 `plugin.json`，声明名称、版本、作者和界面元数据；
- `skills/` 放一个或多个带 `SKILL.md` 的可复用工作流；
- 需要外部服务时，再放 MCP 配置和认证信息；
- 图标、截图等资源放在 `assets/`；
- 用 marketplace JSON 把插件目录暴露给 Codex 的 Plugins Directory；
- 项目通过 `.codex/config.toml` 控制插件是否启用。

因此本仓库不再把整个仓库根目录直接当成插件源，而是把插件收进 `plugins/engineering-communication/`。仓库级 marketplace 的 `source.path` 指向这个目录：

```json
{
  "name": "agent-quality-kit",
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

`source.path` 必须相对 marketplace 根目录、以 `./` 开头，并留在仓库内部。

## 快速开始

### 0. 获取仓库

```bash
git clone https://github.com/Gordon-Gan-Jiang/agent-quality-kit.git
cd agent-quality-kit
```

### 1. 校验仓库

```bash
bash scripts/check.sh
```

如需同时运行 `agnix`：

```bash
CHECK_AGNIX=1 bash scripts/check.sh
```

### 2A. 项目级安装（推荐，线路 B）

项目级安装会把 Skill、项目规则和安装状态写入目标工程，适合团队仓库和需要固定版本的项目：

```bash
python3 scripts/manage_project.py init --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

它会写入：

```text
target-project/
├── .agents/skills/tech-comm/
├── AGENTS.md
└── .agent-quality-kit/install.json
```

`AGENTS.md` 使用独立的受管理块，块内同时包含全局通信底线和项目适配规则；不会覆盖已有用户内容，也不会和 specflow 的标记块冲突。`install.json` 记录版本、托管文件哈希和同步时间。

升级：

```bash
git pull
python3 scripts/manage_project.py sync --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

> **v0.2.0 迁移说明**：显式 Skill 名称由 `technical-communication` 改为 `tech-comm`。旧版项目先运行 `sync` dry-run，确认会把 `.agents/skills/technical-communication/` 迁移到 `.agents/skills/tech-comm/`；旧文件被本地修改时会拒绝迁移，需确认后使用 `--force` 备份覆盖。

`init`、`sync` 和 `uninstall` 默认是 dry-run，只有显式传入 `--apply` 才修改文件。`sync` 发现本地修改和上游修改冲突时会拒绝覆盖；确认后才使用 `--force`，并自动备份原文件。

卸载：

```bash
python3 scripts/manage_project.py uninstall --project /path/to/project --apply
```

只删除本项目安装器管理的文件和管理块，保留用户文件及其他工具的受管理内容。

### 2B. 通过 Codex 插件目录安装（可选）

把本仓库放在 Codex 中打开并信任项目。仓库内的 `.agents/plugins/marketplace.json` 会让 Codex 识别它为一个 repo marketplace。

1. 重启 ChatGPT desktop app，使 marketplace 变更生效；
2. 打开 **Plugins Directory**；
3. 选择 **Agent Quality Kit**；
4. 安装 **Engineering Communication**；
5. 在目标项目的 `.codex/config.toml` 中加入：

```toml
[plugins."engineering-communication@agent-quality-kit"]
enabled = true
```

Codex 只会为受信任的项目加载项目级 `.codex/config.toml`。`enabled = false` 会在保留插件文件的同时关闭该项目中的启用状态。

如果桌面端没有自动显示 marketplace，可以先用 CLI 注册本地或远端来源：

```bash
# 本地仓库
codex plugin marketplace add /absolute/path/to/agent-quality-kit

# GitHub 仓库，建议固定 tag
codex plugin marketplace add Gordon-Gan-Jiang/agent-quality-kit --ref v0.2.0

codex plugin marketplace list
codex plugin list
```

安装后的插件会被缓存；修改插件目录后，重启桌面端以加载新文件。

#### 把插件放进目标项目

如果目标项目需要自包含，复制最小插件包和 marketplace 文件即可：

```text
target-project/
├── .agents/plugins/marketplace.json
├── .codex/config.toml
└── plugins/engineering-communication/
```

目标项目的 `.agents/plugins/marketplace.json` 仍使用 `source.path = "./plugins/engineering-communication"`，`.codex/config.toml` 使用上面的启用配置。

> 插件安装的是 `tech-comm` Skill；它不会自动把 `core/AGENTS.fragment.md` 写进全局 `AGENTS.md`。需要常驻沟通规则时，继续使用下一节的脚本安装，或把 `core/project-AGENTS.fragment.md` 合并到项目规则中。

### 2C. 使用脚本安装（全局 Skill + 全局规则）

先预览：

```bash
python3 scripts/install.py --print
```

应用：

```bash
python3 scripts/install.py --apply
```

安装脚本会把全局规则写入受管理的标记块，并把 Skill 链接到 `${CODEX_HOME:-~/.codex}/skills/`。已存在的 Skill 目录会先备份。

如果只想安装 Skill，不修改全局 `AGENTS.md`：

```bash
python3 scripts/install.py --apply --no-agents
```

### 3. 使用

复杂任务显式调用：

```text
使用 $tech-comm 分析这个故障，区分事实、假设和验证步骤。
```

简单问题不应该加载 Skill。复杂解释、排障、方案比较、设计评审和交付说明才使用。

## 评测

`evals/cases/core.jsonl` 是可移植的任务集，包含：

- 简单问答；
- 仓库代码解释；
- 排障；
- 方案设计；
- 交付说明；
- 证据冲突；
- 数据缺失和解析失败；
- 改写保真；
- Skill 误触发检查。

先跑基线，再比较：

| 组 | 配置 |
|---|---|
| A | 当前基线 |
| B | 只加全局规则 |
| C | 全局规则 + 主 Skill |
| D | 全局规则 + 多个 Skill |

评测原则见 [evals/rubrics.md](evals/rubrics.md)，门槛见 [evals/thresholds.toml](evals/thresholds.toml)。

哪些能力已有自动化测试、哪些仍需要模型评测，见 [docs/testing.md](docs/testing.md)。

## 当前状态

MVP 已完成：

- 全局规则片段；
- 项目规则片段；
- 主 Skill；
- 四种任务模式 + chat 渲染 references；
- 改写保真检查；
- 配置与仓库校验；
- 项目级 `init / sync / doctor / uninstall` 生命周期；
- 全局安装脚本；
- 20 个评测用例；
- 可移植与兼容插件清单；
- 仓库级 marketplace 与项目级启用配置；
- 本地和 GitHub Actions 质量闸门；
- 标准库单元测试。

尚需模型调用才能完成的阶段：

- Caliper 的 Skill 激活率与 ablation；
- skillfit 的新旧 Skill 版本比较；
- 真实任务的 3～5 次重复运行；
- 专项 `zh-doc`、`text-polish` 和中文 linter 的增益评测。

完整拆分见 [docs/tasks.md](docs/tasks.md)，架构见 [docs/architecture.md](docs/architecture.md)，接入步骤见 [docs/adoption.md](docs/adoption.md)。
