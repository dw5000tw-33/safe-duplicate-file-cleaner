"""33 Works V2 development core. All operations local; no permanent delete."""
from __future__ import annotations
import ctypes, hashlib, json, os, stat, threading, time, uuid, re
from collections import defaultdict
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass, asdict
from pathlib import Path
from ctypes import wintypes

VERSION = "2.0.0-dev.3"
VAULT = ".33works-safe-vault"
REPARSE = 0x400
CHUNK = 1024*1024
class SafetyError(Exception): pass
class Cancelled(Exception): pass
class JournalWriteError(SafetyError): pass
def normal(p):
    p=os.fspath(p)
    if p.startswith("\\\\?\\UNC\\"):p="\\\\"+p[8:]
    elif p.startswith("\\\\?\\"):p=p[4:]
    return os.path.abspath(p)
def pathkey(p):return os.path.normcase(normal(p))
def io_path(p):
    return winlong(normal(p)) if os.name=="nt" else os.fspath(p)
def inside(p, root):
    try: return os.path.commonpath([pathkey(p), pathkey(root)]) == pathkey(root)
    except ValueError: return False
def iso(): return time.strftime("%Y-%m-%dT%H:%M:%S%z")
def sizefmt(n):
    for unit in ("B","KiB","MiB","GiB","TiB"):
        if n<1024 or unit=="TiB":return f"{n:.1f} {unit}" if unit!="B" else f"{int(n)} B"
        n/=1024
def safe_attrs(p):
    s=os.lstat(io_path(p))
    if stat.S_ISLNK(s.st_mode) or getattr(s,"st_file_attributes",0)&REPARSE:
        raise SafetyError("symbolic link / reparse point")
    return s
def forbidden(p):
    p=normal(p)
    if os.name=="nt":
        drive=os.path.splitdrive(p)[0]
        if not drive or drive.startswith("\\\\") or ctypes.windll.kernel32.GetDriveTypeW(drive+"\\")!=3:
            raise SafetyError("only fixed local drives are permitted in this prototype")
        if p==normal(drive+"\\"): raise SafetyError("whole-drive root is not permitted")
        for key in ("WINDIR","ProgramFiles","ProgramFiles(x86)","ProgramData","OneDrive","OneDriveCommercial","OneDriveConsumer","LOCALAPPDATA","APPDATA"):
            v=os.environ.get(key)
            if v and inside(p,v): raise SafetyError("system/app-data/cloud folder")
        # Exclude known cloud folder names, system folders and the safety vault.
        for part in Path(p).parts[1:]:
            if part.lower() in ("onedrive","dropbox","google drive","icloud drive","$recycle.bin","system volume information","windows") or part.lower().startswith("onedrive - "):raise SafetyError("system/cloud folder")
    return p
def safe_path(p, *, vault=False):
    p=forbidden(p)
    pieces=Path(p).parts
    if not vault and VAULT.lower() in [x.lower() for x in pieces]:raise SafetyError("vault excluded")
    cur=Path(pieces[0])
    for part in pieces[1:]:
        cur=cur/part
        safe_attrs(cur)
    return p
def signature(s):
    return (int(s.st_dev),int(s.st_ino),int(s.st_size),int(s.st_mtime_ns),int(s.st_ctime_ns))
def file_stat(p):
    s=safe_attrs(p)
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise SafetyError("not a regular single-link file")
    if Path(p).suffix.lower() in (".lnk",".url",".website"):raise SafetyError("shortcut excluded")
    return s
class Control:
    def __init__(self): self.stop=threading.Event();self.pause=threading.Event()
    def check(self):
        while self.pause.is_set():
            if self.stop.wait(.1):raise Cancelled()
        if self.stop.is_set():raise Cancelled()
def digest(f,control=None):
    h=hashlib.sha256()
    while True:
        if control:control.check()
        b=f.read(CHUNK)
        if not b:break
        h.update(b)
    return h.hexdigest()
@dataclass(frozen=True)
class Entry:
    path:str
    root:str
    size:int
    mtime_ns:int
    sha:str
    identity:tuple
    protected:bool
