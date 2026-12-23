# 🐶 小狗影音库 puppy-media v1.1.0

本地电影 / 剧集 / 音乐影音库：扫描文件夹入库，海报占位、分类搜索收藏、播放进度与续播。**无广告、无会员弹窗、无捆绑**，纯标准库 + tkinter。

## 诚实说明（先说清）
- **不内置解码/转码**：播放调用系统播放器。装了 mpv/VLC 时可精确续播到秒（`--start` / `--start-time`）；只有系统默认播放器时从头打开并明确提示，不假装续播。
- **不联网刮削**：海报是本地生成的占位图（首字+配色 SVG），元数据来自文件名解析与同目录 `.nfo`/`poster.jpg`/外挂字幕。没有 TMDB 海报墙、简介库。
- 单机本地库（JSON），无服务器、无多端同步、无直播/DVR。

## 功能
- 扫描入库：递归扫描，电影/剧集/音乐自动分类；文件名解析年份、S01E02/第N集、歌手-歌名/音轨号，剔除 1080p/BluRay/x265 等标签
- 本地元数据优先：同名 `.nfo`（标题/年份/简介/类型）、`poster.jpg`/`folder.jpg`、同名外挂字幕（srt/ass/vtt）自动关联
- 海报占位生成：按标题生成首字色块 + SVG（GUI 显示色块，core 可导出 SVG）
- 进度/续播：记录秒数，>90% 自动标记看完；「继续观看」列表；剧集下一集查询
- 分类/搜索/收藏：按类型、收藏、继续观看筛选；标题/歌手/年份/类型搜索
- 统计/健康/随机：播放历史事件、观看报告、健康检查（缺字幕/缺集）、随机/心情推荐、历史导出
- 重扫保留进度与收藏；失效条目清理；CLI + GUI

## 用法
```bash
python3 puppy_media.py                 # 打开 GUI
python3 puppy_media.py scan ~/Movies   # 扫描入库
python3 puppy_media.py list --kind movie
python3 puppy_media.py search 繁花
python3 puppy_media.py continue        # 继续观看
python3 puppy_media.py fav 繁花
python3 puppy_media.py progress 流浪地球 3600 --duration 7200
python3 puppy_media.py play 流浪地球    # 系统播放器续播（--dry-run 只看命令）
python3 puppy_media.py stats
python3 puppy_media.py collection-create 周末
python3 puppy_media.py collection-add 周末 晴天        # id 或标题
python3 puppy_media.py collections
python3 puppy_media.py collection-list 周末
python3 puppy_media.py collection-export 周末 周末.m3u
python3 puppy_media.py dup          # 多版本/重复报告（只报告不删）
python3 puppy_media.py next         # 下一集推荐
python3 puppy_media.py report --year 2026   # 观看统计/年度报告
python3 puppy_media.py health       # 健康检查：缺字幕/海报/缺集/死文件（只报告）
python3 puppy_media.py shuffle --mood 轻松 --count 5 --export 今晚.m3u  # 随机/心情推荐
python3 puppy_media.py history --export 历史.csv  # 播放历史导出（--format json 可选）
```
库文件默认 `~/.puppy-media/library.json`，可用 `--store 路径` 指定。

## 打包
`python3 build.py`（PyInstaller onefile）；GitHub Actions 见 `.github/workflows/build.yml`（手动触发或打 `v*` 标签，三平台打包）。

## 测试
`python3 -m unittest discover -s tests -v`

## 短板
见 RESEARCH.md「没做什么」：无联网刮削/真实海报、无内置播放器与转码、无服务器多端同步、无字幕下载、无智能合集/推荐。
