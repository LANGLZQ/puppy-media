import argparse, json, sys
from .core import MediaLibrary, build_play_command, format_seconds, play_item, VERSION

def _print_items(items):
    if not items: print("（空）"); return
    for i in items:
        fav="★" if i.favorite else " "
        prog=f" 进度{format_seconds(i.progress_seconds)}" if i.progress_seconds else ""
        watched=" 已看完" if i.watched else ""
        print(f"{fav} [{i.kind}] {i.display}  id={i.id}{prog}{watched}\n    {i.path}")

def main(argv=None):
    p=argparse.ArgumentParser(prog="puppy-media",description="小狗影音库：本地电影/剧集/音乐库（无广告，无会员）")
    p.add_argument("--store",help="库文件路径（默认 ~/.puppy-media/library.json）")
    p.add_argument("--version",action="version",version=f"puppy-media {VERSION}")
    sub=p.add_subparsers(dest="cmd")
    s=sub.add_parser("scan",help="扫描目录入库"); s.add_argument("path"); s.add_argument("--kind",choices=["movie","episode","music"])
    l=sub.add_parser("list",help="列出"); l.add_argument("--kind",choices=["movie","episode","music"]); l.add_argument("--favorite",action="store_true"); l.add_argument("--sort",default="title",choices=["title","year","added","recent"])
    q=sub.add_parser("search",help="搜索"); q.add_argument("query")
    sub.add_parser("continue",help="继续观看")
    sub.add_parser("stats",help="统计")
    f=sub.add_parser("fav",help="收藏/取消收藏（id或标题）"); f.add_argument("target")
    pr=sub.add_parser("progress",help="记录进度秒数"); pr.add_argument("target"); pr.add_argument("seconds",type=float); pr.add_argument("--duration",type=float)
    w=sub.add_parser("watched",help="标记看完"); w.add_argument("target"); w.add_argument("--undo",action="store_true")
    pl=sub.add_parser("play",help="用系统播放器播放（续播）"); pl.add_argument("target"); pl.add_argument("--player"); pl.add_argument("--dry-run",action="store_true",help="只打印命令不执行")
    sub.add_parser("clean",help="移除已不存在文件的条目")
    sub.add_parser("collections",help="列出合集"); sub.add_parser("dup",help="多版本/重复报告（只报告不删）")
    sub.add_parser("next",help="下一集推荐")
    cc=sub.add_parser("collection-create"); cc.add_argument("name")
    cd=sub.add_parser("collection-delete"); cd.add_argument("name")
    for nm in ("collection-add","collection-remove"):
        q=sub.add_parser(nm); q.add_argument("name"); q.add_argument("targets",nargs="+",help="id或标题")
    cl=sub.add_parser("collection-list"); cl.add_argument("name")
    ce=sub.add_parser("collection-export"); ce.add_argument("name"); ce.add_argument("dest",help=".m3u 路径")
    rp=sub.add_parser("report",help="观看统计/年度报告"); rp.add_argument("--year",type=int)
    sub.add_parser("health",help="媒体健康检查（缺字幕/海报/缺集/死文件，只报告）")
    sh=sub.add_parser("shuffle",help="随机推荐/心情选片"); sh.add_argument("--count",type=int,default=5)
    sh.add_argument("--kind",choices=["movie","episode","music"]); sh.add_argument("--unwatched",action="store_true")
    sh.add_argument("--favorite",action="store_true"); sh.add_argument("--mood",help="轻松/燃/怀旧/伤感/烧脑/恐怖或自定义关键词")
    sh.add_argument("--seed",type=int); sh.add_argument("--export",help="同时导出 M3U 路径")
    hi=sub.add_parser("history",help="播放历史（--export 导出 CSV/JSON）")
    hi.add_argument("--export"); hi.add_argument("--format",choices=["csv","json"],default="csv"); hi.add_argument("--limit",type=int,default=20)
    sub.add_parser("gui",help="打开图形界面")
    args=p.parse_args(argv)
    if not args.cmd or args.cmd=="gui":
        from .gui import run_gui; return run_gui(store=args.store)
    lib=MediaLibrary(args.store)
    try:
        if args.cmd=="scan":
            r=lib.scan(args.path,kind_hint=args.kind)
            print(f"扫描完成：新增 {r['added']}，更新 {r['updated']}，跳过非媒体 {r['skipped']}，库中共 {r['total']} 条")
        elif args.cmd=="list": _print_items(lib.list_items(kind=args.kind,favorite_only=args.favorite,sort=args.sort))
        elif args.cmd=="search": _print_items(lib.search(args.query))
        elif args.cmd=="continue": _print_items(lib.continue_watching())
        elif args.cmd=="stats": print(json.dumps(lib.stats(),ensure_ascii=False,indent=2))
        elif args.cmd=="clean": print(f"已移除 {lib.remove_missing()} 条失效条目")
        elif args.cmd=="collections":
            for n,c in lib.list_collections(): print(f"📚 {n}（{c} 条）")
            if not lib.list_collections(): print("（暂无合集，collection-create 新建）")
        elif args.cmd=="collection-create": print("已建合集",lib.create_collection(args.name))
        elif args.cmd=="collection-delete": lib.delete_collection(args.name); print("已删合集（不删媒体）",args.name)
        elif args.cmd in ("collection-add","collection-remove"):
            ids=[]
            for t in args.targets:
                it=lib.find(t)
                if not it: print(f"未找到：{t}",file=sys.stderr); return 1
                ids.append(it.id)
            n=lib.collection_add(args.name,ids) if args.cmd=="collection-add" else lib.collection_remove(args.name,ids)
            print(f"{'加入' if args.cmd=='collection-add' else '移出'} {args.name}：{n} 条")
        elif args.cmd=="collection-list": _print_items(lib.collection_items(args.name))
        elif args.cmd=="collection-export": print("已导出 M3U",lib.export_collection_m3u(args.name,args.dest))
        elif args.cmd=="report":
            r=lib.watch_report(year=args.year)
            print(json.dumps(r,ensure_ascii=False,indent=2))
            print(f"总进度约 {format_seconds(r['total_progress_seconds'])}（{r['note']}）")
        elif args.cmd=="health":
            h=lib.health_check()
            print(f"健康分 {h['score']}/100 共{h['total']}条 缺失文件{len(h['missing_files'])} 零字节{len(h['zero_byte'])} 缺外挂字幕{len(h['missing_subtitles'])} 缺海报{len(h['missing_poster'])} 缺年份{len(h['missing_year'])} 缺元数据{len(h['missing_metadata'])} 重复组{h['duplicate_groups']}")
            for g in h["episode_gaps"]: print(f"缺集：{g['title']} 第{g['season']}季 缺 {g['missing']}")
            for i in h["missing_subtitles"][:20]: print(f"  缺字幕 {i['title']}")
            for i in h["missing_files"]: print(f"  文件不存在 {i['title']} {i['path']}")
            print(h["note"])
        elif args.cmd=="shuffle":
            r=lib.shuffle_pick(count=args.count,kind=args.kind,unwatched_only=args.unwatched,
                               favorite_only=args.favorite,mood=args.mood,seed=args.seed)
            print(r["note"],f"（池 {r['pool']} 条）"); _print_items(r["items"])
            if args.export and r["items"]:
                lines=["#EXTM3U"]+[f"#EXTINF:-1,{i.display}\n{i.path}" for i in r["items"]]
                open(args.export,"w",encoding="utf-8").write("\n".join(lines)+"\n"); print("已导出 M3U",args.export)
        elif args.cmd=="history":
            if args.export: print("已导出历史",lib.export_history(args.export,args.format),f"共{len(lib.history)}条")
            else:
                for e in lib.history[-args.limit:]: print(e.get("action"),e.get("title"),format_seconds(e.get("seconds",0)))
                print(f"历史共 {len(lib.history)} 条")
        elif args.cmd=="next":
            items=lib.up_next(); _print_items(items); print(f"下一集推荐 {len(items)} 部剧")
        elif args.cmd=="dup":
            groups=lib.duplicates()
            for g in groups:
                print(f"多版本组 {g['items'][0].display} 共{len(g['items'])}个文件 多占{g['wasted_bytes']}B")
                for i in g["items"]: print(f"    {i.size}B {i.path}")
            print(f"多版本/重复 {len(groups)} 组（只报告，不自动删文件）")
        else:
            it=lib.find(args.target)
            if not it: print(f"未找到：{args.target}",file=sys.stderr); return 1
            if args.cmd=="fav": print(f"{'已收藏 ★' if lib.toggle_favorite(it.id) else '已取消收藏'}：{it.display}")
            elif args.cmd=="progress":
                lib.set_progress(it.id,args.seconds,args.duration)
                print(f"进度已记录：{it.display} @ {format_seconds(it.progress_seconds)}"+("（已看完）" if it.watched else ""))
            elif args.cmd=="watched":
                lib.mark_watched(it.id,not args.undo); print(f"{it.display}：{'未看' if args.undo else '已看完'}")
            elif args.cmd=="play":
                cmd=play_item(lib,it.id,player=args.player,dry_run=args.dry_run)
                print(f"播放：{cmd['item']}（{cmd['player']}，续播点 {format_seconds(cmd['resume_at'])}）")
                print("命令："," ".join(cmd["argv"])); print(cmd["note"])
    except (FileNotFoundError,KeyError,ValueError) as e:
        print(f"错误：{e}",file=sys.stderr); return 1
    return 0

if __name__=="__main__":
    raise SystemExit(main())