@dataclass
class Group:
    sha:str
    size:int
    files:list[Entry]
@dataclass
class Scan:
    roots:list[str]
    primary:str
    protected:list[str]
    groups:list[Group]
    files:int
    errors:list[dict]
    seconds:float
    skipped:int
    mode:str
    def report(self):
        return {"version":VERSION,"mode":self.mode,"files":self.files,"groups":[asdict(g) for g in self.groups],"skipped":self.skipped,"errors":self.errors,"seconds":self.seconds,"note":"Local report may contain confidential file paths; do not publish raw logs."}
def scan(roots,primary=None,protected=(),mode="quick",control=None,progress=None):
    if mode not in ("quick","deep"):raise ValueError("similar-photo analysis is not implemented")
    t=time.monotonic();control=control or Control();roots=list({pathkey(p):safe_path(p) for p in roots}.values())
    if not roots:raise SafetyError("choose at least one folder")
    if any(not os.path.isdir(io_path(p)) for p in roots):raise SafetyError("folder required")
    primary_explicit=primary is not None
    primary=safe_path(primary or roots[0])
    if not any(inside(primary,r) for r in roots):raise SafetyError("primary must be scanned")
    protected=list(dict.fromkeys(safe_path(p) for p in protected))
    if primary_explicit and primary not in protected:protected.append(primary)
    errors=[];seen=set();buckets=defaultdict(list);n=0;skip=0
    def err(p,e):
        nonlocal skip
        skip+=1
        if len(errors)<1000:errors.append({"path":str(p),"error":type(e).__name__,"message":str(e)})
    stack=[(r,r) for r in reversed(roots)]
    dirs=set()
    while stack:
        control.check();root,d=stack.pop()
        if pathkey(d) in dirs:continue
        dirs.add(pathkey(d))
        try:
            safe_path(d)
            with os.scandir(io_path(d)) as it:
                for e in it:
                    control.check()
                    p=normal(e.path)
                    try:
                        if e.name.lower()==VAULT.lower():continue
                        s=safe_attrs(p)
                        if stat.S_ISDIR(s.st_mode):
                            forbidden(p);stack.append((root,p));continue
                        if pathkey(p) in seen:continue
                        seen.add(pathkey(p))
                        if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:raise SafetyError("nonregular or hardlink excluded")
                        if Path(p).suffix.lower() in (".lnk",".url",".website"):raise SafetyError("shortcut excluded")
                        forbidden(p)
                        buckets[s.st_size].append((p,root,signature(s)))
                        n+=1
                        if progress and (n%200==0):progress("enumerating",n,0,0)
                    except Cancelled:raise
                    except (OSError,SafetyError) as ex:err(p,ex)
        except Cancelled:raise
        except (OSError,SafetyError) as ex:err(d,ex)
    candidates=sum(len(v) for v in buckets.values() if mode=="deep" or len(v)>1);count=0;groups=[]
    for length,rows in buckets.items():
        control.check()
        if len(rows)<2 and mode=="quick":continue
        hashes=defaultdict(list)
        for p,root,expected in rows:
            control.check()
            try:
                safe_path(p)
                with open(io_path(p),"rb") as f:
                    a=os.fstat(f.fileno())
                    if signature(a)!=expected or a.st_nlink!=1:raise SafetyError("changed since enumeration")
                    sha=digest(f,control)
                    b=os.fstat(f.fileno())
                if signature(a)!=signature(b) or signature(file_stat(p))!=expected:raise SafetyError("changed while hashing")
                hashes[sha].append(Entry(p,root,length,a.st_mtime_ns,sha,expected,any(inside(p,r) for r in protected)))
            except Cancelled:raise
            except (OSError,SafetyError) as ex:err(p,ex)
            count+=1
            if progress and (count%100==0 or count==candidates):progress("hashing",n,count,candidates)
        for sha,items in hashes.items():
            if len(items)>1:
                items.sort(key=lambda e:(not e.protected,not inside(e.path,primary),e.path))
                groups.append(Group(sha,length,items))
    groups.sort(key=lambda g:(-(len(g.files)-1)*g.size,g.sha))
    return Scan(roots,primary,protected,groups,n,errors,time.monotonic()-t,skip,mode)

