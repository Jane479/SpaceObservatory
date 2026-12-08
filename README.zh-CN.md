# 空间观测站

[项目首页](README.md) · [English](README.en.md)

空间观测站是一款免费、无广告的 Windows 64 位 C 盘分析与清理工具。它以普通权限启动，支持离线运行，采用 GPL-3.0-only 开源许可。

## 开始使用

在可写目录双击 SpaceObservatory.exe。用看板娘上方的「快捷切换角色」选取内置预设。设置、清理历史和好感度保存在 EXE 同级的 data 目录。

在窗口上方的「语言」菜单或「外观」页选择「简体中文」或「English」，关闭再打开程序即可应用。内置预设名称和台词随界面语言切换。

- **安全清理**。先扫描并查看每项的路径、类型和大小，再确认勾选项。浏览器按已知缓存目录扫描，聊天软件只匹配已知临时缓存，开发者缓存需要手动勾选。移入回收站后的文件会继续占用 C 盘空间，战报会分别显示处理量和可用空间的变化。选择清空回收站或彻底删除时，程序会要求二次确认。
- **空间分析**。扫描 C 盘后查看一级目录排行和 Top 100，按名称、扩展名、路径或最小大小筛选。权限不足的目录与目录联接会跳过。大文件删除限制在当前用户的可操作资料范围内。
- **目录迁移**。退出正在使用目录的程序，选择已识别的下载或聊天接收目录，再选择 D 盘本地 NTFS 目录。复制、校验并联接成功后，C 盘原件会作为备份保留。先试用原路径，再用「释放 C 盘备份空间」复核并确认删除。
- **系统深度清理**。休眠功能与 DISM 组件清理需要管理员权限和二次确认。清理过程中可以在「清理日志」查看操作记录。

## 自制看板娘皮肤

在「外观」打开「自定义角色 / 替换立绘」，选已有模板或新建角色。填写名称和主题色后，在五个状态标签页分别选择或拖入本地透明 PNG / GIF。点击「保存并切换」会把素材复制到 EXE 同级的 assets\skins。基于内置角色保存时会创建可编辑的本地副本。

手工维护皮肤时，可在 EXE 同级的 assets\skins 下创建皮肤目录并复制内置模板。将文件夹放好后，在「外观」点击「重载皮肤列表」，再选中皮肤即可切换。

skin.json 使用 UTF-8。顶层字段包括 name、author、accent 和 states。主题色为六位十六进制色值，例如 #7964BD。states 中需要 idle、scanning、surprised、happy、warning 五个对象，每个对象包含下列字段。

| 字段 | 内容 |
| --- | --- |
| image | 相对路径，支持透明 SVG、PNG、GIF、APNG 和 WebP |
| lines | 一条或多条台词组成的字符串数组 |
| lines_en | 可选的英文台词数组。自制皮肤省略此字段时显示原有台词 |
| blink | 可选的闭眼图相对路径，用于静态待机立绘 |

路径相对于皮肤目录，使用正斜杠，例如 sprites/idle.svg。可将自己创作或有权使用的素材导入新皮肤。

## 本地开发、测试和打包

在项目根目录打开 PowerShell。下面的依赖锁定针对 Windows x64。

~~~powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\venv\Scripts\python.exe -B scripts\generate_default_skin.py
.\venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -t . -v
.\build.bat
~~~

本地运行源码时，执行 .\venv\Scripts\python.exe main.py。硬链接和目录联接测试需要支持这些操作的 Windows 文件系统。build.bat 将全部内置预设和许可文件打进单个 EXE，试运行成功后发布到 outputs\SpaceObservatory\SpaceObservatory.exe。交付目录同时提供 EXE 同级的 assets\skins 模板。

已有交付目录时，可以用 `.\build.bat SpaceObservatory-Bilingual` 指定新目录。公开发布时以新构建目录中的 EXE 和内置皮肤模板作为发布文件，个人数据和自制皮肤保存在自己的运行目录。

## 许可和支持

项目许可见 [LICENSE](LICENSE)，第三方组件见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。赞助完全自愿，[爱发电](https://afdian.com/a/Jane478) 提供每月 5 元和自选金额两种支持方式。
