import sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mediacore.core import (MediaLibrary, parse_filename, poster_placeholder,
    build_play_command, play_item, format_seconds, parse_nfo)

class TestParse(unittest.TestCase):
    def test_movie_year_quality(self):
        r=parse_filename("流浪地球2 (2023) 1080p BluRay x265.mkv")
        self.assertEqual(r["title"],"流浪地球2"); self.assertEqual(r["year"],2023); self.assertEqual(r["kind"],"movie")
    def test_episode_sxxexx(self):
        r=parse_filename("繁花 S01E05 720p.mp4")
        self.assertEqual((r["title"],r["season"],r["episode"],r["kind"]),("繁花",1,5,"episode"))
    def test_episode_chinese(self):
        r=parse_filename("三体 第12集.mp4")
        self.assertEqual(r["episode"],12); self.assertEqual(r["kind"],"episode")
    def test_music_artist(self):
        r=parse_filename("周杰伦 - 晴天.flac")
        self.assertEqual((r["artist"],r["title"],r["kind"]),("周杰伦","晴天","music"))
    def test_music_track(self):
        r=parse_filename("03. 夜曲.mp3"); self.assertEqual(r["track"],3)
    def test_poster_placeholder(self):
        p=poster_placeholder("流浪地球2","movie")
        self.assertEqual(p["initial"],"流"); self.assertIn("<svg",p["svg"]); self.assertIn("流浪地球2",p["svg"])
    def test_nfo(self):
        d=parse_nfo("<movie><title>测试片</title><year>2020</year><plot>简介</plot></movie>")
        self.assertEqual(d["title"],"测试片"); self.assertEqual(d["year"],2020)
    def test_format_seconds(self):
        self.assertEqual(format_seconds(3725),"1:02:05"); self.assertEqual(format_seconds(65),"1:05")

