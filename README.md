# 梵·醺儿 · 万魔殿酒单

本作品为《酒鬼女神的酒诡》的非官方、非营利二次创作。原作相关权利归 Alliance Arts 或相应权利人所有。©Alliance Arts Inc. [完整声明、联系及下架方式](https://github.com/blueroaring/femme-soule-quota/blob/main/FAN-WORK-NOTICE.md)

| 独立插件 | 下载 | 给 AI 的安装教程 |
| --- | --- | --- |
| Codex | [FemmeSoule-Codex.zip](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Codex.zip) | [安装 Codex 插件](docs/Codex.md) |
| Antigravity IDE | [FemmeSoule-Antigravity.vsix](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix) | [安装 Antigravity 扩展](docs/Antigravity.md) |

把仓库地址发给 AI，并告诉它「按 README 安装 Codex 插件」或「按 README 安装 Antigravity 插件」。两份教程各自提供 Windows 和 macOS 命令、依赖、验证步骤与卸载方式。两个插件可以同时安装，分别读取各自宿主的额度。

<img src="docs/widget.png" width="260" alt="梵·醺儿与樱桃酒杯；图内额度为示例">

酒单采用思源宋体风格的 Noto Serif SC 与 Noto Sans SC 授权字形，长模型名、额度明细与台词按字宽自动换行，卡片随内容增高。

首次点角色举杯查看额度；随后点酒杯或角色，逐句显示中文台词，并播放对应的日语原声和动作。内置九组，默认每轮随机抽取，动作、字幕与对应原声一起播放。每轮抽完才会重复，前后两轮的交界也会避开连抽同一组。播到最后再点一次收杯。滚轮可随时翻看额度。点击角色旁的小喇叭立即静音，再点恢复。

酒单收起、宿主在前台时，连续待机约 90–240 秒，梵·醺儿偶尔会变成 Q 版，探头左右走一小段，或在原地压扁再弹起。点住即可打断，设置中可关闭。

按住角色或酒杯拖动，松开后会记住位置。右键角色直接打开酒吧设置，调整挂件和气泡大小、透明度、音量、边缘吸附距离与镜像。点击「完成」保存，「归位」保存并回到右下角，「报账」保存并打开额度酒单。Esc 放弃本次编辑。「碰杯台词与素材」可以编辑、排序、试听和替换本机 GIF/WAV。两个插件分别保存设置。

右键设置中点「隐藏挂件」可暂时收起角色。需要恢复时，在 Windows 通知区域或 macOS 菜单栏打开对应宿主的梵·醺儿图标，选择「显示挂件」，再回到宿主窗口。

<img src="docs/settings.png" width="326" alt="右键设置面板，包含大小、透明度、气泡、吸附、音量、静音与镜像">

打开「上下文联动」后，酒单末行会显示最近活动主会话的上下文占用。酒意随占用从清醒变为微醺、上头、烂醉、满杯，分界为 15%、30%、60%、80%。角色空闲时会用现有动作和短标签回应变化。Codex 记录压缩后显示「上下文已压缩」，Antigravity 根据检查点和裁剪原因显示对应状态。自动反应无配音，手动碰杯优先。切回应用或切换到另一个最近活动会话时只读取当前状态。上下文占用和账户剩余额度分开显示。

两个插件各自加载一个本机透明窗口，跟随对应宿主的位置和可见性。项目使用宿主公开的插件安装机制和本机窗口 API。源码采用 [MIT](LICENSE)，角色画面与录音的出处见[素材说明](MEDIA-NOTICE.md)。

开发时使用 Python 3.12，运行 `python -m pip install -r requirements.txt`、`python -m unittest discover -s tests -v`、`python build_app.py`。两个发布包生成在 dist 目录。