def eligible(group):
    # One default kept item, even when no protected copy exists.
    return {e.path for e in group.files[1:] if not e.protected}
def validate_selection(data,selected):
    selected={pathkey(p) for p in selected};known={pathkey(e.path) for g in data.groups for e in g.files}
    if not selected<=known:raise SafetyError("unknown selection")
    plan=[]
    for g in data.groups:
        move=[e for e in g.files if pathkey(e.path) in selected]
        keep=[e for e in g.files if pathkey(e.path) not in selected]
        if move:
            if not keep:raise SafetyError("at least one copy must remain")
            if any(e.protected or any(inside(e.path,p) for p in data.protected) for e in move):raise SafetyError("protected file")
            plan.append((g,move,keep))
    return plan

# Windows handle-based rename. Open with read/DELETE access, share READ only:
# other writers/deleters cannot change an opened source or kept copy.
if os.name=="nt":
    import msvcrt
    k32=ctypes.WinDLL("kernel32",use_last_error=True)
    k32.CreateFileW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
    k32.CreateFileW.restype=wintypes.HANDLE
    k32.CloseHandle.argtypes=[wintypes.HANDLE]
    k32.SetFileInformationByHandle.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD]
    k32.SetFileInformationByHandle.restype=wintypes.BOOL
    class RenameInfo(ctypes.Structure):
        _fields_=[("ReplaceIfExists",wintypes.BOOL),("RootDirectory",wintypes.HANDLE),("FileNameLength",wintypes.DWORD),("FileName",ctypes.c_wchar*1)]
def winlong(p):
    return p if p.startswith("\\\\?\\") else "\\\\?\\"+p
@contextmanager
def locked(p,move=False):
    if os.name!="nt":raise SafetyError("safe moves not enabled on this OS")
    safe_path(p,vault=True)
    before=file_stat(p)
    h=k32.CreateFileW(winlong(p),0x80000000|(0x10000 if move else 0),1,None,3,0x00200000,None)
    if h==ctypes.c_void_p(-1).value:raise ctypes.WinError(ctypes.get_last_error())
    try:fd=msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY)
    except BaseException:k32.CloseHandle(h);raise
    with os.fdopen(fd,"rb") as f:
        if signature(os.fstat(fd))!=signature(before):raise SafetyError("path identity changed")
        yield f
def locked_verify(f,e,control=None):
    a=os.fstat(f.fileno())
    if signature(a)!=tuple(e.identity) or a.st_nlink!=1:raise SafetyError("file changed, hardlink or replaced")
    f.seek(0)
    if digest(f,control)!=e.sha or signature(os.fstat(f.fileno()))!=signature(a):raise SafetyError("SHA-256 mismatch or modified")
def rename_locked(f,dest):
    safe_path(os.path.dirname(dest),vault=True)
    if os.path.lexists(io_path(dest)):raise SafetyError("destination exists; never overwrite")
    raw=winlong(dest).encode("utf-16-le")
    offset=RenameInfo.FileName.offset
    buf=ctypes.create_string_buffer(max(ctypes.sizeof(RenameInfo),offset+len(raw)+2))
    info=RenameInfo.from_buffer(buf)
    info.ReplaceIfExists=False;info.RootDirectory=None;info.FileNameLength=len(raw)
    ctypes.memmove(ctypes.addressof(buf)+offset,raw,len(raw))
    if not k32.SetFileInformationByHandle(msvcrt.get_osfhandle(f.fileno()),3,buf,len(buf)):
        raise ctypes.WinError(ctypes.get_last_error())
def journal_append(path,event):
    try:
        with open(io_path(path),"a",encoding="utf8",newline="\n") as f:
            f.write(json.dumps({"time":iso(),**event},ensure_ascii=False)+"\n")
            f.flush();os.fsync(f.fileno())
    except OSError as exc:raise JournalWriteError("Journal write failed; preserve evidence / 操作紀錄寫入失敗，請保留原檔") from exc
