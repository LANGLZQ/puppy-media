"""中文 tkinter 界面：清爽配色、无广告/会员弹窗。海报为占位色块（无联网刮削）。"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from .core import MediaLibrary, format_seconds, play_item

BG="#f4f7f7"; ACCENT="#2f6f6a"; CARD="#ffffff"; MUTED="#6b7a7a"

class MediaApp:
    def __init__(self, root, store=None):
        self.root=root; self.lib=MediaLibrary(store); self.current=[]
        root.title("🐶 小狗影音库"); root.geometry("980x640"); root.configure(bg=BG)
        top=tk.Frame(root,bg=BG); top.pack(fill="x",padx=14,pady=10)
        tk.Label(top,text="🐶 小狗影音库",font=("",18,"bold"),bg=BG,fg=ACCENT).pack(side="left")
        tk.Label(top,text="本地电影 · 剧集 · 音乐（无广告）",bg=BG,fg=MUTED).pack(side="left",padx=10)
        bar=tk.Frame(root,bg=BG); bar.pack(fill="x",padx=14)
        tk.Button(bar,text="📁 扫描文件夹入库",command=self.scan,bg=ACCENT,fg="white",relief="flat",padx=12,pady=6).pack(side="left")
        self.kind=tk.StringVar(value="全部")
        ttk.Combobox(bar,textvariable=self.kind,values=["全部","电影","剧集","音乐","收藏","继续观看","下一集","随机推荐"],width=10,state="readonly").pack(side="left",padx=8)
        self.kind.trace_add("write",lambda *a:self.refresh())
        self.query=tk.StringVar()
        e=tk.Entry(bar,textvariable=self.query,width=28); e.pack(side="left",padx=4)
        e.bind("<Return>",lambda ev:self.refresh())
        tk.Button(bar,text="搜索",command=self.refresh,relief="flat",padx=10,pady=5).pack(side="left")
        self.status=tk.Label(bar,text="",bg=BG,fg=MUTED); self.status.pack(side="left",padx=10)
        body=tk.Frame(root,bg=BG); body.pack(fill="both",expand=True,padx=14,pady=10)
        self.listbox=tk.Listbox(body,font=("",12),bg=CARD,relief="flat",activestyle="none",selectbackground="#d9ebe8")
        self.listbox.pack(side="left",fill="both",expand=True)
        self.listbox.bind("<<ListboxSelect>>",lambda ev:self.show_detail())
        self.listbox.bind("<Double-Button-1>",lambda ev:self.play())
        side=tk.Frame(body,bg=CARD,width=300); side.pack(side="right",fill="y",padx=(10,0)); side.pack_propagate(False)
        self.poster=tk.Label(side,text="影",font=("",64,"bold"),bg="#2f6f6a",fg="#e6f2f0",height=4)
        self.poster.pack(fill="x",padx=12,pady=12)
        self.detail=tk.Label(side,text="选择左侧条目查看详情\n双击播放",bg=CARD,fg=MUTED,justify="left",wraplength=270)
        self.detail.pack(fill="x",padx=12)
        btns=tk.Frame(side,bg=CARD); btns.pack(fill="x",padx=12,pady=12)
        tk.Button(btns,text="▶ 播放/续播",command=self.play,bg=ACCENT,fg="white",relief="flat",pady=6).pack(fill="x",pady=3)
        tk.Button(btns,text="★ 收藏/取消",command=self.fav,relief="flat",pady=6).pack(fill="x",pady=3)
        tk.Button(btns,text="✓ 标记看完",command=self.watched,relief="flat",pady=6).pack(fill="x",pady=3)
        tk.Button(btns,text="📊 观看报告/健康检查",command=self.report,relief="flat",pady=6).pack(fill="x",pady=3)
        prog=tk.Frame(side,bg=CARD); prog.pack(fill="x",padx=12)
        tk.Label(prog,text="记录进度（秒）：",bg=CARD,fg=MUTED).pack(side="left")
        self.prog_entry=tk.Entry(prog,width=10); self.prog_entry.pack(side="left")
        tk.Button(prog,text="保存",command=self.save_progress,relief="flat").pack(side="left",padx=4)
        self.refresh()
    def scan(self):
        d=filedialog.askdirectory(title="选择媒体文件夹")
        if not d: return
        try:
            r=self.lib.scan(d)
            self.status.config(text=f"新增 {r['added']} · 共 {r['total']} 条")
        except Exception as ex: messagebox.showerror("扫描失败",str(ex))
        self.refresh()
    def refresh(self):
        kmap={"电影":"movie","剧集":"episode","音乐":"music"}
        q=self.query.get().strip()
        if q: items=self.lib.search(q)
        elif self.kind.get()=="收藏": items=self.lib.list_items(favorite_only=True)
        elif self.kind.get()=="继续观看": items=self.lib.continue_watching()
        elif self.kind.get()=="下一集": items=self.lib.up_next()
        elif self.kind.get()=="随机推荐": items=self.lib.shuffle_pick(count=10,unwatched_only=True)["items"]
        else: items=self.lib.list_items(kind=kmap.get(self.kind.get()))
        self.current=items; self.listbox.delete(0,"end")
        icons={"movie":"🎬","episode":"📺","music":"🎵"}
        for i in items:
            fav="★ " if i.favorite else ""
            prog=f"  · {format_seconds(i.progress_seconds)}" if i.progress_seconds and not i.watched else ("  · 已看完" if i.watched else "")
            self.listbox.insert("end",f"{icons.get(i.kind,'')} {fav}{i.display}{prog}")
        c=self.lib.categories()
        self.status.config(text=f"共 {c['total']} · 电影{c['movie']} 剧集{c['episode']} 音乐{c['music']} 继续{c['continue']} 合集{len(self.lib.collections)}")
    def selected(self):
        sel=self.listbox.curselection()
        return self.current[sel[0]] if sel and sel[0]<len(self.current) else None
    def show_detail(self):
        i=self.selected()
        if not i: return
        ph=i.placeholder or {}
        self.poster.config(text=ph.get("initial","影"),bg=ph.get("bg",ACCENT),fg=ph.get("fg","white"))
        lines=[i.display,f"类型：{ph.get('label',i.kind)}",f"文件：{i.path}"]
        if i.genre: lines.append(f"类型标签：{i.genre}")
        if i.plot: lines.append(f"简介：{i.plot[:200]}")
        if i.subtitles: lines.append(f"字幕：{len(i.subtitles)} 个外挂字幕")
        if i.progress_seconds: lines.append(f"进度：{format_seconds(i.progress_seconds)}（播放将续播）")
        lines.append("注：海报为本地占位生成，未联网刮削；播放调用系统播放器。")
        self.detail.config(text="\n".join(lines))
    def play(self):
        i=self.selected()
        if not i: return
        try:
            cmd=play_item(self.lib,i.id)
            self.status.config(text=f"{cmd['player']} 播放中 · {cmd['note']}")
        except Exception as ex: messagebox.showerror("播放失败",str(ex))
    def fav(self):
        i=self.selected()
        if i: self.lib.toggle_favorite(i.id); self.refresh()
    def watched(self):
        i=self.selected()
        if i: self.lib.mark_watched(i.id,True); self.refresh()
    def report(self):
        r=self.lib.watch_report(); h=self.lib.health_check()
        messagebox.showinfo("观看报告 / 健康检查",
            f"历史事件 {r['events']} · 看过 {r['distinct_titles']} 部 · 已看完 {r['watched_count']}/{r['total_items']}\n"
            f"总进度约 {format_seconds(r['total_progress_seconds'])}（估算）\n"
            f"健康分 {h['score']}/100 · 缺外挂字幕 {len(h['missing_subtitles'])} · 缺集 {len(h['episode_gaps'])} 处 · 文件不存在 {len(h['missing_files'])}")
    def save_progress(self):
        i=self.selected()
        if not i: return
        try: self.lib.set_progress(i.id,float(self.prog_entry.get())); self.refresh()
        except ValueError: messagebox.showwarning("提示","请输入秒数，如 3720")

def run_gui(store=None):
    root=tk.Tk(); MediaApp(root,store=store); root.mainloop(); return 0
