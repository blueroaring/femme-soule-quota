# 梵·醺儿 · 万魔殿酒单

| 独立插件 | 下载 | 给 AI 的安装教程 |
| --- | --- | --- |
| Codex | [FemmeSoule-Codex.zip](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Codex.zip) | [安装 Codex 插件](docs/Codex.md) |
| Antigravity IDE | [FemmeSoule-Antigravity.vsix](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix) | [安装 Antigravity 扩展](docs/Antigravity.md) |

把仓库地址发给 AI，并告诉它「按 README 安装 Codex 插件」或「按 README 安装 Antigravity 插件」。两份教程各自提供 Windows 和 macOS 命令、依赖、验证步骤与卸载方式。两个插件可以同时安装，分别读取各自宿主的额度。

<img src="docs/widget.png" width="260" alt="梵·醺儿与樱桃酒杯；图内额度为示例">

酒单采用思源宋体风格的 Noto Serif SC 与 Noto Sans SC 授权字形，长模型名、额度明细与台词按字宽自动换行，卡片随内容增高。

首次点角色举杯查看额度；随后点酒杯或角色，逐句显示中文台词，并播放对应的日语原声和动作。内置九组，默认每轮随机抽取，动作、字幕与对应原声一起播放。每轮抽完才会重复，前后两轮的交界也会避开连抽同一组。播到最后再点一次收杯。滚轮可随时翻看额度。点击角色旁的小喇叭立即静音，再点恢复。

酒单收起、宿主在前台时，连续待机约 90–240 秒，梵·醺儿偶尔会变成 Q 版，探头左右走一小段，或在原地压扁再弹起。点住即可打断，设置中可关闭。

按住角色或酒杯拖动，松开后记住在当前宿主中的相对位置。右键可以归位、刷新额度或打开「挂件设置与台词」。设置支持大小、音量、酒杯停留时间（0 为保持展开）、打乱顺序，还可以新增、删除、排序、试听台词，替换本地 GIF 和 WAV。点击保存后生效。两款插件分别保存设置。

两个插件各自加载一个本机透明窗口，跟随对应宿主的位置和可见性。项目使用宿主公开的插件安装机制和本机窗口 API。源码采用 [MIT](LICENSE)，角色与录音的出处及剪辑范围见[素材说明](MEDIA-NOTICE.md)。

开发时使用 Python 3.12，运行 `python -m pip install -r requirements.txt`、`python -m unittest discover -s tests -v`、`python build_app.py`。两个发布包生成在 dist 目录。
