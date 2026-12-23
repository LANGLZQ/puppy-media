"""小狗影音库核心：扫描、文件名解析、元数据占位、进度、分类/搜索/收藏、播放命令构造。
纯标准库。诚实边界：不内置解码/转码/联网刮削，播放调用系统播放器。
"""
from __future__ import annotations
import csv, hashlib, json, os, random, re, shutil, subprocess, sys, time
from collections import Counter
from datetime import datetime
from dataclasses import dataclass, field, asdict
from pathlib import Path

VERSION = "1.1.0"
VIDEO_EXTS = {".mp4",".mkv",".avi",".mov",".wmv",".flv",".webm",".m4v",".ts",".m2ts",".rmvb",".mpg",".mpeg",".3gp",".vob",".iso"}
AUDIO_EXTS = {".mp3",".flac",".wav",".ogg",".m4a",".aac",".opus",".wma",".ape",".alac"}
SUB_EXTS = {".srt",".ass",".ssa",".vtt"}
QUALITY_TAGS = ["2160p","1080p","720p","480p","4k","8k","hdr","hdr10","dolby","vision","bluray","blu-ray","web-dl","webrip","hdrip","x264","x265","h264","h265","hevc","avc","aac","dts","atmos","remux","proper","repack","extended","uncut"]
PALETTE = [("#2f6f6a","#e6f2f0"),("#3a5a8c","#e8eef7"),("#8c5a3a","#f7efe8"),("#5a3a8c","#efe8f7"),("#8c3a5a","#f7e8ef"),("#4a7a3a","#edf5e8")]

def _clean_title(s):
    s = re.sub(r"[._]+", " ", s)
    s = re.sub(r"[\[\]()]", " ", s)
    for t in QUALITY_TAGS:
        s = re.sub(r"\b" + re.escape(t) + r"\b", " ", s, flags=re.I)
    s = re.sub(r"\b(19|20)\d{2}\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" -")
    return s or "未命名"

def parse_filename(name):
    stem = Path(name).stem
    ext = Path(name).suffix.lower()
    year = None
    m = re.search(r"[\(\[\s]((?:19|20)\d{2})[\)\]\s.]", stem + " ")
    if m:
        year = int(m.group(1))
    season = episode = None; episode_end = None
    m = re.search(r"[Ss](\d{1,2})[Ee](\d{1,3})(?:[Ee](\d{1,3}))?", stem)
    if m:
        season, episode = int(m.group(1)), int(m.group(2))
        if m.group(3): episode_end = int(m.group(3))  # S01E01E02 连集
    else:
        m = re.search(r"第\s*(\d{1,2})\s*季\s*第\s*(\d{1,3})\s*[集话]", stem)
        if m:
            season, episode = int(m.group(1)), int(m.group(2))
        elif (m := re.search(r"第\s*(\d{1,3})\s*[集话]", stem)):
            episode = int(m.group(1)); season = 1
        else:
            m = re.search(r"[Ee][Pp]?\s*(\d{1,3})\b", stem)
            if m and ext in VIDEO_EXTS:
                episode = int(m.group(1)); season = 1
            else:
                m = re.search(r"\b(\d{1,2})x(\d{1,3})\b", stem)
                if m:
                    season, episode = int(m.group(1)), int(m.group(2))
    cut = len(stem)
    for pat in [r"[Ss]\d{1,2}[Ee]\d{1,3}", r"第\s*\d+\s*季", r"第\s*\d+\s*[集话]", r"[\(\[]?(?:19|20)\d{2}[\)\]]?", r"\b(?:2160p|1080p|720p|4K|BluRay|WEB-DL)\b"]:
        mm = re.search(pat, stem, flags=re.I)
        if mm:
            cut = min(cut, mm.start())
    title = _clean_title(stem[:cut]) if cut > 0 else _clean_title(stem)
    artist = ""; track = None
    if ext in AUDIO_EXTS:
        mm = re.match(r"\s*(\d{1,3})[\.\-\s]+(.+)", stem)
        if mm:
            track = int(mm.group(1)); title = _clean_title(mm.group(2))
        if " - " in stem:
            a, t = stem.split(" - ", 1)
            a = re.sub(r"^\s*\d+[\.\s]+", "", a)
            artist = _clean_title(a); title = _clean_title(t)
    kind = "movie"
    if ext in AUDIO_EXTS:
        kind = "music"
    elif episode is not None:
        kind = "episode"
    return {"title": title, "year": year, "season": season, "episode": episode,
            "episode_end": episode_end, "kind": kind, "artist": artist, "track": track, "ext": ext}

def poster_placeholder(title, kind="movie"):
    h = int(hashlib.md5(title.encode("utf-8")).hexdigest(), 16)
    bg, fg = PALETTE[h % len(PALETTE)]
    initial = (title.strip()[:1] or "影").upper()
    label = {"movie": "电影", "episode": "剧集", "music": "音乐"}.get(kind, kind)
    esc = title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")[:24]
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="450">'
           f'<rect width="300" height="450" fill="{bg}"/>'
           f'<text x="150" y="210" font-size="110" fill="{fg}" text-anchor="middle" font-family="sans-serif">{initial}</text>'
           f'<text x="150" y="380" font-size="22" fill="{fg}" text-anchor="middle" font-family="sans-serif">{esc}</text>'
           f'<text x="150" y="415" font-size="16" fill="{fg}" text-anchor="middle" font-family="sans-serif">{label} - puppy-media</text></svg>')
    return {"initial": initial, "bg": bg, "fg": fg, "label": label, "svg": svg}

