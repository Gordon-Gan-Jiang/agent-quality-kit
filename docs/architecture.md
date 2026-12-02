# Architecture

## Problem

Codex 的输出质量问题通常不是单一问题：

1. 模型不知道项目事实；
2. 模型知道事实，但表达顺序不好；
3. 模型把推测写成结论；
4. 模型没有执行验证，却写得像验证过；
5. 模型在简单问题上过度扩写；
6. 多个 Skill 竞争同一个触发场景。

因此，单一写作 Skill 只能覆盖第 2 类问题。架构必须把其他问题交给项目上下文、工具、验证和评测。

## Layers

### L0: Task contract

由用户当前请求提供：目标、受众、交付物、范围、约束、是否允许执行操作。它是最高优先级的任务事实。

### L1: Global policy

`core/AGENTS.fragment.md` 只保留 8～10 条不可协商的沟通约束。它负责：

- 结论先行；
- 长度适配；
- 事实/推断分离；
- 不虚构验证；
- 复杂任务路由到 Skill。

它不负责项目命令、业务知识或长篇写作规范。

### L2: Project context

项目 `AGENTS.md` 负责：

- 架构边界；
- 常用命令；
- 数据契约；
- 验收标准；
- 已知的坑。

原则是“高价值规则 + 指向文档的索引”，不要把项目知识全量复制到全局上下文。

### L3: Routing

路由规则必须常驻，否则 Skill 可能根本不加载：

| 任务 | 行为 |
|---|---|
| 简单事实问答 | 直接回答，不加载 Skill |
| 复杂解释 | 加载 `$technical-communication` → `answer.md` |
| 故障分析 | 加载 `$technical-communication` → `diagnose.md` |
| 方案比较/设计评审 | 加载 `$technical-communication` → `design-review.md` |
| 代码交付 | 加载 `$technical-communication` → `delivery.md` |
| 长中文文档 | 显式调用未来 `zh-doc` |
| 纯润色 | 显式调用未来 `text-polish` |

### L4: Capability

`plugins/engineering-communication/skills/technical-communication/SKILL.md` 是唯一主 Skill。它只放共享约束和模式路由，具体检查清单放在 `references/`，按需读取。

这样做的原因是 Codex 默认只预加载 Skill 的 `name + description`，正文和 references 是按需加载的。

### L5: Deterministic verification

模型不能靠自觉完成的检查必须落到脚本：

- `validate_kit.py`：目录、frontmatter、插件清单、评测用例；
- `check_preservation.py`：数字、代码标识符、路径、命令和约束词是否被改写丢失；
- 项目自己的测试、lint、类型检查和质量闸门；
- 后续可接入 `agnix` 和受控中文 linter。

### L6: Evaluation and feedback

评测分三层：

1. 硬失败：虚构、误报验证、改变事实、混淆数据状态；
2. 质量：结构、机制解释、取舍、信息密度、自然度；
3. 效率：触发率、误触发率、token、延迟。

建议优先使用 Caliper 做 Skill 激活和 ablation，再用 skillfit 做版本比较。promptfoo 适合团队级模型矩阵和 CI；Langfuse 在真实任务量和团队协作达到一定规模后再接入。

## Distribution

可分发单元与评测工程分离：

```text
plugins/engineering-communication/   # 安装后实际加载的插件包
├── plugin.json                      # 可移植清单
├── .codex-plugin/plugin.json        # Codex 兼容清单
├── skills/                          # Skill 能力
└── assets/                          # UI 资源

.agents/plugins/marketplace.json     # 仓库级发现与安装策略
.codex/config.toml                   # 当前项目的启用范围
scripts/manage_project.py            # 项目资产生命周期安装器
```

Codex 社区插件的通用做法是让 marketplace 只负责“发现哪些插件”，让插件目录只包含运行所需内容，让项目配置负责“是否启用”。这样既支持桌面端 Plugins Directory，也避免把 `.git`、测试、评测和未跟踪文件复制进插件缓存。

repo marketplace 适合本地开发和团队分发，不等于公共 Plugins Directory 的上架发布。公共发布仍需走独立提交流程。

### Project asset lifecycle

插件缓存解决“Codex 能否发现能力”，项目安装器解决“工程是否固定并审查资产”。两者职责不同：

```text
agent-quality-kit checkout
        ↓
project init
        ↓
.agents/skills/technical-communication/
AGENTS.md managed block
.agent-quality-kit/install.json
        ↓
project sync
        ↓
doctor / conflict detection / backup / rollback
```

`install.json` 是项目的本地状态清单，不是全局缓存。它记录 kit 版本、托管文件哈希和 `AGENTS.md` 块哈希，使 `sync` 能区分上游更新、本地修改和真实冲突。项目安装器默认 dry-run，只有显式 `--apply` 才修改工程。

`AGENTS.md` 使用独立标记：

```text
<!-- BEGIN agent-quality-kit-project -->
...
<!-- END agent-quality-kit-project -->
```

这样不会覆盖用户规则，也不会和 specflow 等其他工具的受管理块互相删除。项目安装器与 Codex 插件安装器不是替代关系：

- 插件适合个人在 Codex 页面中发现和临时使用能力；
- 项目安装器适合团队工程、版本固定、代码审查和 CI 漂移检查；
- 避免同时依赖全局同名 Skill 与项目 Skill，以免版本和加载顺序不明确。

## Dependency direction

```text
project facts + user task
        ↓
global policy
        ↓
single skill / references
        ↓
deterministic checks
        ↓
evaluation
```

反方向依赖应当避免：

- Skill 不应该复制项目 `AGENTS.md`；
- 项目不应该依赖全局 Skill 里的业务事实；
- 评测用例不应该依赖某个特定模型的措辞；
- 校验脚本不应该调用模型才能判断结构合法性。

## Non-goals

- 不替代事实调查；
- 不替代测试；
- 不承诺减少模型幻觉；
- 不把所有回答都变成固定模板；
- 不在没有 A/B 证据时增加更多写作 Skill。
