# MediaSorter

照片和视频整理工具：把文件或文件夹拖进窗口，逐张查看，按一下按钮就能移进事先绑定好的文件夹。

- 支持 macOS、Windows、Linux
- 本地运行，不联网、不上传、不导入图库
- 基于 PySide6 + QML，视频播放使用 Qt Multimedia（FFmpeg），图片解码使用 Pillow / pillow-heif

## 功能

- 拖入单个/多个照片、视频或整个文件夹；也可以点击「选择文件」「选择文件夹」
- 工作区拖入分区：
  - 拖到上方媒体展示区：对当前待处理列表操作；在设置中可选择「追加到当前列表」或「替换当前列表」
  - 拖入内容为单个文件夹并悬停到某个归档按钮：把该文件夹绑定到这个按钮，不改变待处理列表
  - 其余区域显示遮罩并拒绝拖入；非单个文件夹时只有媒体展示区可用
  - 欢迎页和完成页仍支持整页拖入
- 文件夹递归扫描、去重、自然排序，自动跳过隐藏文件
- 中间是图片/视频播放区，视频加载后停在封面，不自动播放；支持播放/暂停、拖动进度、音量、静音
- 在舞台或某个缩略图上点右键，可选择「在访达中显示」/「在文件资源管理器中显示」/「在文件管理器中显示」，打开所在文件夹并选中该文件（右键缩略图会先选中它）
- 底部缩略图条展示图片和视频封面（等比完整显示，不裁剪），点击切换当前文件
- 固定操作：上一个、开始/暂停、下一个、移除、删除
  - 「移除」只是把文件从本次列表去掉，不会删除或移动文件
  - 「删除」默认先弹出确认，确认后移到系统废纸篓/回收站；弹窗内按回车确认、Esc 取消
  - 删除确认框可勾选「删除时不再提示」，确认后关闭二次确认；也可在设置里开关
- 右上角「清空队列」：二次确认后清空待处理列表、清除本次进度并回到开始页，不删除文件
- 归档按钮（0–8 个）：点击空按钮选择文件夹完成绑定；点击已绑定按钮，把当前文件移进对应文件夹
  - 右键按钮可更改/绑定文件夹、设置快捷键、清除绑定、移除按钮
  - 每枚按钮默认快捷键为 `1`–`8`，也可以改成任意单键或组合键；冲突时会提示并禁止保存
  - 右侧 `+` 添加归档按钮；点击 `−` 进入移除模式：所有按钮轻微抖动并在右上角显示 `−` 角标，点角标立即移除该按钮（右侧按钮自动前移补位、无需确认），再次点击右下角 `−` 退出移除模式；移除模式下按钮本体、右键菜单和数字快捷键暂时停用
- 设置页（所有页面右上角齿轮进入，整页展示，返回来源页；Esc 返回）：
  - **记住进度**（默认关闭）：开启后保存当前未处理列表和已处理计数，下次打开直接回到处理页继续；全部处理完后自动清除记录
  - **拖入方式**（默认追加）：追加保留当前列表并把新文件排在末尾；替换以新文件重置当前列表和本次进度
  - **删除前二次确认**（默认开启）：关闭后删除直接移到系统废纸篓
- 目标文件夹有重名文件时自动编号为 `名称 (2).jpg`，不覆盖原文件
- 移动、删除和从列表移除都可撤销（撤销栈不跨重启保存）；撤销删除会把文件从系统废纸篓/回收站移回原位置；从列表移除的撤销只把文件放回列表
- 本批处理完后进入回执页，可继续下一批、撤销上一步操作或回到开始页
- 整理进度条，右侧数字可点击在「已处理 / 总数」和百分比之间切换

## 运行

需要 Python 3.11 或更高版本。

macOS / Linux：

```bash
./run.sh
```

macOS 也可以双击 `start-mediasorter.command`；Windows 双击 `run.bat`。

首次运行会自动创建 `.venv` 并安装依赖。也可以手动执行：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Windows 手动运行：

```bat
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python app.py
```

## 快捷键

