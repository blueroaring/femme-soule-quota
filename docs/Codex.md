# 梵·醺儿 · Codex 插件安装

目标为 Codex 时只安装此 ZIP。Windows/macOS 需要 Python 3.11 或更新版本（推荐 3.12）及已安装的 Codex 桌面应用。首次安装需要联网下载 Qt 等依赖。安装目录固定在用户应用数据目录，安装后可删除下载的 ZIP 和解压目录。

Windows PowerShell，在可写目录执行

```powershell
Invoke-WebRequest https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Codex.zip -OutFile FemmeSoule-Codex.zip
Expand-Archive -LiteralPath FemmeSoule-Codex.zip -DestinationPath FemmeSoule-Codex -Force
py -3.12 ./FemmeSoule-Codex/install.py
```

macOS 终端

```sh
curl -fL https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Codex.zip -o FemmeSoule-Codex.zip
unzip -oq FemmeSoule-Codex.zip -d FemmeSoule-Codex
python3.12 FemmeSoule-Codex/install.py
```

若只有其他兼容版本，请把命令中的 Python 换成对应解释器。安装脚本注册本地 Codex marketplace 及 femme-soule-codex 插件并启动角色。回到前台 Codex 主窗口，右下角应有梵·醺儿。单击举杯查看余额，再点酒杯切换台词、动作与语音，切到别的应用后角色隐去。后续 Codex 加载 MCP 服务时自动启动；如果新安装的插件尚未加载，可打开新聊天或重启 Codex。用 `codex plugin list` 核对插件名。

额度来自默认 Codex 账户的滚动窗口、点数或消费上限。若当前供应商是 APINebula，读取令牌的配额。不限量令牌显示「不限量」。此版本没有活动对话的上下文计数。

卸载时在解压目录用同一个 Python 执行 `install.py --uninstall`。

按住角色或酒杯拖动；点击喇叭立即静音；右键打开挂件设置，可改大小、音量、停留时间、台词与素材。
