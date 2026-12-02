# Adoption

## 1. Install

先预览：

```bash
python3 scripts/install.py --print
```

`--print` 与默认 dry-run 等价，不会创建目录、文件或符号链接。

应用：

```bash
python3 scripts/install.py --apply
```

安装后的布局：

```text
${CODEX_HOME:-~/.codex}/AGENTS.md
${CODEX_HOME:-~/.codex}/skills/technical-communication -> <repo>/skills/technical-communication
```

全局规则使用受管理标记块：

```markdown
<!-- BEGIN agent-quality-kit -->
...
<!-- END agent-quality-kit -->
```

重复执行安装会替换该块，不会覆盖标记块之外的内容。已有同名 Skill 会先重命名为带时间戳的备份。

## 2. Add project rules

把 `core/project-AGENTS.fragment.md` 合并到目标项目的 `AGENTS.md`。项目规则应保留自己的：

- 常用命令；
- 架构边界；
- 数据契约；
- 验收标准；
- 已知坑。

不要把项目的 9k 行事实文档复制到全局规则。

## 3. Validate

```bash
python3 scripts/validate_kit.py
python3 -m unittest discover -s tests -v
```

如果安装了 `agnix`，建议再运行：

```bash
agnix .
```

## 4. Baseline first

在启用 Skill 前，先记录 15 个真实任务的当前输出、token、延迟和人工评分。不要在没有基线的情况下只凭主观感觉判断“变好了”。

## 5. A/B evaluation

建议至少四组：

```text
A: 当前基线
B: 只加全局规则
C: 全局规则 + technical-communication
D: 全局规则 + 多个 Skill
```

每个任务至少 3 次。复杂任务和存在明显方差的类别跑 5 次。

## 6. Version pinning

跨项目使用时，不要直接依赖浮动分支。给能力包打 tag：

```bash
git tag v0.1.1
```

项目在自己的接入文档或工具配置中记录版本。升级前重新跑评测和 `validate_kit.py`。

## 7. Optional next steps

只有满足以下条件才增加专项 Skill：

- 有明确的、与主 Skill 不重叠的触发描述；
- 有至少 3 个真实评测案例；
- 显式调用时质量有明显提升；
- 自动触发不会污染简单问答；
- 成本和延迟可接受。