def vault_for(root):
    root=safe_path(root)
    path=os.path.join(root,VAULT)
    if not os.path.exists(io_path(path)):os.mkdir(io_path(path))
    safe_path(path,vault=True)
    if not os.path.isdir(io_path(path)):raise SafetyError("vault is not a directory")
    return path
def ensure_same_volume(p,folder):
    if file_stat(p).st_dev!=os.stat(io_path(folder)).st_dev:raise SafetyError("cross-volume move blocked, choose same-volume vault")
def filesystem(p):
    volume=ctypes.create_unicode_buffer(32768);fs=ctypes.create_unicode_buffer(128)
    if not ctypes.windll.kernel32.GetVolumePathNameW(str(p),volume,len(volume)):raise SafetyError("volume lookup failed")
    if not ctypes.windll.kernel32.GetVolumeInformationW(volume.value,None,0,None,None,None,fs,len(fs)):raise SafetyError("filesystem lookup failed")
    return fs.value.upper()
@contextmanager
def batch_guard(j):
    lock=Path(j).parent/".batch.lock"
    if not os.path.lexists(io_path(lock)):
        try:
            with open(io_path(lock),"xb") as f:f.write(b"0");f.flush();os.fsync(f.fileno())
        except FileExistsError:pass
    file_stat(lock)
    with open(io_path(lock),"r+b") as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as ex:raise SafetyError("batch is active / 批次正在執行，請稍後重試") from ex
        try:
            f.seek(0)
            if f.read(1)!=b"0":raise SafetyError("invalid batch lock / 批次鎖不安全")
            yield
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def quarantine(data,selected,control=None,progress=None):
    if os.name!="nt":raise SafetyError("not verified on this operating system")
    plan=validate_selection(data,selected);control=control or Control()
    if not plan:raise SafetyError("no selected files")
    # Primary can itself be protected. Choose a scanned, unprotected
    # same-volume root before any write, otherwise fail closed.
    root=None
    for candidate in dict.fromkeys([data.primary,*data.roots]):
        candidate=safe_path(candidate)
        if any(inside(os.path.join(candidate,VAULT),p) for p in data.protected):continue
        if filesystem(candidate)!="NTFS":continue
        try:
            for _,move,_ in plan:
                for e in move:ensure_same_volume(e.path,candidate)
        except SafetyError:continue
        root=candidate;break
    if root is None:raise SafetyError("no unprotected same-volume NTFS vault root")
    # Full read-only preflight before touching any files.
    for g,move,keep in plan:
        control.check()
        for e in move+keep:
            safe_path(e.path)
            if not any(inside(e.path,r) for r in data.roots):raise SafetyError("outside scanned folders")
            with locked(e.path) as f:locked_verify(f,e,control)
        for e in move:ensure_same_volume(e.path,root)
    vault=vault_for(root);batch=os.path.join(vault,uuid.uuid4().hex)
    os.mkdir(io_path(batch));safe_path(batch,vault=True)
    j=os.path.join(batch,"journal.jsonl")
    with batch_guard(j):
        planned=[{"original":e.path,"stored":os.path.join(batch,uuid.uuid4().hex+".data"),"sha":e.sha,"size":e.size} for _,move,_ in plan for e in move]
        destinations={pathkey(x["original"]):x["stored"] for x in planned}
        binding={"version":VERSION,"root":root,"scan_roots":data.roots,"protected":data.protected,"selected":len(planned),"items":planned}
        blob=(json.dumps(binding,ensure_ascii=False,sort_keys=True)+"\n").encode("utf-8")
        with open(io_path(Path(batch)/"batch-plan.json"),"xb") as f:f.write(blob);f.flush();os.fsync(f.fileno())
        journal_append(j,{"event":"batch_start","root":root,"scan_roots":data.roots,"protected":data.protected,"selected":len(planned),"plan_sha256":hashlib.sha256(blob).hexdigest()})
        done=0;failure=None;write_failed=False
        try:
            for g,move,keep in plan:
                control.check()
                # Keep a fully checked real survivor locked against writes/deletes throughout this group.
                with locked(keep[0].path) as survivor:
                    locked_verify(survivor,keep[0],control)
                    for e in move:
                        control.check()
                        try:
                            dest=destinations[pathkey(e.path)]
                            with locked(e.path,True) as f:
                                locked_verify(f,e,control)
                                ensure_same_volume(e.path,batch)
                                journal_append(j,{"event":"intent","original":e.path,"stored":dest,"sha":e.sha,"size":e.size})
                                rename_locked(f,dest)
                                f.seek(0)
                                ds=file_stat(dest);hs=os.fstat(f.fileno())
                                if (ds.st_dev,ds.st_ino,ds.st_size)!=(hs.st_dev,hs.st_ino,hs.st_size) or digest(f)!=e.sha:raise SafetyError("post-move SHA-256/identity mismatch; recover from durable intent")
                                journal_append(j,{"event":"moved","original":e.path,"stored":dest,"sha":e.sha,"size":e.size})
                            done+=1
                            if progress:progress(done)
                        except JournalWriteError:
                            raise
                        except Exception as ex:
                            journal_append(j,{"event":"failed","original":e.path,"error":str(ex)})
                            raise
        except (Exception,KeyboardInterrupt) as ex:
            failure=type(ex).__name__+": "+str(ex);write_failed=isinstance(ex,JournalWriteError)
        if not write_failed:
            try:journal_append(j,{"event":"batch_end","moved":done,"error":failure})
            except JournalWriteError as ex:failure=str(ex);write_failed=True
        # An unreadable journal must not be treated as a successful count.
        try:existing=sum(os.path.isfile(io_path(x["stored"])) for x in journal_items(j))
        except (SafetyError,OSError) as ex:raise SafetyError("Batch interrupted; preserve journal and vault / 批次中斷，保留紀錄與暫存: "+str(ex)) from ex
        total=sum(len(m) for _,m,_ in plan)
        return {"journal":j,"moved":existing,"planned":total,"failed":1 if failure and existing<total else 0,"skipped":max(0,total-existing-(1 if failure and existing<total else 0)),"error":failure,"actually_freed_bytes":0}
