# 调研：小狗影音库 v1.0.0

> 方法：browser.search 网络 + GitHub 多查（中文对比、Jellyfin GitHub、Infuse/Plex/Emby/Kodi 功能、本地影音库海报墙）。开源只学思路，不抄代码。

## 搜了谁 / 抽什么 / 落地什么

| 对象 | 抽到的优点 | 本版落地 |
|---|---|---|
| Jellyfin（开源，Emby 分叉） | 文件夹扫描入库、继续观看/下一集、本地数据自主、无付费墙、文件名命名规则决定识别 | 扫描入库、继续观看、下一集、本地 JSON、文件名解析（年份/季集/质量标签剔除） |
| Plex | 傻瓜化整理、海报墙、On Deck/继续观看、合集、搜索一等公民 | 分类筛选 + 搜索 + 收藏列表；海报占位墙的雏形（色块） |
| Emby | 未看完/最新/下一集首页、电影剧集音乐照片多库 | 首页分类计数、继续观看、电影/剧集/音乐三类 |
| Kodi（客户端中心） | 本地 NFO/海报与媒体同目录、数据完全自控、强本地播放 | 同名 NFO/poster/字幕关联，本地优先；播放交给系统强播放器（mpv/VLC）而非自研解码 |
| Infuse | 元数据/海报自动补全、进度同步、收藏/合集/播放列表、格式全 | 收藏、进度记录；格式识别清单借鉴其广覆盖（仅识别，不解码） |
| 看影音 KanYingYin（GitHub） | 中文标题、季集整理成海报墙+选集、手动修正、断网本地可用 | 中文文件名（第N集）解析、剧集按季集排序、断网全功能 |
| StreamPath（GitHub） | 续播、收藏/历史、CLI 管理、本地 NFO | CLI 全套命令、续播、收藏 |
| Rustyfin（GitHub） | 轻量、扫描快、文件只读不动原文件 | 纯标准库轻量、只读扫描不改原文件 |

## 没做什么及理由
- **联网刮削（TMDB/TVDB）真实海报/简介/演员**：需 API Key 与网络、中文匹配易错；v1 用文件名+NFO+占位海报，诚实标注。后续可做可选刮削。
- **内置播放器/解码/转码/HDR**：标准库做不到，假装能播是欺骗；调用 mpv/VLC/系统播放器，续播能力如实区分。
- **服务器/多端同步/多用户/远程串流**：那是 Jellyfin/Plex 的主场，单机工具定位不同；避免半成品服务。
- **字幕自动下载、跳过片头、智能合集/推荐、直播 DVR**：依赖在线服务/分析，v1 不做。
- **网盘（WebDAV/SMB/夸克等）来源**：先把本地库做扎实，后续再扩。

## 诚实短板
海报是占位图不是真海报；无时长探测（进度百分比需手动给 duration 或标记看完）；同名剧集靠标题聚合，命名太乱会分错；GUI 是列表+详情，非海报墙网格。

## 2026-12-23 中午轮复查（v1.1.0）
逐家列名（网络横评/发布报道 + GitHub/官网）：
- Jellyfin（12.0 报道）：播放列表/合集重做（逐条存储更流畅）、Continue Watching/Next Up
  优化、同剧多版本（1080p+4K）分组。学：合集/播放列表、多版本重复报告、下一集推荐。
- Plex（2026 横评）：合集、On Deck、付费墙收紧（远程观看/Pass 涨价）。学合集；
  不学会员墙——本地功能全免费无账号。
- Emby（4.9 线）：未看完/最新/下一集首页。学：up_next 下一集推荐。
- Kodi（22）：本地 NFO/海报、强本地播放。保持本地元数据优先+系统播放器。
- Infuse：元数据自动补全、合集/播放列表、格式全。学合集；联网刮削仍不做不冒充。
- Navidrome（0.58 多库、0.65、智能播放列表 .nsp/m3u 互通）：规则播放列表、m3u 导入导出。
  学：合集导出 M3U 给 mpv/VLC；智能规则合集留后续。
- Stremio / Streama / OwnTone / Audiobookshelf（2026 自托管横评）：各自生态位；
  学「本地库不塞广告推荐」定位，不做服务器/串流。
落地：合集 CRUD+有序去重+M3U 导出、多版本/重复报告（只报告不删）、下一集推荐、
中文「第N季第M集」与 S01E01E02 连集解析。没做：联网刮削/真海报/转码/服务器/字幕下载。

## 2026-12-23 晚轮复查（v1.1.0 不升版）
browser.search 网络+GitHub 多查，逐家列名：
- Jellyfin + Playback Reporting 插件 / Jellystat(v2) / Jellydash / Jellystics / Jellyscope / JellyCrowd（GitHub）：
  总观看时长、按时段/星期、热门榜、月度回顾、历史 CSV 导出、死存储（没人看的大文件）。
  学：本地 history 事件记录 + report 统计/年度报告 + history CSV/JSON 导出 + 健康检查里的未看大文件。
- Plex + Tautulli：观看历史全记录、图表趋势、靠第三方做年度回顾。学历史导出；不学会员墙。
- Emby + Playback Reporting / EmbyWrapped / Streamystats / Jellyfin Wrapped/Rewind：
  Spotify Wrapped 式年度总时长/热门/流派分布。学 report 的 by_month/top/genre；无历史如实为 0。
- Navidrome（智能播放列表 .nsp：随机/最近播放/收藏/年代规则）+ Spindle/NaviBeat（听歌统计、
  Year in Review、Shuffle Mix/Random）：学 shuffle 随机/心情（genre/年份规则）推荐。
- Kodi + MediaClinic 0.20（GitHub，MIT）：一表查缺海报/NFO/ID/类型、健康规则分级。
  学 health 健康分+缺字幕/海报/年份/元数据/缺集报告，只报告不删；不学联网补图（需 API Key）。
- Infuse 8.5（shuffle 修复、Trakt 历史同步）/ Stremio / nPlayer（最近播放、播放列表、字幕轨）：
  学随机播放与最近/历史；Trakt 联网同步、内封字幕探测不做不冒充。
- VLC / mpv（--shuffle、播放列表、最近播放）：学 shuffle 可导出 M3U 交给 mpv/VLC 播。
落地（自写、纯标准库）：①history 事件（play/progress/watched 持久化，上限5000）+report[--year]
②health（健康分/缺外挂字幕/缺海报/年份/元数据/零字节/文件不存在/缺集/重复/未看大文件）
③shuffle[--mood 轻松/燃/怀旧/伤感/烧脑/恐怖 --seed --unwatched --export M3U] ④history[--export csv/json]；
GUI 加「随机推荐」筛选与「观看报告/健康检查」按钮。
没做：联网刮削/Trakt、内封字幕/时长 ffprobe 探测、精确观看时长（进度合计为估算并标注）、服务器多用户。
