import argparse, json, os, queue, subprocess, sys, threading, time, tkinter as tk, webbrowser, tempfile
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from datetime import datetime
import cleaner_core as c
from pro_features import PRO_FEATURES

HERE=Path(__file__).resolve().parent
ASSETS=HERE.parent/'app'/'assets'
SANDBOX=HERE/'test-artifacts'
T={
 'zh':{'title':'重複檔案整理工具','subtitle':'33 Works  /  Safe Duplicate Cleaner  /  V2.0 開發版','dev':'開發版：掃描唯讀；暫存與還原只允許專屬測試資料夾。','folders':'掃描設定','add':'＋ 資料夾','remove':'移除','primary':'設為主資料夾','protect':'保護資料夾','unprotect':'解除保護','quick':'快速（同大小候選完整 SHA-256）','deep':'深度（所有檔案 SHA-256）','similar':'相似照片（Pro，尚未實作）','scan':'開始 / 重新掃描','pause':'暫停','resume':'繼續','cancel':'取消','all':'全選可整理','invert':'反選','none':'取消全選','toggle':'切換所選','expand':'全部展開','collapse':'全部收合','preview':'批次預覽／安全暫存','restore':'安全還原','export':'匯出本機報告','file':'群組／檔案（勾選）','size':'大小','kind':'類型','date':'修改日期','state':'核對／保護狀態','path':'完整路徑','hash':'複製完整 SHA-256','image':'圖片預覽','open':'開啟檔案','location':'開啟所在位置','dark':'深色','light':'淺色','support':'支持開發','line':'官方 LINE','ready':'請加入至少一個測試資料夾。','busy':'正在掃描，請稍候…','scanned':'已掃描','groups':'重複群組','candidate':'可整理容量','selected':'已勾選','freed':'實際釋放 0 B（同磁碟暫存）','pstate':'保護／保留','kept':'保留','selectedstate':'待暫存','verified':'內容相同','confirm':'確認安全暫存','review':'批次預覽（完整清單，確認後才移動）','cancelled':'已取消。未移動檔案。','restored':'還原結果','error':'操作未完成','done':'安全暫存結果','pro':'Pro 研發中：智慧保留、相似照片、資料夾比對、快取、專案、排程、歷史。未啟用收費。','restore_select':'選擇安全暫存 journal.jsonl','restore_all':'還原全部','restore_one':'還原選取','confirm_restore':'是否還原所選項目？同名不覆蓋。','empty':'沒有可操作的選取。','test_only':'開發版安全限制：只能整理本程式 v2/test-artifacts 下的合成測試資料。','no_image':'目前支援 PNG/GIF/PPM/PGM/JPEG/BMP/TIFF；無法內嵌預覽的格式可手動開啟。','dont_open':'為避免執行未知程式，只允許常見圖片、文字、音訊、影片。','scan_finished':'掃描完成，請選擇要暫存的檔案。','scan_cancel':'掃描取消，沒有修改檔案。','confirm_text':'檔案將移至同磁碟專屬安全暫存區；不會永久刪除、也不代表釋放空間。執行前會重新鎖定並核對 SHA-256，任何錯誤停止後續操作。','main':'主','protected':'保護','no_selection':'先選一個檔案或群組。'},
 'en':{'title':'Safe Duplicate Cleaner','subtitle':'33 Works  /  Safe Duplicate Cleaner  /  V2.0 development','dev':'Development build: read-only scan; moving/restoring is limited to the dedicated synthetic test folder.','folders':'Scan settings','add':'+ Folder','remove':'Remove','primary':'Set primary','protect':'Protect folder','unprotect':'Unprotect','quick':'Quick (full SHA-256 for same-size candidates)','deep':'Deep (SHA-256 for all files)','similar':'Similar photos (Pro, not implemented)','scan':'Scan / rescan','pause':'Pause','resume':'Resume','cancel':'Cancel','all':'Select eligible','invert':'Invert','none':'Clear','toggle':'Toggle selected','expand':'Expand all','collapse':'Collapse all','preview':'Review / quarantine','restore':'Safe restore','export':'Export local report','file':'Group / file (checked)','size':'Size','kind':'Type','date':'Modified','state':'Verification / protection','path':'Full path','hash':'Copy full SHA-256','image':'Image preview','open':'Open file','location':'Open location','dark':'Dark','light':'Light','support':'Support development','line':'Official LINE','ready':'Add at least one test folder.','busy':'Scanning…','scanned':'Files scanned','groups':'Duplicate groups','candidate':'Potential reclaim','selected':'Checked','freed':'Actually freed: 0 B (same-volume vault)','pstate':'Protected / kept','kept':'Keep','selectedstate':'To quarantine','verified':'Identical content','confirm':'Confirm quarantine','review':'Batch preview (full list, no moves before confirmation)','cancelled':'Cancelled; no files moved.','restored':'Restore result','error':'Operation incomplete','done':'Quarantine result','pro':'Pro under development: smart keep, similar photos, folder comparison, caching, projects, scheduling, history. Charging disabled.','restore_select':'Choose vault journal.jsonl','restore_all':'Restore all','restore_one':'Restore selected','confirm_restore':'Restore selected items? Conflicts are never overwritten.','empty':'Nothing selected.','test_only':'Development safeguard: moves/restores restricted to synthetic data beneath this app’s v2/test-artifacts.','no_image':'Preview supports PNG/GIF/PPM/PGM/JPEG/BMP/TIFF; open unpreviewable formats manually.','dont_open':'For safety, only common image, text, audio and video formats can be opened.','scan_finished':'Scan complete. Choose files to quarantine.','scan_cancel':'Scan cancelled. No files modified.','confirm_text':'Files move to a same-volume safety vault. No permanent deletion and no immediate released space. Files are locked and rehashed before movement; an error stops further moves.','main':'Primary','protected':'Protected','no_selection':'Select a file or group first.'}}