def _journal_error(message):
    raise SafetyError("Journal unsafe / 操作紀錄不安全；已停止，未執行還原: "+message)
def _strict_object(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:_journal_error("duplicate JSON key: "+k)
        obj[k]=v
    return obj
def _journal_path(value, *, original=False):
    if not isinstance(value,str) or not value or not os.path.isabs(value):_journal_error("absolute local path required")
    p=normal(value)
    if value!=p or any(part in (".","..") for part in Path(value).parts):_journal_error("noncanonical path")
    # Avoid Windows name aliases, alternate streams, shortcut and device names.
    for part in Path(p).parts[1:]:
        if part.endswith((".", " ")) or ":" in part or any(ord(ch)<32 for ch in part):_journal_error("unsafe path component")
        if part.split(".")[0].upper() in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))}:_journal_error("device path")
    forbidden(p)
    if original:
        if VAULT.lower() in [q.lower() for q in Path(p).parts] or Path(p).suffix.lower() in (".lnk",".url",".website"):_journal_error("invalid original file type or vault path")
    return p
def _journal_location(j):
    j=safe_path(j,vault=True)
    if Path(j).name!="journal.jsonl" or Path(j).parent.parent.name.lower()!=VAULT.lower():_journal_error("not a recognized vault journal")
    file_stat(j)
    return j
