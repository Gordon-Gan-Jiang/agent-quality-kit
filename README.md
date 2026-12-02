# Agent Quality Kit

[![Quality gates](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/blob/main/LICENSE)
[![Version](https://img.shields.io/badge/version-v0.1.1-2563EB.svg)](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/releases)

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

这不是一个“多装几个写作 Skill”的仓库。核心能力只有一个 `technical-communication` Skill，专项长文和润色能力应当在证明有增益后再增加。

## GitHub

- 仓库：[Gordon-Gan-Jiang/agent-quality-kit](https://github.com/Gordon-Gan-Jiang/agent-quality-kit)
- Issues：[问题反馈与需求](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/issues)
- Releases：[版本发布](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/releases)
- CI：[Quality Gates](https://github.com/Gordon-Gan-Jiang/agent-quality-kit/actions/workflows/ci.yml)
- 相关工程实践：[TradingAgents-AShare](https://github.com/Gordon-Gan-Jiang/TradingAgents-AShare)

## 仓库结构

```text
agent-quality-kit/
├── core/                         # 可直接合并进全局/项目 AGENTS.md 的片段
├── skills/technical-communication/
│   ├── SKILL.md                  # 主 Skill 入口
│   ├── agents/openai.yaml        # UI 元数据和调用策略
│   └── references/               # 按模式加载的详细指南
├── evals/                        # 回归任务、评分规则和门槛
├── scripts/                      # 校验、改写保真检查、安装
├── tests/                        # 标准库 unittest
├── docs/                         # 架构、接入、任务拆分
├── plugin.json                   # 可移植 Agent Plugins 清单
└── .codex-plugin/plugin.json     # Codex 兼容清单
```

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

### 2. 本地预览安装

```bash
python3 scripts/install.py --print
```

### 3. 应用安装

安装脚本会把全局规则写入受管理的标记块，并把 Skill 链接到 `${CODEX_HOME:-~/.codex}/skills/`。已存在的 Skill 目录会先备份。

```bash
python3 scripts/install.py --apply
```

如果只想安装 Skill，不修改全局 `AGENTS.md`：

```bash
python3 scripts/install.py --apply --no-agents
```

### 4. 使用

复杂任务显式调用：

```text
使用 $technical-communication 分析这个故障，区分事实、假设和验证步骤。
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
- 安装脚本；
- 20 个评测用例；
- 可移植与兼容插件清单；
- 本地和 GitHub Actions 质量闸门；
- 标准库单元测试。

尚需模型调用才能完成的阶段：

- Caliper 的 Skill 激活率与 ablation；
- skillfit 的新旧 Skill 版本比较；
- 真实任务的 3～5 次重复运行；
- 专项 `zh-doc`、`text-polish` 和中文 linter 的增益评测。

完整拆分见 [docs/tasks.md](docs/tasks.md)，架构见 [docs/architecture.md](docs/architecture.md)，接入步骤见 [docs/adoption.md](docs/adoption.md)。