def find_sidecars(path):
    parent = path.parent; stem = path.stem
    poster = None; subs = []; nfo = None
    for cand in [parent / (stem + ".jpg"), parent / (stem + ".png"), parent / "poster.jpg", parent / "poster.png", parent / "folder.jpg", parent / "cover.jpg"]:
        if cand.is_file():
            poster = str(cand); break
    for p in sorted(parent.glob(stem + "*")):
        if p.suffix.lower() in SUB_EXTS:
            subs.append(str(p))
    if (parent / (stem + ".nfo")).is_file():
        nfo = str(parent / (stem + ".nfo"))
    return {"poster": poster, "subtitles": subs, "nfo": nfo}

def parse_nfo(text):
    out = {}
    for key in ["title", "year", "plot", "genre", "rating"]:
        m = re.search(r"<" + key + r">(.*?)</" + key + r">", text, re.I | re.S)
        if m:
            out[key] = re.sub(r"<[^>]+>", "", m.group(1)).strip()
    if "year" in out:
        try:
            out["year"] = int(out["year"][:4])
        except Exception:
            out.pop("year")
    return out

@dataclass
class MediaItem:
    id: str
    path: str
    title: str
    kind: str
    year: object = None
    season: object = None
    episode: object = None
    episode_end: object = None
    artist: str = ""
    track: object = None
    size: int = 0
    ext: str = ""
    poster: object = None
    subtitles: list = field(default_factory=list)
    plot: str = ""
    genre: str = ""
    favorite: bool = False
    progress_seconds: float = 0.0
    duration_seconds: object = None
    watched: bool = False
    added_at: float = 0.0
    last_played_at: object = None
    placeholder: dict = field(default_factory=dict)

    @property
    def progress_ratio(self):
        if self.duration_seconds and self.duration_seconds > 0:
            return min(1.0, self.progress_seconds / self.duration_seconds)
        return 1.0 if self.watched else 0.0

    @property
    def display(self):
        s = self.title
        if self.year:
            s += f" ({self.year})"
        if self.kind == "episode" and self.episode is not None:
            s += f" S{self.season or 1:02d}E{self.episode:02d}"
            if self.episode_end: s += f"E{self.episode_end:02d}"
        if self.kind == "music" and self.artist:
            s = f"{self.artist} - {self.title}"
        return s

def _item_id(path):
    return hashlib.sha1(os.path.abspath(path).encode()).hexdigest()[:16]