def _read_journal(j, data=None):
    j=_journal_location(j)
    if data is None:
        with open(io_path(j),"rb") as f:data=f.read()
    if not data or not data.endswith(b"\n"):_journal_error("incomplete final record; preserve journal and use verified repair / 紀錄尾端不完整，保留原檔並做驗證修復")
    records=[]
    for n,line in enumerate(data.splitlines(),1):
        try:
            x=json.loads(line.decode("utf-8"),object_pairs_hook=_strict_object,parse_constant=lambda _: _journal_error("invalid JSON constant"))
        except (UnicodeError,json.JSONDecodeError) as exc:_journal_error(f"malformed record #{n}: {exc}")
        if not isinstance(x,dict) or not isinstance(x.get("time"),str) or not x["time"]:_journal_error(f"invalid record #{n}")
        records.append(x)
    if not records or records[0].get("event")!="batch_start":_journal_error("missing first batch_start")
    h=records[0]
    root=_journal_path(h.get("root"))
    if pathkey(root)!=pathkey(Path(j).parent.parent.parent):_journal_error("header root does not match vault")
    roots=h.get("scan_roots")
    if not isinstance(roots,list) or not roots:_journal_error("missing scan roots")
    roots=[_journal_path(p) for p in roots]
    if len({pathkey(p) for p in roots})!=len(roots) or not any(inside(root,p) for p in roots):_journal_error("invalid scan roots")
    for p in roots:
        if not os.path.isdir(io_path(safe_path(p))):_journal_error("scan root missing or invalid")
    protected=h.get("protected",[])
    if not isinstance(protected,list):_journal_error("invalid protected roots")
    protected=[_journal_path(p) for p in protected]
    if any(inside(Path(j).parent,p) for p in protected):_journal_error("vault in protected root")
    count=h.get("selected")
    if type(count) is not int or count<=0:_journal_error("invalid selected count")
    items={};originals={};ended=False;restore_started=False;moved_count=0
    def original(x):
        o=_journal_path(x.get("original"),original=True)
        if not any(inside(o,r) and pathkey(o)!=pathkey(r) for r in roots):_journal_error("original outside scanned roots")
        if any(inside(o,r) for r in protected):_journal_error("original inside protected root")
        safe_path(os.path.dirname(o))
        return o
    def paths(x):
        o=original(x);d=_journal_path(x.get("stored"))
        if pathkey(Path(d).parent)!=pathkey(Path(j).parent) or not re.fullmatch(r"[0-9a-f]{32}\.data",Path(d).name):_journal_error("invalid stored path")
        return o,d
    def content(x):
        sha=x.get("sha");size=x.get("size")
        if not isinstance(sha,str) or re.fullmatch(r"[a-f0-9]{64}",sha) is None or type(size) is not int or size<0:_journal_error("invalid digest or size")
        return sha,size
    # A separately flushed, create-only manifest binds destinations to the original scan.
    # Legacy dev.2 records have no such binding; retain the data but do not auto-restore.
    pp=Path(j).parent/"batch-plan.json"
    if not os.path.lexists(io_path(pp)):_journal_error("legacy/unbound journal; preserve files, manual audit required / 舊版紀錄無批次清單，須人工核對")
    safe_path(pp,vault=True);file_stat(pp)
    with open(io_path(pp),"rb") as f:blob=f.read()
    if h.get("plan_sha256")!=hashlib.sha256(blob).hexdigest():_journal_error("batch plan hash mismatch")
    try:binding=json.loads(blob.decode("utf8"),object_pairs_hook=_strict_object)
    except (UnicodeError,json.JSONDecodeError):_journal_error("invalid batch plan")
    if not isinstance(binding,dict) or binding.get("version")!=VERSION or any(binding.get(k)!=h.get(k) for k in ("root","scan_roots","protected","selected")):_journal_error("batch plan/header mismatch")
    listed=binding.get("items")
    if not isinstance(listed,list) or len(listed)!=count:_journal_error("invalid batch plan item count")
    authorized={};seen_o=set()
    for row in listed:
        if not isinstance(row,dict):_journal_error("invalid planned record")
        o,d=paths(row);sha,size=content(row);k=pathkey(d)
        if k in authorized or pathkey(o) in seen_o:_journal_error("duplicate planned item")
        authorized[k]=(o,d,sha,size);seen_o.add(pathkey(o))
    for x in records[1:]:
        e=x.get("event")
        if e=="batch_start":_journal_error("duplicate batch_start")
        if e=="intent":
            if ended or restore_started:_journal_error("late intent")
            o,d=paths(x);sha,size=content(x);k=pathkey(d);ok=pathkey(o)
            if k in items or ok in originals or len(items)>=count:_journal_error("duplicate or excess intent")
            if authorized.get(k)!=(o,d,sha,size):_journal_error("intent differs from durable planned item")
            items[k]={**x,"original":o,"stored":d,"sha":sha,"size":size,"moved":False,"restore_intent":False,"restored":False};originals[ok]=k
        elif e=="moved":
            if ended or restore_started:_journal_error("late moved")
            o,d=paths(x);sha,size=content(x);a=items.get(pathkey(d))
            if not a or a["original"]!=o or a["stored"]!=d or a["sha"]!=sha or a["size"]!=size or a["moved"]:_journal_error("moved does not match unique durable intent")
            a["moved"]=True;a["event"]="moved";moved_count+=1
        elif e=="failed":
            if ended or restore_started or not isinstance(x.get("error"),str):_journal_error("invalid failed event")
            original(x)
        elif e=="batch_end":
            if ended or restore_started or type(x.get("moved")) is not int or x["moved"]!=moved_count or (x.get("error") is not None and not isinstance(x["error"],str)):_journal_error("invalid batch_end")
            ended=True
        elif e in ("restore_intent","restored","restore_conflict"):
            restore_started=True;o,d=paths(x);a=items.get(pathkey(d))
            if not a or a["original"]!=o or a["stored"]!=d or a["restored"]:_journal_error("restore record does not match intent")
            if e=="restore_intent":a["restore_intent"]=True
            if e=="restored":
                if not a["restore_intent"] or x.get("sha")!=a["sha"]:_journal_error("invalid restored record")
                a["restored"]=True
        elif e=="restore_failed":
            restore_started=True;o=original(x)
            if pathkey(o) not in originals or not isinstance(x.get("error"),str):_journal_error("invalid restore_failed")
        else:_journal_error("unknown event")
    # Extra unjournaled payload must never be silently treated as a batch item.
    with os.scandir(io_path(Path(j).parent)) as entries:
        for item in entries:
            if item.name.lower().endswith(".data") and pathkey(item.path) not in items:_journal_error("unjournaled vault payload")
    return list(items.values())
