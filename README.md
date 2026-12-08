# 空间观测站 · SpaceObservatory

[English](README.en.md) · [功能与皮肤制作说明](README.zh-CN.md)

[![License GPL-3.0-only](https://img.shields.io/badge/License-GPL--3.0--only-blue)](LICENSE)
[![爱发电 支持作者](https://img.shields.io/badge/爱发电-支持作者-946ce6)](https://afdian.com/a/Jane478)

**C 盘快满了？先看看空间都被什么占了，再决定清什么。** 空间观测站是一款免费、无广告的 Windows 便携工具，支持简体中文和 English，解压就能用。

## 效果展示

待补一张公开版主界面截图。可以展示 C 盘空间排行、清理预览和右侧看板娘。

## 能做什么

- **查空间**：查看最占空间的文件夹，快速找到 C 盘最大的 100 个文件。
- **清缓存**：先预览文件类型、大小和位置，再自己勾选。普通清理文件默认移入回收站。
- **搬目录**：把受支持的下载文件夹或聊天接收目录迁移到 D 盘，原路径仍可使用。
- **换看板娘**：切换角色或导入自己的 PNG、GIF 立绘。中英文界面在重新打开程序后应用。

## 快速开始

**普通用户**在 GitHub 仓库的 **Releases** 下载 Windows ZIP，解压整个文件夹，然后双击 `SpaceObservatory.exe`。如果想换语言，在窗口上方选好后关闭并重新打开程序。

**开发者**在 Windows x64 上使用 Python 3.12。从项目目录运行以下命令即可启动源码。

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\venv\Scripts\python.exe -B scripts\generate_default_skin.py
.\venv\Scripts\python.exe -B scripts\generate_app_icon.py
.\venv\Scripts\python.exe main.py
```

测试和打包命令见[开发说明](README.zh-CN.md#本地开发测试和打包)。

## 💖 支持与赞助

赞助完全自愿，软件对所有人免费开放。爱发电提供 **5 元/月** 和**自选金额**两种支持方式。感谢你愿意支持空间观测站。 [前往爱发电](https://afdian.com/a/Jane478)

### 赞助者鸣谢（Sponsors）

这里会感谢愿意公开署名的赞助者。

## 许可证

源码采用 [GPL-3.0-only](LICENSE)。第三方组件见[许可说明](THIRD_PARTY_NOTICES.md)。