class TestLibrary(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
        self.media=root/"media"; self.media.mkdir()
        for name in ["流浪地球2 (2023) 1080p.mkv","繁花 S01E01.mp4","繁花 S01E02.mp4","周杰伦 - 晴天.flac","说明.txt"]:
            (self.media/name).write_bytes(b"x"*100)
        (self.media/"流浪地球2 (2023) 1080p.srt").write_text("字幕",encoding="utf-8")
        self.lib=MediaLibrary(root/"lib.json")
        self.result=self.lib.scan(self.media)
    def tearDown(self): self.tmp.cleanup()
    def test_scan_counts(self):
        self.assertEqual(self.result["added"],4); self.assertEqual(self.result["skipped"],2)  # txt+srt
        c=self.lib.categories(); self.assertEqual((c["movie"],c["episode"],c["music"]),(1,2,1))
    def test_subtitle_sidecar(self):
        m=self.lib.find("流浪地球"); self.assertEqual(len(m.subtitles),1)
    def test_search_and_favorite(self):
        self.assertEqual(len(self.lib.search("繁花")),2)
        self.assertEqual(len(self.lib.search("2023")),1)
        it=self.lib.find("晴天"); self.assertTrue(self.lib.toggle_favorite(it.id))
        self.assertEqual(len(self.lib.list_items(favorite_only=True)),1)
    def test_progress_continue_watched(self):
        it=self.lib.find("流浪地球")
        self.lib.set_progress(it.id,3600,duration=7200)
        self.assertEqual([i.id for i in self.lib.continue_watching()],[it.id])
        self.lib.set_progress(it.id,7000,duration=7200)  # >90%
        self.assertTrue(self.lib.get(it.id).watched); self.assertEqual(self.lib.continue_watching(),[])
    def test_next_episode_and_series(self):
        e1=[i for i in self.lib.list_items(kind="episode") if i.episode==1][0]
        self.assertEqual(self.lib.next_episode(e1.id).episode,2)
        self.assertEqual(len(self.lib.series()["繁花"]),2)
    def test_rescan_preserves_progress(self):
        it=self.lib.find("流浪地球"); self.lib.set_progress(it.id,100,7200); self.lib.toggle_favorite(it.id)
        r=self.lib.scan(self.media); self.assertEqual(r["updated"],4)
        again=self.lib.find("流浪地球")
        self.assertEqual(again.progress_seconds,100); self.assertTrue(again.favorite)
    def test_persistence(self):
        lib2=MediaLibrary(self.lib.store_path); self.assertEqual(len(lib2.items),4)
    def test_remove_missing(self):
        (self.media/"周杰伦 - 晴天.flac").unlink()
        self.assertEqual(self.lib.remove_missing(),1)
    def test_scan_missing_dir(self):
        with self.assertRaises(FileNotFoundError): self.lib.scan("/不存在的目录xyz")

class TestPlayCommand(unittest.TestCase):
    def test_mpv_resume(self):
        c=build_play_command("/a/b.mkv",start_seconds=3720,which=lambda n:"/usr/bin/mpv" if n=="mpv" else None)
        self.assertEqual(c["argv"],["/usr/bin/mpv","--start=3720","/a/b.mkv"]); self.assertTrue(c["supports_resume"])
    def test_vlc_resume(self):
        c=build_play_command("/a/b.mkv",start_seconds=60,which=lambda n:"/usr/bin/vlc" if n=="vlc" else None)
        self.assertIn("--start-time=60",c["argv"])
    def test_fallback_honest(self):
        c=build_play_command("/a/b.mkv",start_seconds=60,platform="linux",which=lambda n:None)
        self.assertFalse(c["supports_resume"]); self.assertIn("无法保证续播",c["note"])
    def test_windows_fallback(self):
        c=build_play_command(r"C:\b.mkv",platform="win32",which=lambda n:None)
        self.assertEqual(c["argv"][:3],["cmd","/c","start"])
    def test_play_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"片 (2024).mp4"; p.write_bytes(b"x")
            lib=MediaLibrary(Path(d)/"lib.json"); lib.scan(d)
            it=lib.find("片"); lib.set_progress(it.id,120,3600)
            cmd=play_item(lib,it.id,dry_run=True)
            self.assertEqual(cmd["resume_at"],120); self.assertTrue(cmd["dry_run"])

if __name__=="__main__":
    unittest.main()

class TestV11(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
        self.media=root/"media"; self.media.mkdir()
        for name in ["繁花 第2季第1集.mp4","繁花 第2季第2集.mp4","繁花 S02E03E04.mp4",
                     "流浪地球2 (2023) 1080p.mkv","流浪地球2 (2023) 2160p.mkv","周杰伦 - 晴天.flac"]:
            (self.media/name).write_bytes(b"x"*200)
        self.lib=MediaLibrary(root/"lib.json"); self.lib.scan(self.media)
    def tearDown(self): self.tmp.cleanup()
    def test_chinese_season_and_multi_episode(self):
        r=parse_filename("繁花 第2季第5集.mp4"); self.assertEqual((r["season"],r["episode"],r["title"]),(2,5,"繁花"))
        r=parse_filename("繁花 S01E01E02.mp4"); self.assertEqual((r["episode"],r["episode_end"]),(1,2))
        eps=sorted(self.lib.list_items(kind="episode"),key=lambda i:i.episode)
        self.assertEqual(eps[-1].display,"繁花 S02E03E04")
    def test_collections_and_m3u(self):
        self.lib.create_collection("周末")
        with self.assertRaises(ValueError): self.lib.create_collection("周末")
        ids=[i.id for i in self.lib.list_items(kind="movie")]
        self.assertEqual(self.lib.collection_add("周末",ids),2)
        self.assertEqual(self.lib.collection_add("周末",ids),0)  # 去重
        self.assertEqual(self.lib.list_collections(),[("周末",2)])
        out=self.lib.export_collection_m3u("周末",Path(self.tmp.name)/"w.m3u")
        self.assertIn("#EXTM3U",out.read_text(encoding="utf-8"))
        self.assertEqual(self.lib.collection_remove("周末",ids[:1]),1)
        lib2=MediaLibrary(self.lib.store_path)  # 持久化
        self.assertEqual(lib2.list_collections(),[("周末",1)])
        self.lib.delete_collection("周末"); self.assertEqual(len(self.lib.items),6)
    def test_duplicates_report_only(self):
        groups=self.lib.duplicates()
        self.assertEqual(len(groups),1); self.assertEqual(len(groups[0]["items"]),2)
        self.assertTrue(all(Path(i.path).exists() for i in groups[0]["items"]))
    def test_up_next(self):
        self.assertEqual([i.episode for i in self.lib.up_next()],[1])  # 没看过推第一集
        eps=sorted(self.lib.list_items(kind="episode"),key=lambda i:i.episode)
        self.lib.mark_watched(eps[0].id,True)
        self.assertEqual([i.episode for i in self.lib.up_next()],[2])
        self.lib.set_progress(eps[1].id,100,3600)  # 正在看第2集，不重复推
        self.assertEqual(self.lib.up_next(),[])

class TestEvening20261223(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); root=Path(self.tmp.name)
        self.media=root/"media"; self.media.mkdir()
        for name in ["繁花 S01E01.mp4","繁花 S01E03.mp4","老片 (1999) 1080p.mkv",
                     "新片 (2024).mkv","周杰伦 - 晴天.flac","空文件 (2020).mp4"]:
            (self.media/name).write_bytes(b"x"*500)
        (self.media/"空文件 (2020).mp4").write_bytes(b"")
        (self.media/"新片 (2024).srt").write_text("字幕",encoding="utf-8")
        (self.media/"新片 (2024).nfo").write_text(
            "<movie><title>新片</title><year>2024</year><genre>喜剧</genre><plot>好笑</plot></movie>",encoding="utf-8")
        self.lib=MediaLibrary(root/"lib.json"); self.lib.scan(self.media)
    def tearDown(self): self.tmp.cleanup()
    def test_report_and_history_persist(self):
        it=self.lib.find("新片"); self.lib.set_progress(it.id,1800,3600)
        self.lib.mark_watched(self.lib.find("老片").id,True)
        r=self.lib.watch_report()
        self.assertGreaterEqual(r["events"],2); self.assertEqual(r["watched_count"],1)
        self.assertTrue(r["top_titles"]); self.assertIsNotNone(r["peak_hour"])
        self.assertEqual(self.lib.watch_report(year=1990)["events"],0)  # 无历史如实0
        lib2=MediaLibrary(self.lib.store_path); self.assertEqual(len(lib2.history),len(self.lib.history))
    def test_health_subs_gaps_zero(self):
        h=self.lib.health_check()
        self.assertEqual(h["episode_gaps"],[{"title":"繁花","season":1,"missing":[2]}])
        self.assertEqual(len(h["zero_byte"]),1)
        sub_titles=[i["title"] for i in h["missing_subtitles"]]
        self.assertNotIn("新片 (2024)",sub_titles); self.assertIn("老片 (1999)",sub_titles)
        self.assertLess(h["score"],100)
        (self.media/"老片 (1999) 1080p.mkv").unlink()
        self.assertEqual(len(self.lib.health_check()["missing_files"]),1)
    def test_shuffle_seed_mood_unwatched(self):
        a=self.lib.shuffle_pick(count=3,seed=42)["items"]
        b=self.lib.shuffle_pick(count=3,seed=42)["items"]
        self.assertEqual([i.id for i in a],[i.id for i in b]); self.assertEqual(len(a),3)
        mood=self.lib.shuffle_pick(count=5,mood="轻松",seed=1)
        self.assertEqual([i.title for i in mood["items"]],["新片"])  # genre喜剧匹配
        old=self.lib.shuffle_pick(count=5,mood="怀旧",seed=1)
        self.assertEqual([i.title for i in old["items"]],["老片"])
        miss=self.lib.shuffle_pick(count=2,mood="恐怖",seed=1)
        self.assertIn("回退",miss["note"])
        self.lib.mark_watched(self.lib.find("新片").id,True)
        un=self.lib.shuffle_pick(count=10,unwatched_only=True,seed=1)["items"]
        self.assertNotIn("新片",[i.title for i in un])
    def test_history_export_csv_json(self):
        self.lib.set_progress(self.lib.find("新片").id,60,3600)
        csvp=self.lib.export_history(Path(self.tmp.name)/"h.csv","csv")
        text=csvp.read_text(encoding="utf-8-sig")
        self.assertIn("time,title,kind,action",text); self.assertIn("新片",text)
        jp=self.lib.export_history(Path(self.tmp.name)/"h.json","json")
        import json as _j; self.assertGreaterEqual(len(_j.loads(jp.read_text(encoding="utf-8"))),1)
