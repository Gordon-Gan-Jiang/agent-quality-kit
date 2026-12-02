# Task breakdown

## 1. 目标与边界

目标是把“让 Codex 说得更清楚”拆成一个可复用的独立能力包，而不是继续往单个项目里堆提示词。职责边界如下：

- 全局规则负责常驻的沟通底线；
- 项目 `AGENTS.md` 负责业务事实和架构约束；
- 主 Skill 负责复杂技术回答的组织方式；
- 脚本负责可确定性的保真和结构校验；
- 评测负责证明能力是否真的有增益。

当前版本：`v0.1.3`。

## 2. 任务依赖

```text
T0 真实基线
    ↓
T1 仓库与 MVP ──→ T2 确定性检查 ──→ T3 CI 质量闸门
    ↓                                   ↓
T4 Skill 激活率 / 误触发评测 ───────→ T5 A/B 与版本准入
                                            ↓
                                      T6 跨项目分发
                                            ↓
                                      T7 可选专项包
```

## 3. 任务清单

| ID | 优先级 | 状态 | 交付物 | 验收标准 | 依赖 |
|---|---|---|---|---|---|
| T0 | P0 | 待开始 | 15～20 个真实任务及当前输出基线 | 每个任务记录输出、token、延迟、硬失败和期望模式 | 无 |
| T1 | P0 | 已完成 | 独立仓库、全局规则、项目规则、主 Skill、references、安装脚本 | 仓库可独立运行；Skill 元数据有效；临时目录安装成功 | 无 |
| T2 | P0 | 已完成 | `validate_kit.py`、`check_preservation.py`、标准库测试 | 结构、清单、评测类别和关键技术 token 可确定性校验 | T1 |
| T3 | P1 | 本地已完成 | `scripts/check.sh`、GitHub Actions、`agnix` 配置 | 本地一条命令通过；首次推送后确认 Actions 实际通过 | T2 |
| T4 | P0 | 待开始 | Caliper 运行结果、激活率、误触发率 | 简单问答不加载主 Skill；复杂任务触发精确率达到 80% | T1、T3 |
| T5 | P0 | 待开始 | A/B/ablation 报告和准入结论 | 硬失败为 0；结构评分至少提升 10%；无质量收益的 token 增长被拒绝 | T0、T4 |
| T6 | P1 | 进行中 | 带 tag 的版本、repo marketplace、项目级安装器、接入说明、回滚方式 | 两个以上项目可固定版本接入；升级可回滚 | T5 |
| T7 | P2 | 待开始 | `zh-doc`、`text-polish`、`stc-check` 中经证明有增益的专项包 | 每个包有独立触发描述、至少 3 个案例、显式调用策略 | T5 |

## 4. 已完成 MVP 的具体内容

- [x] 建立独立仓库和 MIT License；
- [x] 抽离薄全局沟通规则；
- [x] 抽离项目规则片段；
- [x] 建立 `technical-communication` 主 Skill；
- [x] 建立 explanation / diagnosis / design / delivery / chat rendering references；
- [x] 建立改写保真检查；
- [x] 建立仓库结构、插件清单和评测用例校验；
- [x] 建立安全安装脚本和 `--print` 预览模式；
- [x] 建立 20 个评测用例；
- [x] 建立可移植 `plugin.json` 与 Codex 兼容清单；
- [x] 建立 `plugins/engineering-communication/` 标准插件目录；
- [x] 建立 repo marketplace 与项目级 `.codex/config.toml` 启用配置；
- [x] 建立项目级 `init / sync / doctor / uninstall` 生命周期和安装清单；
- [x] 建立 `AGENTS.md` 独立受管理块、SHA-256 漂移检测、冲突备份和 dry-run；
- [x] 建立本地和 CI 质量闸门；
- [x] 建立标准库单元测试。

## 5. 下一阶段执行顺序

### T4：先测触发，再测质量

1. 用 `evals/cases/core.jsonl` 跑基线；
2. 记录每个用例是否加载 `technical-communication`；
3. 先修复误触发和漏触发，再比较回答质量；
4. 每次运行保留模型、版本、配置、token 和延迟。

### T5：按四组配置做 A/B

| 组 | 配置 |
|---|---|
| A | 当前基线 |
| B | 只加全局规则 |
| C | 全局规则 + `technical-communication` |
| D | 全局规则 + 多个 Skill |

每个任务至少运行 3 次；复杂任务和方差大的类别运行 5 次。任何硬失败都不允许用平均分抵消。

### T6：接入真实项目

Codex 页面路径：

1. 在 Codex 中打开本仓库并信任项目；
2. 重启 ChatGPT desktop app；
3. 在 Plugins Directory 的 **Agent Quality Kit** 来源中安装 **Engineering Communication**；
4. 在目标项目 `.codex/config.toml` 中启用 `engineering-communication@agent-quality-kit`。

项目资产路径（线路 B）：

```bash
python3 scripts/manage_project.py init --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

升级时：

```bash
git pull
python3 scripts/manage_project.py sync --project /path/to/project
python3 scripts/manage_project.py sync --project /path/to/project --apply
python3 scripts/manage_project.py doctor --project /path/to/project
```

CLI 验证路径：

```bash
codex plugin marketplace add /absolute/path/to/agent-quality-kit
codex plugin marketplace list
codex plugin list
codex plugin add engineering-communication@agent-quality-kit
```

手工全局安装路径仍然保留：

```bash
python3 scripts/install.py --print
python3 scripts/install.py --apply --no-agents
python3 scripts/install.py --apply
```

建议先只安装 Skill，再单独评估全局 `AGENTS.md` 的影响。插件安装与全局规则安装是两条路径，不要假设安装插件会自动写入全局 `AGENTS.md`。

## 6. 准入与回滚

### 准入

- 事实和约束硬失败为 0；
- 简单问题不出现模板化长文；
- 结构评分相对基线至少提升 10%；
- Skill 触发精确率达到 80% 以上；
- 无关任务误触发率低于 10%；
- 没有质量增益的 token 增长必须被拒绝。

### 回滚

- 全局规则：删除 `<!-- BEGIN agent-quality-kit -->` 到 `<!-- END agent-quality-kit -->` 的受管理块；
- Skill：删除 `${CODEX_HOME}/skills/technical-communication`，恢复安装脚本生成的 `.bak.<时间戳>`；
- 版本：项目固定已验收的 Git tag，不直接跟随浮动分支；
- 评测：保留失败样本和配置快照，回滚后重新跑同一组用例。
