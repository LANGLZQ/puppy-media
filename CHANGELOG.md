# 更新日志

## 未发布 - 2026-12-23（晚轮，v1.1.0 不升版）
- 播放历史事件记录（play/progress/watched，本地持久化上限5000）+ report 观看统计/年度报告
  （学 Jellyfin Playback Reporting/Jellystat、Plex Tautulli、EmbyWrapped；总进度为估算并标注）
- health 媒体健康检查：健康分、缺外挂字幕/海报/年份/元数据、零字节、文件不存在、缺集、未看大文件
  （学 Kodi MediaClinic/Jellyscope，只报告不删；内封字幕无法探测如实说明）
- shuffle 随机推荐/心情选片（轻松/燃/怀旧/伤感/烧脑/恐怖，--seed 可复现，--export M3U；
  学 Navidrome 智能歌单、Infuse/Plex shuffle、mpv --shuffle；无匹配如实回退）
- history 播放历史查看与 CSV/JSON 导出（学 Jellydash/Tautulli）
- GUI：筛选加「随机推荐」，加「观看报告/健康检查」按钮

## v1.1.0 - 2026-12-23
- 合集/播放列表（学 Jellyfin collections / Plex 合集）：collection-create/add/remove/list/delete，
  有序去重、持久化、删合集不删媒体；collection-export 导出 M3U（学 Navidrome 互通）
- 多版本/重复报告 dup（学 Jellyfin 同片多版本分组）：同标题+年份/季集多文件分组，只报告不删
- 下一集推荐 next（学 Emby/Jellyfin Next Up）：GUI 筛选加「下一集」
- 文件名解析：第N季第M集中文季集、S01E01E02 连集

## v1.0.0 - 2026-12-22
- 首版：电影/剧集/音乐扫描入库，文件名解析年份/季集/歌手
- 本地元数据：NFO、海报文件、外挂字幕关联；海报占位 SVG 生成
- 播放进度记录、>90% 自动看完、继续观看、下一集
- 分类/搜索/收藏，系统播放器命令构造（mpv/VLC 续播，默认播放器诚实降级）
- CLI + 中文 tkinter GUI，无广告/会员弹窗，纯标准库
