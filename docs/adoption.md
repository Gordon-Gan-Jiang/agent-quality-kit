# Adoption

## 1. Choose the installation path

| 目标 | 推荐方式 | 是否包含全局规则 |
|---|---|---|
| 在 Codex Plugins Directory 中安装、按项目启用 | repo marketplace | 否，只安装插件和 Skill |
| 在一个目标项目中自包含分发 | 复制插件包 + 项目 `.codex/config.toml` | 否，需另加项目 `AGENTS.md` |
| 给当前用户全局安装 Skill 和沟通规则 | `scripts/install.py` | 是 |

## 2. Codex 页面安装（repo marketplace）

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

### 2.1 Open the local repo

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
codex plugin marketplace add Gordon-Gan-Jiang/agent-quality-kit --ref v0.1.2
```

### 2.2 Enable it for one project

在目标项目的 `.codex/config.toml` 中写入：

```toml
[plugins."engineering-communication@agent-quality-kit"]
enabled = true
```

Codex 只加载受信任项目的项目级配置。设置 `enabled = false` 会关闭该项目中的启用状态，但不会删除已安装的插件文件。

插件安装的是 `technical-communication` Skill，不会自动修改全局 `AGENTS.md`。需要常驻沟通规则时，继续执行第 4 节，或把 `core/project-AGENTS.fragment.md` 合并到目标项目的 `AGENTS.md`。

## 3. Self-contained project distribution

如果不想让目标项目依赖本仓库的绝对路径，可以复制最小插件包：

```bash
mkdir -p target-project/.agents/plugins target-project/plugins target-project/.codex
cp -R plugins/engineering-communication target-project/plugins/
cp .agents/plugins/marketplace.json target-project/.agents/plugins/
mkdir -p target-project/.codex
cat > target-project/.codex/config.toml <<'TOML'
[plugins."engineering-communication@agent-quality-kit"]
enabled = true
TOML
```

目标项目最终至少包含：

```text
target-project/
├── .agents/plugins/marketplace.json
├── .codex/config.toml
└── plugins/engineering-communication/
    ├── plugin.json
    ├── .codex-plugin/plugin.json
    ├── assets/
    └── skills/technical-communication/
```

这与社区常见的 repo marketplace 做法一致：marketplace 负责发现和安装策略，项目配置负责启用范围，插件目录只包含可分发资源。

## 4. Global script installation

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
${CODEX_HOME:-~/.codex}/skills/technical-communication -> <repo>/plugins/engineering-communication/skills/technical-communication
```

全局规则使用受管理标记块：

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

## 5. Add project rules

把 `core/project-AGENTS.fragment.md` 合并到目标项目的 `AGENTS.md`。项目规则应保留自己的：

- 常用命令；
- 架构边界；
- 数据契约；
- 验收标准；
- 已知坑。

不要把项目的 9k 行事实文档复制到全局规则。

## 6. Validate

```bash
python3 scripts/validate_kit.py
python3 -m unittest discover -s tests -v
```

如果安装了 `agnix`，建议再运行：

```bash
agnix .
```

## 7. Baseline first

在启用 Skill 前，先记录 15 个真实任务的当前输出、token、延迟和人工评分。不要在没有基线的情况下只凭主观感觉判断“变好了”。

## 8. A/B evaluation

建议至少四组：

```text
A: 当前基线
B: 只加全局规则
C: 全局规则 + technical-communication
D: 全局规则 + 多个 Skill
```

每个任务至少 3 次。复杂任务和存在明显方差的类别跑 5 次。

## 9. Version pinning

跨项目使用时，不要直接依赖浮动分支。给能力包打 tag：

```bash
git tag v0.1.2
```

项目在自己的接入文档或工具配置中记录版本。升级前重新跑评测和 `validate_kit.py`。

## 10. Optional next steps

只有满足以下条件才增加专项 Skill：

- 有明确的、与主 Skill 不重叠的触发描述；
- 有至少 3 个真实评测案例；
- 显式调用时质量有明显提升；
- 自动触发不会污染简单问答；
- 成本和延迟可接受。