class MediaLibrary:
    """本地影音库：JSON 存储，扫描入库、分类/搜索/收藏、进度/续播。"""
    def __init__(self, store_path=None):
        self.store_path = Path(store_path) if store_path else Path.home() / ".puppy-media" / "library.json"
        self.items = {}
        self.roots = []
        self.collections = {}  # 合集/播放列表：{名: [item_id,...]} 有序去重（v1.1）
        self.history = []  # 播放历史事件（学 Tautulli/Jellystat 本地记录，2026-12-23晚）
        self.load()

    def load(self):
        if self.store_path.is_file():
            try:
                d = json.loads(self.store_path.read_text(encoding="utf-8"))
                self.roots = d.get("roots", [])
                self.collections = {k: list(v) for k, v in d.get("collections", {}).items()}
                self.history = list(d.get("history", []))[-5000:]
                for raw in d.get("items", []):
                    it = MediaItem(**{k: v for k, v in raw.items() if k in MediaItem.__dataclass_fields__})
                    self.items[it.id] = it
            except Exception:
                self.items = {}; self.roots = []; self.collections = {}; self.history = []

    def save(self):
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": VERSION, "roots": self.roots, "collections": self.collections, "history": self.history[-5000:],
                "items": [asdict(i) for i in self.items.values()]}
        tmp = self.store_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.store_path)

    def scan(self, root, kind_hint=None):
        root = Path(root).expanduser()
        if not root.exists():
            raise FileNotFoundError(f"目录不存在: {root}")
        if str(root) not in self.roots:
            self.roots.append(str(root))
        added = updated = skipped = 0
        files = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
        for p in files:
            ext = p.suffix.lower()
            if ext not in VIDEO_EXTS | AUDIO_EXTS:
                skipped += 1; continue
            info = parse_filename(p.name)
            kind = info["kind"]
            if kind_hint in ("movie", "episode", "music"):
                if not (kind == "music" and kind_hint != "music"):
                    kind = kind_hint
                    if kind == "episode" and info["episode"] is None:
                        info["season"], info["episode"] = 1, 1
            side = find_sidecars(p)
            title, plot, genre, year = info["title"], "", "", info["year"]
            if side["nfo"]:
                try:
                    nfo = parse_nfo(Path(side["nfo"]).read_text(encoding="utf-8", errors="ignore"))
                    title = nfo.get("title", title); plot = nfo.get("plot", ""); genre = nfo.get("genre", ""); year = nfo.get("year", year)
                except Exception:
                    pass
            iid = _item_id(str(p))
            old = self.items.get(iid)
            it = MediaItem(id=iid, path=str(p), title=title, kind=kind, year=year,
                season=info["season"], episode=info["episode"], episode_end=info.get("episode_end"),
                artist=info["artist"], track=info["track"],
                size=p.stat().st_size, ext=ext, poster=side["poster"], subtitles=side["subtitles"],
                plot=plot, genre=genre, placeholder=poster_placeholder(title, kind),
                favorite=old.favorite if old else False,
                progress_seconds=old.progress_seconds if old else 0.0,
                duration_seconds=old.duration_seconds if old else None,
                watched=old.watched if old else False,
                added_at=old.added_at if old else time.time(),
                last_played_at=old.last_played_at if old else None)
            self.items[iid] = it
            if old:
                updated += 1
            else:
                added += 1
        self.save()
        return {"added": added, "updated": updated, "skipped": skipped, "total": len(self.items)}

    def remove_missing(self):
        gone = [i for i, it in self.items.items() if not Path(it.path).exists()]
        for i in gone:
            del self.items[i]
        if gone:
            gone_set = set(gone)
            self.collections = {k: [x for x in v if x not in gone_set]
                                for k, v in self.collections.items()}
        if gone:
            self.save()
        return len(gone)

    def list_items(self, kind=None, favorite_only=False, sort="title"):
        items = list(self.items.values())
        if kind:
            items = [i for i in items if i.kind == kind]
        if favorite_only:
            items = [i for i in items if i.favorite]
        if sort == "year":
            items.sort(key=lambda i: (i.year or 0, i.title))
        elif sort == "added":
            items.sort(key=lambda i: -i.added_at)
        elif sort == "recent":
            items.sort(key=lambda i: -(i.last_played_at or 0))
        else:
            items.sort(key=lambda i: (i.title, i.season or 0, i.episode or 0))
        return items

    def categories(self):
        c = {"movie": 0, "episode": 0, "music": 0, "favorite": 0, "continue": 0, "watched": 0, "total": len(self.items)}
        for i in self.items.values():
            if i.kind in c:
                c[i.kind] += 1
            if i.favorite:
                c["favorite"] += 1
            if i.watched:
                c["watched"] += 1
            if 0 < i.progress_seconds and not i.watched:
                c["continue"] += 1
        return c

    def search(self, query):
        q = query.strip().lower()
        if not q:
            return self.list_items()
        return [i for i in self.list_items() if q in i.title.lower() or q in i.artist.lower()
                or q in i.genre.lower() or (i.year and q == str(i.year)) or q in Path(i.path).name.lower()]

    def get(self, item_id):
        return self.items.get(item_id)

    def find(self, query):
        if query in self.items:
            return self.items[query]
        hits = self.search(query)
        return hits[0] if hits else None

    def _record(self, it, action, seconds=0.0):
        self.history.append({"ts": time.time(), "item_id": it.id, "title": it.display,
            "kind": it.kind, "action": action, "seconds": float(seconds or 0),
            "genre": it.genre, "artist": it.artist})
        self.history = self.history[-5000:]
    def toggle_favorite(self, item_id):
        it = self.items[item_id]; it.favorite = not it.favorite; self.save(); return it.favorite

    def set_progress(self, item_id, seconds, duration=None):
        it = self.items[item_id]
        it.progress_seconds = max(0.0, float(seconds))
        if duration:
            it.duration_seconds = float(duration)
        it.last_played_at = time.time()
        if it.duration_seconds and it.progress_ratio >= 0.9:
            it.watched = True
        elif it.progress_ratio < 0.02 and it.progress_seconds < 30:
            it.watched = False
        self._record(it, "watched" if it.watched else "progress", it.progress_seconds)
        self.save(); return it

    def mark_watched(self, item_id, watched=True):
        it = self.items[item_id]; it.watched = watched
        if watched and it.duration_seconds:
            it.progress_seconds = it.duration_seconds
        if not watched:
            it.progress_seconds = 0.0
        it.last_played_at = time.time()
        self._record(it, "watched" if watched else "unwatched", it.progress_seconds)
        self.save(); return it

    def continue_watching(self):
        items = [i for i in self.items.values() if i.progress_seconds > 0 and not i.watched]
        return sorted(items, key=lambda i: -(i.last_played_at or 0))

    def next_episode(self, item_id):
        cur = self.items.get(item_id)
        if not cur or cur.kind != "episode":
            return None
        eps = sorted([i for i in self.items.values() if i.kind == "episode" and i.title == cur.title],
                     key=lambda i: (i.season or 1, i.episode or 0))
        for idx, e in enumerate(eps):
            if e.id == cur.id and idx + 1 < len(eps):
                return eps[idx + 1]
        return None

    def series(self):
        out = {}
        for i in self.list_items(kind="episode"):
            out.setdefault(i.title, []).append(i)
        return out

    # ---- 合集/播放列表（学 Jellyfin 12 collections/playlists、Plex 合集、Navidrome 播放列表）----
    def create_collection(self, name):
        name = (name or "").strip()
        if not name: raise ValueError("合集名不能为空")
        if name in self.collections: raise ValueError(f"合集已存在：{name}")
        self.collections[name] = []; self.save(); return name
    def delete_collection(self, name):
        if name not in self.collections: raise KeyError(f"没有合集：{name}")
        del self.collections[name]; self.save()  # 只删合集，不删媒体文件/条目
    def collection_add(self, name, item_ids):
        if name not in self.collections: raise KeyError(f"没有合集：{name}（先 collection-create）")
        n = 0
        for iid in item_ids:
            if iid not in self.items: raise KeyError(f"没有条目 id={iid}")
            if iid not in self.collections[name]:
                self.collections[name].append(iid); n += 1
        self.save(); return n
    def collection_remove(self, name, item_ids):
        if name not in self.collections: raise KeyError(f"没有合集：{name}")
        before = len(self.collections[name])
        drop = set(item_ids)
        self.collections[name] = [x for x in self.collections[name] if x not in drop]
        self.save(); return before - len(self.collections[name])
    def list_collections(self):
        return [(name, len([x for x in ids if x in self.items]))
                for name, ids in sorted(self.collections.items())]
    def collection_items(self, name):
        if name not in self.collections: raise KeyError(f"没有合集：{name}")
        return [self.items[x] for x in self.collections[name] if x in self.items]
    def export_collection_m3u(self, name, dest):
        """导出 M3U 播放列表（学 Navidrome .m3u 互通），可用 mpv/VLC 直接打开。"""
        items = self.collection_items(name)
        lines = ["#EXTM3U"]
        for i in items:
            dur = int(i.duration_seconds) if i.duration_seconds else -1
            lines.append(f"#EXTINF:{dur},{i.display}"); lines.append(i.path)
        Path(dest).write_text("\n".join(lines) + "\n", encoding="utf-8")
        return Path(dest)

    def duplicates(self):
        """多版本/重复报告（学 Jellyfin 同片多版本分组）：同标题+年份/季集多文件。
        只报告不删文件，留哪版由用户决定。"""
        groups = {}
        for i in self.items.values():
            key = (i.kind, i.title.lower(), i.year if i.kind == "movie" else None,
                   i.season if i.kind == "episode" else None,
                   i.episode if i.kind == "episode" else None,
                   i.artist.lower() if i.kind == "music" else "")
            groups.setdefault(key, []).append(i)
        out = []
        for key, g in groups.items():
            if len(g) > 1:
                g = sorted(g, key=lambda x: -x.size)
                out.append({"key": key, "items": g,
                            "wasted_bytes": sum(x.size for x in g[1:])})
        return sorted(out, key=lambda d: -d["wasted_bytes"])

    def up_next(self):
        """下一集推荐（学 Emby/Jellyfin Next Up）：每部剧在已看/在看的最后一集之后
        的第一集未看集；全没看过的剧推第一集。"""
        out = []
        for title, eps in sorted(self.series().items()):
            eps = sorted(eps, key=lambda i: (i.season or 1, i.episode or 0))
            started = [idx for idx, e in enumerate(eps) if e.watched or e.progress_seconds > 0]
            if not started:
                out.append(eps[0]); continue
            last = max(started)
            if eps[last].progress_seconds > 0 and not eps[last].watched:
                continue  # 正在看这一集，在继续观看里，不重复推
            if last + 1 < len(eps):
                out.append(eps[last + 1])
        return out

    # ---- 2026-12-23 晚：统计报告/健康检查/随机推荐/历史导出（只学思路自写）----
    def watch_report(self, year=None):
        """观看统计/年度报告（学 Jellyfin Playback Reporting/Jellystat/Tautulli、
        EmbyWrapped/Streamystats、Navidrome 听歌统计）。基于本地 history 事件；
        无历史时如实为 0，不编造。total_progress_seconds 为当前进度合计（估算）。"""
        evs = self.history
        if year:
            evs = [e for e in evs if datetime.fromtimestamp(e.get("ts",0)).year == int(year)]
        by_kind = Counter(e.get("kind","") for e in evs)
        by_month = Counter(datetime.fromtimestamp(e["ts"]).strftime("%Y-%m") for e in evs if e.get("ts"))
        by_hour = Counter(datetime.fromtimestamp(e["ts"]).hour for e in evs if e.get("ts"))
        top = Counter(e.get("title","") for e in evs).most_common(10)
        genres = Counter(e["genre"] for e in evs if e.get("genre")).most_common(5)
        artists = Counter(e["artist"] for e in evs if e.get("artist")).most_common(5)
        watched = [i for i in self.items.values() if i.watched]
        return {"year": year, "events": len(evs),
            "distinct_titles": len({e.get("item_id") for e in evs}),
            "watched_count": len(watched), "total_items": len(self.items),
            "completion_rate": round(len(watched)/len(self.items),3) if self.items else 0.0,
            "total_progress_seconds": sum(i.progress_seconds for i in self.items.values()),
            "by_kind": dict(by_kind), "by_month": dict(sorted(by_month.items())),
            "peak_hour": by_hour.most_common(1)[0][0] if by_hour else None,
            "top_titles": [{"title":t,"events":c} for t,c in top],
            "top_genres": [{"genre":g,"events":c} for g,c in genres],
            "top_artists": [{"artist":a,"events":c} for a,c in artists],
            "favorites": sum(1 for i in self.items.values() if i.favorite),
            "note": "基于本地播放历史事件；总进度为当前进度合计估算，非精确观看时长"}
    def episode_gaps(self):
        """缺集检查：同剧同季集号不连续处（学 MediaClinic 健康表思路）。"""
        gaps=[]
        for title, eps in sorted(self.series().items()):
            by_season={}
            for e in eps:
                nums=list(range(e.episode or 0,(e.episode_end or e.episode or 0)+1))
                by_season.setdefault(e.season or 1,set()).update(n for n in nums if n)
            for season, nums in sorted(by_season.items()):
                if nums:
                    missing=[n for n in range(min(nums),max(nums)+1) if n not in nums]
                    if missing: gaps.append({"title":title,"season":season,"missing":missing})
        return gaps
    def health_check(self):
        """媒体健康检查（学 MediaClinic 缺海报/NFO 表、Jellyscope 死存储、
        Kodi 缺失条目）：只报告不删不改文件。"""
        items=list(self.items.values())
        def brief(i): return {"id":i.id,"title":i.display,"path":i.path,"size":i.size}
        missing=[brief(i) for i in items if not Path(i.path).exists()]
        zero=[brief(i) for i in items if Path(i.path).exists() and i.size==0]
        no_sub=[brief(i) for i in items if i.kind in ("movie","episode") and not i.subtitles]
        no_poster=[brief(i) for i in items if not i.poster]
        no_year=[brief(i) for i in items if i.kind=="movie" and not i.year]
        no_meta=[brief(i) for i in items if i.kind in ("movie","episode") and not i.genre and not i.plot]
        dead=sorted([brief(i) for i in items if not i.watched and not i.progress_seconds],
                    key=lambda x:-x["size"])[:10]
        gaps=self.episode_gaps(); dups=self.duplicates()
        penalty=min(100, len(missing)*10+len(zero)*10+len(gaps)*5+len(dups)*3
                    +(len(no_sub)*2 if items else 0))
        return {"score": max(0,100-penalty), "total": len(items),
            "missing_files": missing, "zero_byte": zero,
            "missing_subtitles": no_sub, "missing_poster": no_poster,
            "missing_year": no_year, "missing_metadata": no_meta,
            "episode_gaps": gaps, "duplicate_groups": len(dups),
            "unwatched_largest": dead,
            "note": "字幕缺失=无外挂字幕（内封字幕无法用标准库探测，不冒充）；只报告不删"}
    MOODS={"轻松":["喜剧","comedy","动画","animation","家庭"],"燃":["动作","action","冒险","adventure","战争"],
           "怀旧":[],"伤感":["剧情","drama","爱情","romance"],"烧脑":["悬疑","科幻","sci","thriller","犯罪"],
           "恐怖":["恐怖","horror","惊悚"]}
    def shuffle_pick(self, count=5, kind=None, unwatched_only=False, favorite_only=False,
                     mood=None, seed=None):
        """随机推荐/心情选片（学 Navidrome 智能/随机歌单、Infuse/Plex shuffle、
        mpv --shuffle）。mood 按 genre 关键词过滤；怀旧=年份<=2010；无匹配时
        如实回退全库随机并在 note 说明，不假装懂心情。"""
        pool=list(self.items.values())
        if kind: pool=[i for i in pool if i.kind==kind]
        if unwatched_only: pool=[i for i in pool if not i.watched]
        if favorite_only: pool=[i for i in pool if i.favorite]
        note="随机推荐"
        if mood:
            if mood=="怀旧":
                hit=[i for i in pool if i.year and i.year<=2010]
            else:
                kws=self.MOODS.get(mood,[mood.lower()])
                hit=[i for i in pool if any(k.lower() in (i.genre+" "+i.title).lower() for k in kws)]
            if hit: pool=hit; note=f"心情「{mood}」按类型/年份匹配 {len(hit)} 条中随机"
            else: note=f"心情「{mood}」无类型匹配（多因无 genre 元数据），回退全库随机"
        rng=random.Random(seed)
        rng.shuffle(pool)
        return {"items": pool[:max(0,int(count))], "pool": len(pool), "note": note}
    def export_history(self, dest, fmt="csv"):
        """播放历史导出（学 Jellydash/Tautulli CSV 导出）。"""
        dest=Path(dest)
        if fmt=="json":
            dest.write_text(json.dumps(self.history,ensure_ascii=False,indent=2),encoding="utf-8")
        else:
            with dest.open("w",newline="",encoding="utf-8-sig") as f:
                w=csv.writer(f); w.writerow(["time","title","kind","action","seconds","genre","artist","item_id"])
                for e in self.history:
                    w.writerow([datetime.fromtimestamp(e.get("ts",0)).isoformat(timespec="seconds"),
                        e.get("title",""),e.get("kind",""),e.get("action",""),e.get("seconds",0),
                        e.get("genre",""),e.get("artist",""),e.get("item_id","")])
        return dest
    def stats(self):
        c = self.categories()
        c["collections"] = len(self.collections)
        c["duplicate_groups"] = len(self.duplicates())
        c["size_bytes"] = sum(i.size for i in self.items.values())
        c["roots"] = list(self.roots)
        return c

