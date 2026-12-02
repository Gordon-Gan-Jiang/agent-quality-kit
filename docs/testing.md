# Capability testing matrix

这个仓库区分四类验证，不用“有单元测试”代替“真实效果已验证”：

- **静态校验**：目录、清单、frontmatter、引用和评测用例格式；
- **单元测试**：合并逻辑、安装逻辑、保真检查等纯函数；
- **集成验证**：在临时 `CODEX_HOME` 中执行完整安装；
- **模型评测**：真实 Skill 激活、回答质量和 chat 渲染效果。

## 当前覆盖

| 能力 | 验证层级 | 测试或命令 | 状态 |
|---|---|---|---|
| 全局规则安装 | 集成 | `tests/test_install.py` + 临时目录完整安装 | 已覆盖 |
| 受管理块合并与替换 | 单元 | `test_managed_block_preserves_user_content`、`test_managed_block_is_replaced_not_duplicated` | 已覆盖 |
| `--print` 不修改配置 | 单元 | `test_print_mode_does_not_modify_target` | 已覆盖 |
| 只安装 Skill | 单元 + 集成 | `test_apply_can_install_only_the_skill` | 已覆盖 |
| 完整安装写入 `AGENTS.md` | 单元 + 集成 | `test_apply_installs_managed_block_with_existing_user_content` | 已覆盖 |
| 已有 Skill 自动备份 | 单元 | `test_existing_skill_is_backed_up_before_replacement` | 已覆盖 |
| Skill frontmatter 与名称 | 静态 | `scripts/validate_kit.py`、`quick_validate.py` | 已覆盖 |
| Skill references 路由 | 静态 | `validate_kit.py` 检查链接文件存在 | 已覆盖 |
| 插件清单和图标字段 | 静态 | `validate_kit.py`、`agnix` | 已覆盖 |
| repo marketplace 结构与路径 | 静态 + 单元 | `validate_kit.py`、marketplace 单元测试 | 已覆盖 |
| 项目级插件启用配置 | 静态 + 单元 | `.codex/config.toml` 校验 | 已覆盖 |
| 项目级 Skill + `AGENTS.md` 安装 | 单元 + 集成 | `tests/test_manage_project.py` | 已覆盖 |
| 项目级 dry-run 与幂等 `init` | 单元 | `test_init_dry_run_does_not_modify_project`、`test_init_is_idempotent` | 已覆盖 |
| `AGENTS.md` 独立受管理块 | 单元 | 项目安装器测试、specflow 块共存测试 | 已覆盖 |
| 升级 / 本地修改 / 冲突检测 | 单元 | `test_sync_updates_changed_source_file_and_version`、冲突测试 | 已覆盖 |
| 冲突备份与 `--force` | 单元 | sync / uninstall 备份测试 | 已覆盖 |
| 项目资产卸载 | 单元 | uninstall 保留用户内容测试 | 已覆盖 |
| 安装清单路径安全 | 单元 | `test_manifest_rejects_path_escape` | 已覆盖 |
| 包、插件与项目版本一致性 | 静态 + 单元 | `validate_kit.py` | 已覆盖 |
| Codex CLI 插件安装 | 集成 | 临时 `CODEX_HOME` 中 `codex plugin marketplace add` + `codex plugin add` | 本地已验证 |
| 评测用例重复 ID | 单元 | `test_eval_cases_have_unique_ids` | 已覆盖 |
| 必需评测类别 | 单元 | `test_required_eval_categories_are_enforced` | 已覆盖 |
| 插件短描述长度 | 单元 | `test_short_description_limit_is_enforced` | 已覆盖 |
| 改写缺失数字/标识符 | 单元 | `test_detects_missing_number`、`test_detects_identifier_mutation` | 已覆盖 |
| 改写新增 token | 单元 | `test_strict_mode_rejects_added_tokens` | 已覆盖 |
| 改写遗漏否定词 | 单元 | `test_strict_mode_detects_missing_negation` | 已覆盖 |
| chat 关键内容高亮规则 | 静态 + 案例定义 | `core/AGENTS.fragment.md`、`references/chat-rendering.md`、`chat-key-highlight` | 规则已定义，模型效果未验证 |
| Skill 是否被正确加载 | 模型评测 | 尚未运行 Caliper 或 skillfit | 未验证 |
| 回答结构评分 | 模型评测 | `evals/rubrics.md` | 评分标准已定义，尚未跑基线 |
| 误触发率 | 模型评测 | `trigger-negative-weather` 等案例 | 用例已定义，尚未跑模型 |
| 跨两个以上真实项目接入 | 集成 | 尚未执行 | 未验证 |

## 当前可以说与不能说

可以说：

- 安装脚本、合并逻辑、保真检查和静态结构已经自动化验证；
- 临时目录中的项目级安装、同步、冲突备份和卸载可以工作；
- Skill 元数据和插件清单可以稳定解析；
- chat 高亮规则已经成为可复用的能力约束。

不能说：

- 不能说所有模型回答质量已经提升；
- 不能说 Skill 激活率已经达到 80%；
- 不能说误触发率已经低于 10%；
- 不能说 chat 高亮在所有模型和界面上都已正确渲染。

## 一键验证

```bash
bash scripts/check.sh
CHECK_AGNIX=1 bash scripts/check.sh
```

## 下一步验证

1. 用 `evals/cases/core.jsonl` 跑当前配置基线；
2. 记录 Skill 是否加载、token、延迟和硬失败；
3. 比较全局规则、单 Skill、多 Skill 三组；
4. 人工或模型评审 chat 渲染是否做到“少量加粗、技术 token 用行内代码、比较用表格”；
5. 通过准入门槛后再接入真实 `~/.codex`。
