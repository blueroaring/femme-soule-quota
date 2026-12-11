# 梵·醺儿 · 万魔殿酒单

| 独立插件 | 下载 | 给 AI 的安装教程 |
| --- | --- | --- |
| Codex | [FemmeSoule-Codex.zip](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Codex.zip) | [安装 Codex 插件](docs/Codex.md) |
| Antigravity IDE | [FemmeSoule-Antigravity.vsix](https://github.com/blueroaring/femme-soule-quota/releases/latest/download/FemmeSoule-Antigravity.vsix) | [安装 Antigravity 扩展](docs/Antigravity.md) |

把仓库地址发给 AI，并告诉它「按 README 安装 Codex 插件」或「按 README 安装 Antigravity 插件」。两份教程各自提供 Windows 和 macOS 命令、依赖、验证步骤与卸载方式。两个插件可以同时安装，分别读取各自宿主的额度。

<img src="docs/widget.png" width="260" alt="梵·醺儿与额度思考气泡；图内额度为示例">

梵·醺儿出现在前台宿主窗口右下角。点击会从三组已剪辑的原声与动作中挑一组，并展开白色额度气泡。连续点击会换动作，播完回到待机。每屏最多三行，滚轮翻看，右键切换静音。切到别的软件或最小化时角色隐去。

两个插件各自加载一个本机透明窗口，跟随对应宿主的位置和可见性。项目使用宿主公开的插件安装机制和本机窗口 API。源码采用 [MIT](LICENSE)，角色与录音的出处及剪辑范围见[素材说明](MEDIA-NOTICE.md)。

开发时使用 Python 3.12，运行 `python -m pip install -r requirements.txt`、`python -m unittest discover -s tests -v`、`python build_app.py`。两个发布包生成在 dist 目录。