def format_seconds(s):
    s = int(s or 0); h, m, sec = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"

def build_play_command(path, start_seconds=0, player=None, platform=None, which=None):
    """构造系统播放器命令（诚实降级）。优先 mpv/vlc 支持续播，否则系统默认打开。"""
    platform = platform or sys.platform
    which = which or shutil.which
    start = max(0, int(start_seconds or 0))
    candidates = [player] if player else ["mpv", "vlc", "mpv.exe", "vlc.exe"]
    for cand in candidates:
        exe = which(cand)
        if exe or (player and os.path.sep in cand):
            exe = exe or cand; base = Path(cand).name.lower()
            if "mpv" in base:
                argv = [exe] + ([f"--start={start}"] if start else []) + [str(path)]
                return {"argv": argv, "player": "mpv", "supports_resume": bool(start), "note": "mpv 支持 --start 续播" if start else "mpv 播放"}
            if "vlc" in base:
                argv = [exe] + ([f"--start-time={start}"] if start else []) + [str(path)]
                return {"argv": argv, "player": "vlc", "supports_resume": bool(start), "note": "VLC 支持 --start-time 续播" if start else "VLC 播放"}
            return {"argv": [exe, str(path)], "player": base, "supports_resume": False, "note": "指定播放器不支持已知续播参数，从头播放"}
    if platform.startswith("win"):
        return {"argv": ["cmd", "/c", "start", "", str(path)], "player": "系统默认", "supports_resume": False,
                "note": "未找到 mpv/VLC，用系统默认播放器打开，无法保证续播到秒；装 mpv 可续播"}
    if platform == "darwin":
        return {"argv": ["open", str(path)], "player": "系统默认", "supports_resume": False,
                "note": "未找到 mpv/VLC，用系统默认播放器打开，无法保证续播到秒；装 mpv 可续播"}
    opener = which("xdg-open") or "xdg-open"
    return {"argv": [opener, str(path)], "player": "系统默认", "supports_resume": False,
            "note": "未找到 mpv/VLC，用系统默认播放器打开，无法保证续播到秒；装 mpv 可续播"}

def play_item(lib, item_id, player=None, dry_run=False, runner=None):
    it = lib.items[item_id]
    if not Path(it.path).exists():
        raise FileNotFoundError(f"文件不存在: {it.path}")
    cmd = build_play_command(it.path, start_seconds=it.progress_seconds, player=player)
    it.last_played_at = time.time(); lib._record(it, "play", it.progress_seconds); lib.save()
    if not dry_run:
        (runner or (lambda argv: subprocess.Popen(argv)))(cmd["argv"])
    cmd["item"] = it.display; cmd["resume_at"] = it.progress_seconds; cmd["dry_run"] = dry_run
    return cmd
