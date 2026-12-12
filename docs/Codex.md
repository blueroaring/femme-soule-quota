# 梵·醺儿 · Codex 插件安装

本作品为《酒鬼女神的酒诡》的非官方、非营利二次创作。原作相关权利归 Alliance Arts 或相应权利人所有。©Alliance Arts Inc. [完整声明、联系及下架方式](https://github.com/blueroaring/femme-soule-quota/blob/main/FAN-WORK-NOTICE.md)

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

额度来自默认 Codex 账户的滚动窗口、点数或消费上限。若当前供应商是 APINebula，读取令牌的配额。不限量令牌显示「不限量」。

卸载时在解压目录用同一个 Python 执行 `install.py --uninstall`。

本机最近活动的 Codex Desktop 主会话提供上下文读数。插件在本地读取会话用量和压缩事件。多个窗口同时使用时，酒单采用最近活动会话的读数。

右键角色打开设置，拖动滑杆后点「完成」保存。「上下文联动」控制酒意、状态标签与自动动作。「报账」展开酒单，「归位」恢复右下角位置。单击小喇叭可随时静音。

点「隐藏挂件」可暂时收起角色。要恢复，在 Windows 通知区域或 macOS 菜单栏打开梵·醺儿图标，点「显示挂件 · Codex」，再回到 Codex 窗口。
