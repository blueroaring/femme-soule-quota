# 万魔殿酒单

梵·醺儿坐在桌面陪你看 Codex 和 Antigravity 的剩余额度。选一个窗口或模型，她手边的小酒杯就会跟着剩余百分比变化。剩余 55% 以下会微醺，20% 以下会醉得更厉害。点她碰杯，点酒单看明细。

<img src="docs/widget.png" width="284" alt="梵·醺儿桌面挂件，示例为五小时窗口剩余 38%">

## 下载与启动

在 [GitHub Releases](https://github.com/blueroaring/femme-soule-quota/releases/latest) 下载对应系统的 ZIP，完整解压。Windows x64 双击文件夹里的 FemmeSoule.exe。Apple 芯片 Mac 选 arm64，Intel Mac 选 x86_64，打开 FemmeSoule.app。macOS 发布包未做 Developer ID 公证，如系统拦截，可从「系统设置 → 隐私与安全性」核对应用并允许打开。

这是桌面置顶挂件。右键角色或点击卡片上的「⋯」切换客户端。点额度明细中的一行即可换杯，拖动挂件可以挪位置。菜单支持调整大小、导入本地 GIF、导入碰杯语音（PCM WAV）和静音。内置立绘带摇摆动效，首次启动默认静音无语音素材。每两分钟刷新一次，可在菜单里立即刷新。

| 数据源 | 酒单内容 | 使用条件 |
| --- | --- | --- |
| Codex | 账户接口实际提供的滚动窗口、重置时间、点数及消费上限 | 安装并登录 Codex，可在菜单中指定原生 codex 可执行文件；读取当前默认账户/供应商 |
| Codex 使用 APINebula | 令牌剩余配额，或「不限量」与累计已用配额 | 配置文件中当前供应商使用 apinebula.ai 的 HTTPS 地址且有对应 API Key |
| Antigravity IDE | 服务端返回的共享额度池、各模型剩余、重置时间和点数 | 打开已登录的本机 IDE，支持 hub 发现文件和旧版 language_server 本地服务 |

同一 Antigravity 额度池下的模型会同时变化，可以直接选共享池。各行独立显示。所有重置时间都换算为系统本地时间。服务端只返回点数、金额或不限量时以文字显示；未知额度显示「—」，详情中给出连接状态。消费上限中的 USD、点数和 APINebula 令牌配额保留原单位。令牌不限量时，供应商账户余额仍可能有限。

## 本地运行

需要 Python 3.12，建议在单独的虚拟环境中运行。Windows 用 py -3.12，macOS 用 python3.12 创建环境。激活后执行

```sh
python -m pip install -r requirements.txt
python app.py
```

运行测试用 `python -m unittest discover -s tests -v`。本机打包用 `python -m pip install pyinstaller==6.22.3` 和 `python build_app.py`。发布工作流在三个原生系统架构上打包，并启动打包后的程序检查 Qt 与立绘加载。

## 数据与素材

Codex 查询使用本地 app-server 的账户接口。标准额度查询失败、并且当前供应商明确配置为 APINebula 官方地址时，程序读取该配置所用令牌向固定的同源只读接口查询。Antigravity 请求只发到 127.0.0.1。挂件只保存界面偏好和用户选择的文件路径。额度读取失败后会清空本次显示，重新连接后恢复。

程序源码使用 [MIT 许可证](LICENSE)。本项目为非官方同人作品。角色原设及游戏版权归其权利人。内置同人立绘使用 AI 生成，以粉发羊角、长耳、深色酒侍服与举杯姿态为参考，经过纹理清理与去背；代码许可不授予第三方角色权利。官方动画和 CV 录音由用户自行从本地导入。

- [Steam 游戏介绍与制作人员](https://store.steampowered.com/app/4150720/)
- [梵·醺儿 DSH 挂件](https://www.bilibili.com/video/BV1S9CEzcEKc/) · [小鲸鱼余额挂件](https://www.bilibili.com/video/BV1zLao63E4H/)
- [蓝底 GIF 素材](https://www.bilibili.com/video/BV1UGCjznE3C/) · [梵·醺儿语音](https://www.bilibili.com/video/BV1c4CzzgEhn/) · [角色绘画参考](https://www.bilibili.com/video/BV1QgCnzME9f/)
- [Codex app-server 协议](https://github.com/openai/codex/tree/main/codex-rs/app-server) · [Antigravity Panel 额度字段](https://github.com/n2ns/antigravity-panel/blob/HEAD/docs/QUOTA_DATA_MODEL.md)
