# 梵·醺儿 · Antigravity 插件安装

本作品为《酒鬼女神的酒诡》的非官方、非营利二次创作。原作相关权利归 Alliance Arts 或相应权利人所有。©Alliance Arts Inc. [完整声明、联系及下架方式](https://github.com/blueroaring/femme-soule-quota/blob/main/FAN-WORK-NOTICE.md)

目标为 Antigravity 时只安装此 VSIX。需要支持 VSIX 的 Antigravity IDE，以及 Python 3.11 或更新版本（推荐 3.12）。扩展首次激活时在自己的存储目录安装依赖。请保持网络连接。

[下载 FemmeSoule-Antigravity.vsix](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix)。在 Antigravity IDE 的扩展视图打开「… → Install from VSIX…」，选择文件。也可以由 AI 执行以下命令。

Windows PowerShell

```powershell
Invoke-WebRequest https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix -OutFile FemmeSoule-Antigravity.vsix
& "$env:LOCALAPPDATA/Programs/Antigravity IDE/bin/antigravity-ide.cmd" --install-extension (Resolve-Path FemmeSoule-Antigravity.vsix).Path --force
```

macOS 终端

```sh
curl -fL https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix -o FemmeSoule-Antigravity.vsix
"/Applications/Antigravity IDE.app/Contents/Resources/app/bin/antigravity-ide" --install-extension "$PWD/FemmeSoule-Antigravity.vsix" --force
```

自定义安装路径可用该 IDE 自带的命令行代替上述路径。用同一命令行加 `--list-extensions --show-versions` 应能看到 `blueroaring.femme-soule-antigravity`。打开已登录的 IDE，等待首次依赖安装完成，点击右下角角色。若已打开的窗口尚未激活扩展，从命令面板执行「梵·醺儿：显示窗口挂件」。安装错误可在「输出 → 梵·醺儿」查看。支持本机 Windows 和 macOS；独立 Agent 客户端没有 VSIX 安装入口，需由 IDE 加载此扩展。

酒单显示服务端返回的共享额度池、模型百分比、点数和重置时间。滚轮翻看。要卸载，打开扩展视图找到「梵·醺儿 · Antigravity 酒单」，点击卸载并按提示重载窗口。

插件从本机 IDE 服务读取最近活动主会话的上下文估算、检查点及裁剪状态。多个窗口同时使用时，酒单采用最近活动会话的读数。

右键角色打开设置，拖动滑杆后点「完成」保存。「上下文联动」控制酒意、状态标签与自动动作。「报账」展开酒单，「归位」恢复右下角位置。单击小喇叭可随时静音。

点「隐藏挂件」可暂时收起角色。要恢复，在 Windows 通知区域或 macOS 菜单栏打开梵·醺儿图标，点「显示挂件 · Antigravity」，再回到 IDE 窗口。