def journal_items(j):
    return _read_journal(j)
def _matches(f,x):
    a=os.fstat(f.fileno())
    f.seek(0)
    if a.st_size!=x["size"] or digest(f)!=x["sha"] or signature(os.fstat(f.fileno()))!=signature(a):raise SafetyError("vault/source SHA-256 or size mismatch / 雜湊或大小不一致")
def _preflight(items, selected=None):
    # Every record even outside the selected subset must be structurally valid.
    known={pathkey(x["stored"]) for x in items}
    selection=known if selected is None else {pathkey(p) for p in selected}
    if not selection<=known:_journal_error("unknown selection")
    moves=[];conflicts=[];errors=[]
    for x in items:
        o,d=x["original"],x["stored"]
        present=os.path.lexists(io_path(d));orig=os.path.lexists(io_path(o))
        try:
            if present:
                if x["restored"]:raise SafetyError("restored record still has a vault payload")
                safe_path(d,vault=True);ensure_same_volume(d,os.path.dirname(o))
                with locked(d) as f:_matches(f,x)
                if pathkey(d) in selection:
                    if orig:conflicts.append(o)
                    else:moves.append(x)
            elif not orig:
                raise SafetyError("original and vault payload both missing")
            elif x["moved"] and not x["restore_intent"] and not x["restored"]:
                raise SafetyError("moved record missing vault payload without restore intent")
            elif not x["restored"]:
                safe_path(o)
                with locked(o) as f:_matches(f,x)
        except (SafetyError,OSError) as ex:errors.append({"original":o,"error":str(ex)})
    return moves,conflicts,errors
