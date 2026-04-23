# Style Extraction Suite

一个面向图像创作工作流的多 CLI 技能仓库。

GitHub:

- [LIUYUREN/style-extraction-suite](https://github.com/LIUYUREN/style-extraction-suite)

当前支持：

- Codex
  - `skills`
  - `plugin`
  - `marketplace` 本地条目
- Claude Code
  - `skills`
- WorkBuddy
  - `skills`
  - GitHub 版本检查
  - GitHub 一键升级

当前不假设所有 CLI 都支持同一套插件市场能力。

## 仓库结构

```text
fengge-tiqu/
img/
media-style-archive/
tu/
plugins/style-extraction-suite/
.agents/plugins/marketplace.json
scripts/install.py
scripts/install_codex.sh
scripts/install_claude.sh
scripts/install_workbuddy.sh
scripts/check_update.py
scripts/check_update_workbuddy.sh
scripts/upgrade_workbuddy.sh
VERSION
```

## 安装

### Codex

```bash
python3 scripts/install.py install --target codex --repo <owner>/<repo>
```

或：

```bash
./scripts/install_codex.sh
```

默认会：

- 安装 skills 到 `~/.codex-home/skills/`
- 安装 plugin 到 `~/plugins/style-extraction-suite`
- 创建或更新 `~/.agents/plugins/marketplace.json`

### Claude Code

```bash
python3 scripts/install.py install --target claude --repo <owner>/<repo>
```

或：

```bash
./scripts/install_claude.sh
```

默认会把 skills 安装到：

- `~/.claude/skills/`

### WorkBuddy

```bash
python3 scripts/install.py install --target workbuddy --repo <owner>/<repo>
```

或：

```bash
./scripts/install_workbuddy.sh
```

默认会把 skills 安装到：

- `~/.workbuddy/skills/`
- 安装支持包到 `~/.workbuddy/style-extraction-suite/`

当前实现走 WorkBuddy 已验证的本地 skills 目录，不碰它自己的 marketplace 或 plugins 体系。

## 更新检查

本仓库不依赖宿主 CLI 的原生升级弹窗，而是自己做 GitHub 版本检查与升级。

### WorkBuddy 检查新版本

```bash
python3 scripts/check_update.py status --target workbuddy
```

或：

```bash
./scripts/check_update_workbuddy.sh --repo <owner>/<repo>
```

安装时如果已经传过 `--repo`，后续检查可以不再重复传。

### WorkBuddy 升级

```bash
python3 ~/.workbuddy/style-extraction-suite/scripts/install.py upgrade --target workbuddy
```

如果尚未安装支持包，也可以在仓库里执行：

```bash
python3 scripts/install.py upgrade --target workbuddy --repo <owner>/<repo>
```

升级会从 GitHub 最新 release/tag 下载源码压缩包，覆盖本地 `~/.workbuddy/skills/` 和 `~/.workbuddy/style-extraction-suite/`。

### 每日一次提醒

```bash
python3 ~/.workbuddy/style-extraction-suite/scripts/check_update.py maybe-notify --target workbuddy
```

它默认 24 小时内最多提醒一次，适合挂到 skill 入口或启动自检里。

## GitHub 公开仓库建议

如果准备公开：

1. 保持 `VERSION` 与 `plugins/style-extraction-suite/.codex-plugin/plugin.json` 一致。
2. 配置好插件 manifest 里的 `homepage` / `repository` / `author.url`。
3. 用 tag 或 release 发布版本。
4. 让用户通过 `scripts/install.py` 安装，而不是手动复制目录。
5. 安装时尽量传 `--repo <owner>/<repo>`，否则后续更新检查无法自动推断 GitHub 来源。

## 边界

- Codex 的 plugin / marketplace 是明确支持的本地机制。
- Claude Code 这边当前采用稳定的 `~/.claude/skills/` 安装路径，不强行伪造 plugin marketplace 集成。
- WorkBuddy 当前采用稳定的 `~/.workbuddy/skills/` 安装路径，不强行写入它的 `skills-marketplace` 或 `plugins` 目录。
- WorkBuddy 的主动升级走仓库自带的 GitHub 检查与升级链路，不依赖宿主提供官方技能市场升级入口。