# Dev.2 four-section work flow: no operation based on colour alone.
T["zh"].update(dict(subtitle="33 Works  /  Safe Duplicate Cleaner  /  2.0.0-dev.3",sec1="01  掃描設定",sec2="02  掃描結果",sec3="03  批次操作",sec4="04  操作結果及歷史",focus="目前焦點",details="檔案詳細資料",unchecked="未勾選",checked="待暫存 ✓",primarykeep="主保留 · 不移除",protectkeep="受保護 · 不移除",defaultkeep="保留 · 至少一份",inspect="選擇一筆檔案查看資訊",loadphoto="在面板預覽",success="成功",failed="失敗",skipped="跳過",actualfree="實際釋放",history="歷史批次",pending="尚待還原",openjournal="開啟其他回條",result="尚未執行安全暫存",hasprimary="主保留",noprimary="未指定主保留（每組仍保留一份）",selected="已勾選",restore="歷史 / 還原",restoreone="單筆還原…",restorebatch="整批還原…",review="批次預覽｜確認前不移動",preview="批次預覽 / 安全暫存",all="全選可移除",toggle="切換勾選",export="匯出報告",primary="設為主保留",clearprimary="清除主保留",add="+ 掃描資料夾",quick="快速 SHA-256",deep="完整 SHA-256",similar="相似照片 (待開發)",line="LINE",restore_select="選擇 journal.jsonl",applyto="選取歷史批次後還原"))
T["en"].update(dict(subtitle="33 Works  /  Safe Duplicate Cleaner  /  2.0.0-dev.3",sec1="01  Scan settings",sec2="02  Scan results",sec3="03  Batch actions",sec4="04  Results & history",focus="Focused row",details="File details",unchecked="Not checked",checked="To quarantine ✓",primarykeep="PRIMARY · Keep",protectkeep="PROTECTED · Keep",defaultkeep="KEEP · At least one",inspect="Select a file to inspect",loadphoto="Preview in panel",success="Success",failed="Failed",skipped="Skipped",actualfree="Actually freed",history="Batch history",pending="Pending restore",openjournal="Open journal",result="No quarantine operation yet",hasprimary="Primary",noprimary="No primary selected (always keep one copy)",selected="Checked",restore="History / restore",restoreone="Restore one…",restorebatch="Restore batch…",review="Batch preview | no file moves until confirmation",preview="Review / quarantine",all="Select eligible",toggle="Toggle checks",export="Export report",primary="Set primary",clearprimary="Clear primary",add="+ Scan folder",quick="Quick SHA-256",deep="Full SHA-256",similar="Similar photos (planned)",line="LINE",restore_select="Choose journal.jsonl",applyto="Select a history batch to restore"))
class App:
    def __init__(self,root,lang="zh",demo=None):
        self.root=root;self.lang=lang;self.theme="light";self.roots=[];self.primary=None;self.protected=set()
        self.data=None;self.checked=set();self.gids={};self.fids={};self.control=None;self.job=None;self.events=queue.Queue();self.journal=None;self.demo=demo;self.history=[];self.last_result=None;self.history_file=SANDBOX/"dev3-history.json";self.load_history()
        self.root.title("33 Works | Safe Duplicate Cleaner 2.0.0-dev.3");self.root.geometry("1360x860");self.root.minsize(1020,780)
        self.mode=tk.StringVar(value="quick");self.status=tk.StringVar(value=self.tr("ready"));self.summary=tk.StringVar(value="")
        self.build();self.root.after(80,self.poll);self.root.protocol("WM_DELETE_WINDOW",self.on_close)
        if demo:
            self.roots=[str(Path(demo)/"A"),str(Path(demo)/"B")];self.primary=self.roots[0];self.protected={str(Path(demo)/"A"/"protected")};self.draw_folders();self.root.after(300,self.start_scan)
    def on_close(self):
        if self.job:
            if messagebox.askyesno(self.tr("cancel"),self.tr("confirm_text"),parent=self.root):self.cancel();self.status.set(self.tr("cancel")+"…")
            return
        self.root.destroy()
    def tr(self,k):return T[self.lang].get(k,k)
    def error(self,x):messagebox.showerror(self.tr("error"),str(x),parent=self.root)
    def theme_style(self):
        dark=self.theme=="dark"
        self.palette=dict(bg="#101923" if dark else "#eef2f6",fg="#eaf1f9" if dark else "#192c3c",card="#192735" if dark else "#ffffff",muted="#a9bbca" if dark else "#526878",border="#37505e" if dark else "#d5e0e8",accent="#49b4af" if dark else "#06786d",check="#24493f" if dark else "#e0f7e8",checkfg="#b9f3d2" if dark else "#15492b",protect="#233540" if dark else "#eff3f8",focus="#377dc2" if dark else "#125ea8")
        p=self.palette;self.root.configure(bg=p["bg"]);s=ttk.Style(self.root);s.theme_use("clam")
        font="Microsoft JhengHei UI" if os.name=="nt" else "TkDefaultFont"
        s.configure(".",font=(font,10),background=p["bg"],foreground=p["fg"],bordercolor=p["border"],lightcolor=p["border"],darkcolor=p["border"])
        s.configure("TFrame",background=p["bg"]);s.configure("Card.TFrame",background=p["card"]);s.configure("Card.TLabel",background=p["card"],foreground=p["fg"])
        s.configure("TLabel",background=p["bg"],foreground=p["fg"])
        s.configure("Title.TLabel",font=(font,21,"bold"),foreground=p["accent"])
        s.configure("Sub.TLabel",font=(font,10),foreground=p["muted"])
        s.configure("Section.TLabel",font=(font,12,"bold"),background=p["card"],foreground=p["accent"])
        s.configure("Detail.TLabel",font=(font,10),background=p["card"],foreground=p["muted"])
        s.configure("Metric.TLabel",font=(font,12,"bold"),background=p["card"],foreground=p["fg"])
        s.configure("Accent.TButton",background="#08796d",foreground="white",font=(font,10,"bold"),padding=(10,6))
        s.map("Accent.TButton",background=[("active","#056258"),("disabled","#7f9090")])
        s.configure("TButton",padding=(7,4),background=p["card"],foreground=p["fg"])
        s.map("TButton",background=[("active",p["border"]),("disabled",p["bg"])])
        s.configure("TRadiobutton",background=p["card"],foreground=p["fg"])
        s.configure("Treeview",background=p["card"],fieldbackground=p["card"],foreground=p["fg"],rowheight=26,borderwidth=0)
        s.configure("Treeview.Heading",font=(font,10,"bold"),background=p["protect"],foreground=p["fg"],padding=(5,5))
        s.map("Treeview",background=[("selected",p["focus"])],foreground=[("selected","white")])
    def section(self,key,expand=False):
        f=ttk.Frame(self.root,style="Card.TFrame",padding=(12,6));row={"sec1":2,"sec2":3,"sec3":4,"sec4":5}[key];f.grid(row=row,column=0,sticky="nsew" if expand else "ew",padx=14,pady=(0,6))
        ttk.Label(f,text=self.tr(key),style="Section.TLabel").pack(anchor="w",pady=(0,5))
        return f
    def build(self):
        for w in self.root.winfo_children():w.destroy()
        self.theme_style();self.gids={};self.fids={};p=self.palette;self.root.grid_columnconfigure(0,weight=1);self.root.grid_rowconfigure(3,weight=1)
        top=ttk.Frame(self.root,padding=(14,6));top.grid(row=0,column=0,sticky="ew")
        try:
            raw=tk.PhotoImage(file=str(ASSETS/'33works-logo.png'));scale=max(1,int(max(raw.width(),raw.height())/54));self.logo=raw.subsample(scale,scale)
            ttk.Label(top,image=self.logo).pack(side="left",padx=(0,10))
        except tk.TclError:pass
        title=ttk.Frame(top);title.pack(side="left",fill="x",expand=True)
        ttk.Label(title,text=self.tr("title"),style="Title.TLabel").pack(anchor="w")
        ttk.Label(title,text=self.tr("subtitle"),style="Sub.TLabel").pack(anchor="w")
        ttk.Button(top,text="EN / 繁中",command=self.change_lang).pack(side="right",padx=3)
        ttk.Button(top,text=self.tr("dark" if self.theme=="light" else "light"),command=self.change_theme).pack(side="right",padx=3)
        ttk.Button(top,text=self.tr("line"),command=lambda:webbrowser.open("https://lin.ee/Pr5T1EH")).pack(side="right",padx=3)
        ttk.Button(top,text=self.tr("support"),command=self.support).pack(side="right",padx=3)
        ttk.Label(self.root,text=self.tr("dev"),foreground=p["accent"],padding=(15,0,0,3)).grid(row=1,column=0,sticky="w")
        settings=self.section("sec1");sc=ttk.Frame(settings,style="Card.TFrame");sc.pack(fill="x")
        src=ttk.Frame(sc,style="Card.TFrame");src.pack(side="left",fill="x",expand=True,padx=(0,10))
        self.folderbox=tk.Listbox(src,height=2,selectmode="extended",bg=p["bg"],fg=p["fg"],selectbackground=p["focus"],selectforeground="white",highlightthickness=1,highlightbackground=p["border"],relief="flat",font=("Microsoft JhengHei UI",10))
        self.folderbox.pack(fill="x");self.protection_text=tk.StringVar()
        ttk.Label(src,textvariable=self.protection_text,style="Detail.TLabel",wraplength=620).pack(anchor="w",pady=(2,0))
        f=ttk.Frame(sc,style="Card.TFrame");f.pack(side="right",anchor="n")
        self.buttons=[]
        items=[("add",self.add),("remove",self.remove),("primary",self.set_primary),("clearprimary",self.clear_primary),("protect",self.protect),("unprotect",self.unprotect)]
        for n,(key,fun) in enumerate(items):
            b=ttk.Button(f,text=self.tr(key),command=fun);b.grid(row=n//3,column=n%3,sticky="ew",padx=2,pady=2);self.buttons.append(b)
        action=ttk.Frame(settings,style="Card.TFrame");action.pack(fill="x",pady=(3,0))
        for value in ("quick","deep","similar"):ttk.Radiobutton(action,text=self.tr(value),value=value,variable=self.mode).pack(side="left",padx=(1,5))
        self.scanbutton=ttk.Button(action,text=self.tr("scan"),style="Accent.TButton",command=self.start_scan);self.scanbutton.pack(side="left",padx=(5,2))
        self.pausebutton=ttk.Button(action,text=self.tr("pause"),command=self.pause);self.pausebutton.pack(side="left",padx=2)
        ttk.Button(action,text=self.tr("cancel"),command=self.cancel).pack(side="left",padx=2)
        self.bar=ttk.Progressbar(action,mode="determinate",length=95);self.bar.pack(side="right",fill="x",expand=True,padx=6)
        # Main results: expandable group tree and an explicit local preview inspector.
        results=self.section("sec2",True)
        summaryrow=ttk.Frame(results,style="Card.TFrame");summaryrow.pack(fill="x",pady=(0,5))
        ttk.Label(summaryrow,textvariable=self.summary,style="Metric.TLabel").pack(side="left",fill="x",expand=True)
        for k,fn in [("expand",lambda:self.open_all(True)),("collapse",lambda:self.open_all(False))]:
            ttk.Button(summaryrow,text=self.tr(k),command=fn).pack(side="right",padx=2)
        split=ttk.Frame(results,style="Card.TFrame");split.pack(fill="both",expand=True);split.columnconfigure(0,weight=1);split.columnconfigure(1,weight=0,minsize=245);split.rowconfigure(0,weight=1)
        center=ttk.Frame(split,style="Card.TFrame");center.grid(row=0,column=0,sticky="nsew")
        self.tree=ttk.Treeview(center,columns=("size","kind","date","state","path"),selectmode="extended",height=5)
        self.tree.heading("#0",text=self.tr("file"),command=lambda:self.sort("name"));self.tree.column("#0",width=235,minwidth=170,stretch=False)
        for col,w in [("size",75),("kind",65),("date",125),("state",175),("path",390)]:
            self.tree.heading(col,text=self.tr(col),command=lambda col=col:self.sort(col));self.tree.column(col,width=w,minwidth=52,stretch=col=="path")
        v=ttk.Scrollbar(center,orient="vertical",command=self.tree.yview);h=ttk.Scrollbar(center,orient="horizontal",command=self.tree.xview);self.tree.configure(yscrollcommand=v.set,xscrollcommand=h.set)
        center.rowconfigure(0,weight=1);center.columnconfigure(0,weight=1);self.tree.grid(row=0,column=0,sticky="nsew");v.grid(row=0,column=1,sticky="ns");h.grid(row=1,column=0,sticky="ew")
        self.tree.tag_configure("checked",background=p["check"],foreground=p["checkfg"]);self.tree.tag_configure("protected",background=p["protect"],foreground=p["fg"])
        self.tree.bind("<<TreeviewOpen>>",self.tree_open);self.tree.bind("<space>",lambda e:self.toggle());self.tree.bind("<Double-Button-1>",self.double_click);self.tree.bind("<<TreeviewSelect>>",self.show_focus)
        inspector=ttk.Frame(split,style="Card.TFrame",padding=(10,0));inspector.grid(row=0,column=1,sticky="nsew")
        ttk.Label(inspector,text=self.tr("details"),style="Section.TLabel").pack(anchor="w")
        self.focus_text=tk.StringVar(value=self.tr("inspect"));ttk.Label(inspector,textvariable=self.focus_text,style="Detail.TLabel",wraplength=240,justify="left").pack(anchor="w",fill="x",pady=(2,3))
        self.photo_label=ttk.Label(inspector,text="",style="Card.TLabel",anchor="center");self.photo_label.pack(fill="both",expand=True)
        ibar=ttk.Frame(inspector,style="Card.TFrame");ibar.pack(fill="x")
        for n,(k,fn) in enumerate([("loadphoto",self.preview_in_panel),("hash",self.copy_hash),("image",self.image),("open",self.open_file),("location",self.location)]):
            ttk.Button(ibar,text=self.tr(k),command=fn).grid(row=n//2,column=n%2,sticky="ew",padx=1,pady=1)
        ibar.columnconfigure(0,weight=1);ibar.columnconfigure(1,weight=1)
        # Batch options are visually separated from scanning and result history.
        batch=self.section("sec3");tools=ttk.Frame(batch,style="Card.TFrame");tools.pack(fill="x")
        for key,fun in [("all",self.select_all),("invert",self.invert),("none",self.clear),("toggle",self.toggle),("export",self.export)]:
            ttk.Button(tools,text=self.tr(key),command=fun).pack(side="left",padx=2)
        ttk.Button(tools,text=self.tr("preview"),command=self.review,style="Accent.TButton").pack(side="right",padx=2)
        ttk.Label(tools,text=self.tr("checked"),style="Detail.TLabel").pack(side="right",padx=5)
        out=self.section("sec4");metrics=ttk.Frame(out,style="Card.TFrame");metrics.pack(fill="x")
        self.result_text=tk.StringVar(value=self.format_result());ttk.Label(metrics,textvariable=self.result_text,style="Metric.TLabel").pack(side="left")
        hist=ttk.Frame(out,style="Card.TFrame");hist.pack(fill="x",pady=(5,0))
        self.historytree=ttk.Treeview(hist,columns=("status","failed","skipped","remaining"),show="tree headings",height=2,selectmode="browse")
        self.historytree.heading("#0",text=self.tr("history"));self.historytree.column("#0",width=275,stretch=True)
        self.historytree.heading("status",text=self.tr("success"));self.historytree.column("status",width=85,stretch=False)
        self.historytree.heading("failed",text=self.tr("failed"));self.historytree.column("failed",width=64,stretch=False)
        self.historytree.heading("skipped",text=self.tr("skipped"));self.historytree.column("skipped",width=65,stretch=False)
        self.historytree.heading("remaining",text=self.tr("pending"));self.historytree.column("remaining",width=105,stretch=False)
        self.historytree.pack(side="left",fill="x",expand=True);vs=ttk.Scrollbar(hist,command=self.historytree.yview);vs.pack(side="left",fill="y");self.historytree.configure(yscrollcommand=vs.set)
        restoretools=ttk.Frame(hist,style="Card.TFrame");restoretools.pack(side="right",padx=(8,0))
        ttk.Button(restoretools,text=self.tr("restoreone"),command=lambda:self.restore_dialog("one")).grid(row=0,column=0,padx=2,pady=1)
        ttk.Button(restoretools,text=self.tr("restorebatch"),command=lambda:self.restore_dialog("batch")).grid(row=0,column=1,padx=2,pady=1)
        ttk.Button(restoretools,text=self.tr("restore"),command=self.restore_dialog).grid(row=1,column=0,padx=2,pady=1)
        ttk.Button(restoretools,text=self.tr("openjournal"),command=lambda:self.restore_dialog(force_file=True)).grid(row=1,column=1,padx=2,pady=1)
        ttk.Label(self.root,textvariable=self.status,padding=(15,0,0,5),style="Sub.TLabel").grid(row=6,column=0,sticky="ew")
        self.draw_folders();self.render();self.draw_history()
        if self.job:self.set_busy(True)
    def clear_primary(self):
        if self.job:return
        self.primary=None;self.invalidate();self.draw_folders()
    def load_history(self):
        try:
            if self.history_file.is_file() and not self.history_file.is_symlink():
                for x in json.loads(self.history_file.read_text(encoding="utf8")):
                    j=x.get("journal")
                    if j and c.inside(j,SANDBOX) and Path(j).name=="journal.jsonl":self.history.append(x)
            if self.history:self.journal=self.history[-1]["journal"]
        except (OSError,ValueError,TypeError):self.history=[]
    def persist_history(self):
        SANDBOX.mkdir(parents=True,exist_ok=True)
        tmp=self.history_file.with_suffix(".tmp")
        with open(tmp,"w",encoding="utf8") as f:
            json.dump(self.history,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        os.replace(tmp,self.history_file)
    def format_result(self):
        r=self.last_result
        if not r:return self.tr("result")+"   |   "+self.tr("actualfree")+": 0 B"
        return f"{self.tr('success')}: {r.get('success',0)}     {self.tr('failed')}: {r.get('failed',0)}     {self.tr('skipped')}: {r.get('skipped',0)}     {self.tr('actualfree')}: 0 B"
    def draw_history(self):
        if not hasattr(self,"historytree"):return
        self.historytree.delete(*self.historytree.get_children())
        for i,x in enumerate(self.history):
            remain="?"
            try:remain=sum(os.path.isfile(c.io_path(v["stored"])) for v in c.journal_items(x["journal"]))
            except (OSError,c.SafetyError,ValueError):pass
            self.historytree.insert("","end",iid=str(i),text=x.get("when","")+"  ·  "+Path(x["journal"]).parent.name[:8],values=(x.get("moved",0),x.get("failed",int(bool(x.get("error")))),x.get("skipped",0),remain))
        if self.history:
            last=str(len(self.history)-1);self.historytree.selection_set(last);self.historytree.see(last)
        self.result_text.set(self.format_result())
    def show_focus(self,event=None):
        if not hasattr(self,"focus_text"):return
        self.photo_label.configure(image="",text="");self.photo_label.image=None
        i=self.tree.focus()
        if i in self.fids:
            e=self.fids[i];g=self.gids[self.tree.parent(i)]
            self.focus_text.set(self.tr("focus")+": "+Path(e.path).name+"\n"+self.item_status(g,e)+"  |  "+c.sizefmt(e.size)+"\nSHA-256: "+e.sha[:16]+"…")
        elif i in self.gids:
            g=self.gids[i];self.focus_text.set(self.tr("focus")+": "+self.group_label(g)+"\nSHA-256: "+g.sha[:16]+"…")
        else:self.focus_text.set(self.tr("inspect"))
    def preview_in_panel(self):
        e=self.selected_entry()
        if not e:return
        try:
            im=self.preview_photo(e.path);factor=max(1,(max(im.width(),im.height())+189)//190);im=im.subsample(factor,factor)
            self.photo_label.configure(image=im,text="");self.photo_label.image=im
        except Exception as ex:self.photo_label.configure(image="",text=str(ex));self.photo_label.image=None
    def change_lang(self):
        self.lang="en" if self.lang=="zh" else "zh"
        if not self.job:self.status.set(self.tr("scan_finished" if self.data else "ready"))
        self.build()
    def change_theme(self):self.theme="dark" if self.theme=="light" else "light";self.build()
    def support(self):
        # Only open the existing link on explicit click; no purchase or checkout.
        webbrowser.open("https://payment.ecpay.com.tw/QuickCollect/PayData?UV8kunudvpag0i8o5BpVheak%2blji826yhTg%2f3%2bI2iDo%3d")
    def draw_folders(self):
        self.folderbox.delete(0,"end");self.protection_text.set((self.tr("hasprimary")+": "+Path(self.primary).name if self.primary else self.tr("noprimary"))+"  |  "+self.tr("protected")+": "+(" | ".join(Path(x).name for x in sorted(self.protected)) or "—"))
        for p in self.roots:self.folderbox.insert("end",f"{'['+self.tr('main')+'] ' if p==self.primary else ''}{'['+self.tr('protected')+'] ' if p in self.protected else ''}{p}")
    def invalidate(self):self.data=None;self.checked.clear();self.render()
    def add(self):
        if self.job:return
        p=filedialog.askdirectory(parent=self.root)
        if p:
            try:p=c.safe_path(p)
            except Exception as e:self.error(e);return
            if p not in self.roots:self.roots.append(p);self.invalidate();self.draw_folders()
    def remove(self):
        for i in sorted(self.folderbox.curselection(),reverse=True):
            p=self.roots.pop(i);self.protected.discard(p)
        if self.primary not in self.roots:self.primary=None
        self.invalidate();self.draw_folders()
    def set_primary(self):
        ids=self.folderbox.curselection()
        if ids:self.primary=self.roots[ids[0]];self.invalidate();self.draw_folders()
    def protect(self):
        ids=self.folderbox.curselection()
        if ids:self.protected.update(self.roots[i] for i in ids)
        else:
            p=filedialog.askdirectory(parent=self.root)
            if p:
                try:self.protected.add(c.safe_path(p))
                except Exception as e:self.error(e)
        self.invalidate();self.draw_folders()
    def unprotect(self):
        ids=self.folderbox.curselection()
        if ids:
            for i in ids:self.protected.discard(self.roots[i])
        elif self.protected:
            w=tk.Toplevel(self.root);w.title(self.tr("unprotect"));w.geometry("780x260");lb=tk.Listbox(w,selectmode="extended");lb.pack(fill="both",expand=True);items=sorted(self.protected)
            for p in items:lb.insert("end",p)
            def apply():
                for i in lb.curselection():self.protected.discard(items[i])
                w.destroy();self.invalidate();self.draw_folders()
            ttk.Button(w,text=self.tr("unprotect"),command=apply).pack(pady=6);return
        self.invalidate();self.draw_folders()
    def set_busy(self,b):
        for w in self.buttons+[self.scanbutton]:w.configure(state="disabled" if b else "normal")
    def start_scan(self):
        if self.job:return
        if not self.roots:self.error(self.tr("ready"));return
        if self.mode.get()=="similar":self.error(self.tr("similar"));return
        self.invalidate();self.control=c.Control();self.status.set(self.tr("busy"));self.bar.configure(value=0)
        roots=self.roots[:];primary=self.primary;protected=list(self.protected);mode=self.mode.get();self.set_busy(True)
        def work():
            try:
                data=c.scan(roots,primary,protected,mode,self.control,lambda *a:self.events.put(("progress",a)))
                self.events.put(("scan_done",data))
            except c.Cancelled:self.events.put(("cancelled",None))
            except Exception as e:self.events.put(("error",str(e)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start()
    def pause(self):
        if not self.job or not self.control:return
        if self.control.pause.is_set():self.control.pause.clear();self.pausebutton.configure(text=self.tr("pause"))
        else:self.control.pause.set();self.pausebutton.configure(text=self.tr("resume"))
    def cancel(self):
        if self.control:self.control.stop.set();self.control.pause.clear()
    def poll(self):
        try:
            while True:
                key,val=self.events.get_nowait()
                if key=="progress":
                    phase,n,i,total=val;self.status.set(f"{phase} | {n:,} | {i:,}/{total:,}");self.bar.configure(value=(100*i/total if total else 0))
                elif key=="move_progress":self.status.set(f"{self.tr('selectedstate')}: {val}")
                else:
                    self.job=None;self.control=None;self.set_busy(False);self.pausebutton.configure(text=self.tr("pause"))
                    if key=="scan_done":
                        self.data=val;self.bar.configure(value=100);self.render();self.status.set(f"{self.tr('scan_finished')} | {val.seconds:.2f}s | {self.tr('skipped')}: {val.skipped}")
                        if self.demo and os.environ.get("LUMEN_GUI_TEST")=="1": self.root.after(200,self.demo_test)
                    elif key=="cancelled":self.status.set(self.tr("scan_cancel"))
                    elif key=="move_done":
                        self.journal=val["journal"];self.last_result={"success":val["moved"],"failed":val.get("failed",int(bool(val["error"]))),"skipped":val.get("skipped",0)}
                        self.history.append({"journal":self.journal,"moved":val["moved"],"when":datetime.now().strftime("%Y-%m-%d %H:%M"),"error":val["error"],"failed":val.get("failed",int(bool(val["error"]))),"skipped":val.get("skipped",0)});self.persist_history();self.invalidate();self.draw_history();self.status.set(self.tr("done")+"  |  "+self.format_result());messagebox.showinfo(self.tr("done"),self.format_result(),parent=self.root)
                    else:self.last_result={"success":0,"failed":1,"skipped":0};self.draw_history();self.error(val);self.status.set(self.tr("error"))
        except queue.Empty:pass
        self.root.after(80,self.poll)
    def render(self):
        self.tree.delete(*self.tree.get_children());self.gids={};self.fids={}
        if self.data:
            for i,g in enumerate(self.data.groups):
                iid=f"g{i}";self.gids[iid]=g;self.tree.insert("","end",iid=iid,text=self.group_label(g),values=(c.sizefmt(g.size),str(len(g.files)),"",self.tr("verified"),g.sha[:12]+"…"),tags=("checked",) if any(e.path in self.checked for e in g.files) else ())
                self.tree.insert(iid,"end",iid=iid+"_placeholder",text="…")
        self.refresh_summary()
    def group_label(self,g):
        n=sum(e.path in self.checked for e in g.files);return f"[{'x' if n else ' '}] {len(g.files)} × {Path(g.files[0].path).name}  ({n})"
    def render_children(self,iid):
        g=self.gids[iid]
        if iid+"_placeholder" in self.tree.get_children(iid):
            self.tree.delete(iid+"_placeholder")
            for j,e in enumerate(g.files):
                f=f"{iid}_f{j}";self.fids[f]=e
                self.tree.insert(iid,"end",iid=f,text=self.file_label(e),values=(c.sizefmt(e.size),Path(e.path).suffix,datetime.fromtimestamp(e.mtime_ns/1e9).strftime("%Y-%m-%d %H:%M"),self.item_status(g,e),e.path),tags=self.item_tags(e))
    def file_label(self,e):return f"[{'x' if e.path in self.checked else ' '}] {Path(e.path).name}"
    def item_tags(self,e):return ("checked",) if e.path in self.checked else ("protected",) if e.protected else ()
    def item_status(self,g,e):
        if self.primary and c.inside(e.path,self.primary):return (self.tr("main")+" + "+self.tr("protected")+" · "+self.tr("kept")) if any(c.inside(e.path,r) for r in self.protected) else self.tr("primarykeep")
        if e.protected:return self.tr("protectkeep")
        if e.path in self.checked:return self.tr("checked")
        return self.tr("defaultkeep") if e==g.files[0] else self.tr("unchecked")
    def tree_open(self,_): 
        iid=self.tree.focus()
        if iid in self.gids:self.render_children(iid)
    def double_click(self,event):
        iid=self.tree.identify_row(event.y)
        if iid in self.gids:self.render_children(iid)
    def open_all(self,open_):
        if self.job:return
        for iid in self.gids:
            if open_:self.render_children(iid)
            self.tree.item(iid,open=open_)
    def refresh_checks(self):
        for iid,g in self.gids.items():
            self.tree.item(iid,text=self.group_label(g),tags=("checked",) if any(e.path in self.checked for e in g.files) else ())
            for f in self.tree.get_children(iid):
                e=self.fids.get(f)
                if e:self.tree.item(f,text=self.file_label(e),values=(c.sizefmt(e.size),Path(e.path).suffix,datetime.fromtimestamp(e.mtime_ns/1e9).strftime("%Y-%m-%d %H:%M"),self.item_status(g,e),e.path),tags=self.item_tags(e))
        self.refresh_summary()
    def refresh_summary(self):
        d=self.data
        self.summary.set(f"{self.tr('scanned')}: {d.files:,}   {self.tr('groups')}: {len(d.groups):,}   {self.tr('candidate')}: {c.sizefmt(sum(g.size*len(c.eligible(g)) for g in d.groups))}   {self.tr('selected')}: {len(self.checked):,}" if d else "")
    def select_all(self):
        if self.data and not self.job:self.checked=set().union(*(c.eligible(g) for g in self.data.groups));self.refresh_checks()
    def invert(self):
        if self.data and not self.job:self.checked=set().union(*(c.eligible(g) for g in self.data.groups))-self.checked;self.refresh_checks()
    def clear(self):self.checked.clear();self.refresh_checks()
    def toggle(self):
        if not self.data or self.job:return
        for i in self.tree.selection():
            if i in self.gids:
                g=self.gids[i];e=c.eligible(g)
                if e<=self.checked:self.checked.difference_update(e)
                else:self.checked.discard(g.files[0].path);self.checked.update(e)
            elif i in self.fids:
                e=self.fids[i];g=self.gids[self.tree.parent(i)]
                if e.path in self.checked:self.checked.remove(e.path)
                elif not e.protected and any(x.path not in self.checked and x.path!=e.path for x in g.files):self.checked.add(e.path)
        self.refresh_checks()
    def sort(self,col):
        if not self.data or self.job:return
        k={"name":lambda g:Path(g.files[0].path).name,"size":lambda g:g.size,"kind":lambda g:Path(g.files[0].path).suffix,"date":lambda g:g.files[0].mtime_ns,"state":lambda g:sum(e.protected for e in g.files),"path":lambda g:g.files[0].path}[col]
        rev=getattr(self,"sortkey",None)==col and not getattr(self,"reverse",False);self.sortkey=col;self.reverse=rev;self.data.groups.sort(key=k,reverse=rev);self.render()
    def selected_entry(self):
        i=self.tree.focus()
        if i in self.fids:return self.fids[i]
        if i in self.gids:return self.gids[i].files[0]
        self.error(self.tr("no_selection"));return None
    def copy_hash(self):
        e=self.selected_entry()
        if e:self.root.clipboard_clear();self.root.clipboard_append(e.sha)
    def preview_photo(self,path):
        c.safe_path(path)
        suffix=Path(path).suffix.lower()
        if suffix in (".png",".gif",".ppm",".pgm"):
            im=tk.PhotoImage(file=c.io_path(path))
            factor=max(1,(max(im.width(),im.height())+719)//720)
            return im.subsample(factor,factor)
        if os.name!="nt" or suffix not in (".jpg",".jpeg",".bmp",".tif",".tiff"):
            raise ValueError(self.tr("no_image"))
        if os.stat(c.io_path(path)).st_size>80*1024*1024:raise ValueError("Preview file exceeds 80 MiB")
        # Existing Windows GDI+ only; explicit user preview. Temporary PNG is not uploaded or retained.
        ps=r"""$ErrorActionPreference='Stop';Add-Type -AssemblyName System.Drawing;
        $src=[System.Drawing.Image]::FromFile($env:LUMEN_PREVIEW_SOURCE);
        try {
          if ([long]$src.Width*$src.Height -gt 40000000) {throw 'Image too large for preview'}
          $ratio=[Math]::Min(1.0,720.0/[Math]::Max($src.Width,$src.Height));
          $w=[Math]::Max(1,[int]($src.Width*$ratio));$h=[Math]::Max(1,[int]($src.Height*$ratio));
          $bmp=New-Object System.Drawing.Bitmap($w,$h);$g=[System.Drawing.Graphics]::FromImage($bmp);
          try {$g.DrawImage($src,0,0,$w,$h);$bmp.Save($env:LUMEN_PREVIEW_THUMB,[System.Drawing.Imaging.ImageFormat]::Png)}
          finally {$g.Dispose();$bmp.Dispose()}
        }finally{$src.Dispose()}"""
        with tempfile.TemporaryDirectory(prefix="33works-preview-") as d:
            thumb=str(Path(d)/"preview.png");env=os.environ.copy();env["LUMEN_PREVIEW_SOURCE"]=path;env["LUMEN_PREVIEW_THUMB"]=thumb
            subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",ps],env=env,check=True,capture_output=True,timeout=15,creationflags=0x08000000)
            return tk.PhotoImage(file=thumb)
    def image(self):
        e=self.selected_entry()
        if not e:return
        try:
            im=self.preview_photo(e.path)
            w=tk.Toplevel(self.root);w.title(Path(e.path).name);lbl=ttk.Label(w,image=im);lbl.image=im;lbl.pack(padx=12,pady=12)
        except Exception as ex:self.error(self.tr("no_image")+"\n"+str(ex))
    def open_file(self):
        e=self.selected_entry()
        if not e:return
        if Path(e.path).suffix.lower() not in {".png",".jpg",".jpeg",".gif",".bmp",".webp",".txt",".mp3",".wav",".mp4",".mkv",".mov",".pdf"}:self.error(self.tr("dont_open"));return
        try:c.safe_path(e.path);os.startfile(e.path)
        except Exception as ex:self.error(ex)
    def location(self):
        e=self.selected_entry()
        if e:
            try:c.safe_path(e.path);subprocess.Popen(["explorer.exe","/select,",e.path])
            except Exception as ex:self.error(ex)
    def ensure_demo_scope(self,roots):
        if not all(c.inside(p,SANDBOX) for p in roots):raise c.SafetyError(self.tr("test_only"))
    def review(self):
        if self.job or not self.data or not self.checked:self.error(self.tr("empty"));return
        try:plan=c.validate_selection(self.data,self.checked);self.ensure_demo_scope(self.data.roots)
        except Exception as e:self.error(e);return
        w=tk.Toplevel(self.root);w.title(self.tr("review"));w.geometry("1050x620")
        ttk.Label(w,text=self.tr("review"),style="Title.TLabel",padding=12).pack(anchor="w");ttk.Label(w,text=self.tr("confirm_text"),wraplength=1000,padding=12).pack(anchor="w")
        f=ttk.Frame(w,padding=12);f.pack(fill="both",expand=True);tree=ttk.Treeview(f,columns=("size","sha"),show="tree headings");tree.heading("#0",text=self.tr("path"));tree.heading("size",text=self.tr("size"));tree.heading("sha",text="SHA-256");tree.column("#0",width=650);tree.column("size",width=90);tree.column("sha",width=360)
        vs=ttk.Scrollbar(f,command=tree.yview);tree.configure(yscrollcommand=vs.set);tree.pack(side="left",fill="both",expand=True);vs.pack(side="right",fill="y")
        for g,m,k in plan:
            for e in m:tree.insert("","end",text=e.path,values=(c.sizefmt(e.size),e.sha))
        ttk.Button(w,text=self.tr("confirm"),style="Accent.TButton",command=lambda:(w.destroy(),self.move())).pack(side="right",padx=12,pady=10)
        ttk.Button(w,text=self.tr("cancel"),command=w.destroy).pack(side="right",padx=4,pady=10);w.transient(self.root);w.grab_set()
    def move(self):
        if self.job:return
        try:self.ensure_demo_scope(self.data.roots)
        except Exception as ex:self.error(ex);return
        data=self.data;selected=set(self.checked);self.control=c.Control();self.set_busy(True)
        def work():
            try:self.events.put(("move_done",c.quarantine(data,selected,self.control,lambda n:self.events.put(("move_progress",n)))))
            except Exception as ex:self.events.put(("error",str(ex)))
        self.job=threading.Thread(target=work,daemon=True);self.job.start()
    def restore_dialog(self,mode=None,force_file=False):
        if self.job:return
        selected=self.historytree.selection() if hasattr(self,"historytree") else ()
        p=(self.history[int(selected[0])]["journal"] if selected else self.journal) if not force_file else None
        p=p or filedialog.askopenfilename(title=self.tr("restore_select"),filetypes=[("journal","journal.jsonl")],parent=self.root)
        if not p:return
        try:
            self.ensure_demo_scope([p])
            try:items=c.journal_items(p)
            except c.SafetyError as ex:
                if "incomplete final record" not in str(ex):raise
                # Explicit confirmation; repair validates entire prefix + durable plan
                # and retained files, preserves original journal under unique name.
                msg=("偵測到紀錄尾端未完整寫入。是否只驗證並修復可證明的尾端？原紀錄會完整保留，這一步不移動檔案。" if self.lang=="zh" else "An incomplete final journal record was found. Validate/repair only the torn tail, retaining a byte-identical journal backup? No file moves.")
                if not messagebox.askyesno(self.tr("restore"),msg,parent=self.root):return
                with open(c.io_path(p),"rb") as jf:raw=jf.read()
                cut=raw.rfind(b"\n")+1
                valid=c._read_journal(p,raw[:cut])
                self.ensure_demo_scope([p]+[v["original"] for v in valid])
                result=c.repair_torn_final_record(p)
                messagebox.showinfo(self.tr("restored"),str(result),parent=self.root)
                items=c.journal_items(p)
            self.ensure_demo_scope([p]+[v["original"] for v in items])
        except Exception as e:self.error(e);return
        w=tk.Toplevel(self.root);w.title(self.tr("restore"));w.geometry("980x480");tree=ttk.Treeview(w,columns=("stored",),selectmode="extended");tree.heading("#0",text=self.tr("path"));tree.heading("stored",text="Vault");tree.column("#0",width=600);tree.column("stored",width=350);tree.pack(fill="both",expand=True,padx=8,pady=8)
        lookup={}
        for i,v in enumerate(items):
            if os.path.exists(c.io_path(v["stored"])):lookup[str(i)]=v["stored"];tree.insert("","end",iid=str(i),text=v["original"],values=(v["stored"],))
        def go(all_):
            paths=None if all_ else {lookup[i] for i in tree.selection()}
            if not all_ and not paths:return
            if messagebox.askyesno(self.tr("restore"),self.tr("confirm_restore"),parent=w):
                try:r=c.restore(p,paths);self.last_result={"success":r["restored"],"failed":len(r["errors"]),"skipped":len(r["conflicts"])};messagebox.showinfo(self.tr("restored"),self.format_result()+"\n"+str(r),parent=w);w.destroy();self.invalidate();self.draw_history()
                except Exception as ex:self.error(ex)
        if mode!="one":ttk.Button(w,text=self.tr("restore_all"),command=lambda:go(True)).pack(side="right",padx=12,pady=8)
        if mode!="batch":ttk.Button(w,text=self.tr("restore_one"),command=lambda:go(False)).pack(side="right",padx=4,pady=8)
    def export(self):
        if not self.data:self.error(self.tr("empty"));return
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("JSON","*.json")],parent=self.root)
        if path:
            try:
                with open(path,"x",encoding="utf8") as f:json.dump(self.data.report(),f,indent=2,ensure_ascii=False)
            except Exception as ex:self.error(ex)
    def demo_test(self):
        # Actual GUI event/selection validation. Do not silently move on preview.
        self.select_all();self.open_all(True);self.root.update_idletasks()
        result={"groups_displayed":len(self.tree.get_children()),"checked":len(self.checked),"all_groups":len(self.data.groups)}
        assert result["groups_displayed"]==result["all_groups"] and result["checked"]>0
        self.invert();assert not self.checked;self.select_all();self.review()
        result["review_open"]=any(isinstance(w,tk.Toplevel) for w in self.root.winfo_children())
        (Path(self.demo)/"gui-test.json").write_text(json.dumps(result,indent=2),encoding="utf8")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--lang",choices=("zh","en"),default="zh");p.add_argument("--demo");a=p.parse_args()
    root=tk.Tk();app=App(root,a.lang,a.demo);root.mainloop()