def restore(j,selected=None):
    if os.name!="nt":raise SafetyError("not verified on this OS")
    # Validate entire journal and preflight every item before any rename or append.
    j=_journal_location(j);items=_read_journal(j);moves,conflicts,errors=_preflight(items,selected)
    if conflicts or errors:return {"restored":0,"conflicts":conflicts,"errors":errors}
    with batch_guard(j):
        items=_read_journal(j);moves,conflicts,errors=_preflight(items,selected)
        if conflicts or errors:return {"restored":0,"conflicts":conflicts,"errors":errors}
        restored=0
        # Recheck and lock all requested payloads before the first move. A late
        # environmental failure stops further operations, durable intent enables retry.
        with ExitStack() as stack:
            handles=[]
            try:
                for x in moves:
                    o,d=x["original"],x["stored"]
                    safe_path(os.path.dirname(o))
                    if os.path.lexists(io_path(o)):raise SafetyError("destination exists; never overwrite")
                    f=stack.enter_context(locked(d,True));_matches(f,x);handles.append((x,f))
            except (SafetyError,OSError) as ex:return {"restored":0,"conflicts":[],"errors":[{"original":o,"error":str(ex)}]}
            for x,f in handles:
                o,d=x["original"],x["stored"]
                try:
                    journal_append(j,{"event":"restore_intent","original":o,"stored":d})
                    rename_locked(f,o)
                    f.seek(0);ds=file_stat(o);hs=os.fstat(f.fileno())
                    if (ds.st_dev,ds.st_ino,ds.st_size)!=(hs.st_dev,hs.st_ino,hs.st_size) or digest(f)!=x["sha"]:raise SafetyError("post-restore SHA-256/identity mismatch")
                    journal_append(j,{"event":"restored","original":o,"stored":d,"sha":x["sha"]})
                    restored+=1
                except Exception as ex:
                    errors.append({"original":o,"error":str(ex)})
                    # No further journal write after a failed append; a partial record
                    # must not become an invalid middle record. Durable intent remains.
                    break
        return {"restored":restored,"conflicts":conflicts,"errors":errors}
def repair_torn_final_record(j):
    """Explicit operator-only repair. Never automatically discard an invalid record."""
    j=_journal_location(j)
    with open(io_path(j),"rb") as f:raw=f.read()
    cut=raw.rfind(b"\n")+1
    if not cut or cut==len(raw):_journal_error("only an unterminated final record can be repaired")
    prefix,fragment=raw[:cut],raw[cut:]
    if not (fragment.startswith(b'{"time":') or b'{"time":'.startswith(fragment)):_journal_error("not a plausible interrupted journal append")
    # A fully formed record without newline may be important; do not discard it.
    try:json.loads(fragment.decode("utf-8"),object_pairs_hook=_strict_object)
    except (UnicodeError,json.JSONDecodeError):pass
    else:_journal_error("final record is complete JSON; manual review required")
    items=_read_journal(j,prefix)
    moves,conflicts,errors=_preflight(items)
    if conflicts or errors:_journal_error("existing file state cannot establish safe recovery")
    with batch_guard(j):
        with open(io_path(j),"rb") as f:
            if f.read()!=raw:_journal_error("journal changed before repair")
        items=_read_journal(j,prefix)
        moves,conflicts,errors=_preflight(items)
        if conflicts or errors:_journal_error("existing file state changed before repair")
        parent=Path(j).parent;uid=uuid.uuid4().hex
        backup=parent/("journal.original-"+uid+".jsonl");temp=parent/("journal.repair-"+uid+".tmp")
        for p,data in ((backup,raw),(temp,prefix)):
            with open(io_path(p),"xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
        with open(io_path(j),"rb") as f:
            if f.read()!=raw:_journal_error("journal changed during repair; original backup retained")
        os.replace(io_path(temp),io_path(j))
        return {"backup":str(backup),"removed_fragment_sha256":hashlib.sha256(fragment).hexdigest(),"old_sha256":hashlib.sha256(raw).hexdigest(),"new_sha256":hashlib.sha256(prefix).hexdigest(),"validated_intents":len(items)}