| 按键 | 操作 |
| --- | --- |
| `←` / `→` | 上一个 / 下一个 |
| `空格` | 播放 / 暂停（仅视频） |
| `X` | 从当前列表移除（不动文件） |
| `Delete` / `Backspace` | 删除当前文件（需确认） |
| `Enter` | 在删除确认弹窗中确认移到废纸篓 |
| `Esc` | 关闭弹窗 / 取消 / 设置页返回 |
| `Cmd/Ctrl + Z` | 撤销上一步移动、删除或从列表移除（仅当前会话；删除从废纸篓恢复） |
| `M` | 静音切换 |
| `1`–`8` | 触发对应的归档按钮（可自定义） |

## 支持的格式

- 图片：JPG/JPEG、PNG、GIF、WebP、BMP、TIFF、HEIC/HEIF、AVIF、JPEG 2000、ICO、SVG、TGA、QOI、PNM 等
- 视频：MP4/M4V、MOV、MKV、WebM、AVI、WMV、MPG/MPEG、TS/MTS/M2TS、3GP、OGV、VOB、ASF 等
- 实际播放取决于文件内部编码是否受 FFmpeg 解码器支持；无法播放时会显示提示，文件仍可移动或删除

## 配置与缓存

- macOS：`~/Library/Application Support/MediaSorter/config.json`
- Windows：`%APPDATA%\MediaSorter\config.json`
- Linux：`~/.config/mediasorter/config.json`
- 设置环境变量 `MEDIASORTER_CONFIG_DIR` 可指定其他配置目录

配置里保存归档按钮绑定与快捷键、音量、静音、窗口位置、记住进度、拖入方式和删除确认开关。

开启「记住进度」且列表未处理完时，配置目录下会额外生成 `progress.json`，保存尚未处理的文件路径、当前文件位置和已处理计数；处理完、清空队列或关闭该设置时自动删除，不会保存空记录。启动恢复时缺失的文件路径会被跳过并在页面顶部居中提示；如果全部路径都不存在或无效，则清除记录并回到欢迎页。视频封面缓存存放在配置目录下的 `covers/`。

## 打包

GitHub Actions 提供两个工作流：

- **Build Test**：任意分支手动触发，不修改版本号，构建结果上传到 Actions Artifacts
- **Auto Release**：仅在 `dev` 分支手动触发，可选择 `patch` / `minor` / `major` 升级版本；构建成功后合并到 `main`、打 tag 并创建 GitHub Release，再把版本号同步回 `dev`

构建产物：

| 平台 | 文件 |
| --- | --- |
| Windows x64 | `MediaSorter-<版本>-windows-x64-setup.exe` |
| macOS Intel | `MediaSorter-<版本>-macos-intel.dmg` |
| macOS ARM | `MediaSorter-<版本>-macos-arm64.dmg` |

本地打包（需要先安装 `requirements-build.txt`）：

```bash
# macOS，在对应架构的机器上运行
./packaging/build_macos.sh arm64
./packaging/build_macos.sh intel

# Windows，需要安装 NSIS
powershell -ExecutionPolicy Bypass -File packaging\build_windows.ps1
```

版本号保存在 `mediasorter/__init__.py`，可以用 `python packaging/version.py get|bump|set` 读取或修改。

## 开发

```bash
.venv/bin/python -m pytest -q
```

项目结构：

```
app.py                  应用入口
mediasorter/core.py     扫描、移动、删除、配置等纯 Python 逻辑
mediasorter/backend.py  Qt 桥接、播放列表状态、图片 Provider、视频封面
qml/                    界面（欢迎页、操作页、完成页及组件）
assets/                 图标与演示素材
packaging/              PyInstaller 配置、NSIS 安装脚本、打包脚本
tests/                  单元测试
tools/                  图标生成与开发验证脚本
```

## 已知限制

- 仅中文界面
- 暂不支持 RAW 相机格式，也不支持缩放/旋转查看
- macOS 安装包使用临时签名，未做 Apple 公证；首次打开可能需要在「系统设置 → 隐私与安全性」中放行
- 删除的文件也可在本次会话内撤销恢复；应用重启后没有恢复入口
- 记住进度不会保存撤销栈：重启后不能撤销上次会话中的移动
- 进度记录使用绝对路径；启动时找不到的文件路径会被跳过并从记录中移除
