import sys,os,re,time,json,hashlib,msvcrt,ctypes,zipfile,traceback
from pathlib import Path
from collections import Counter
from html import escape
import xml.etree.ElementTree as ET
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from models import ensure
import onnxruntime as ort, cv2, pypdfium2 as pdfium
from PIL import Image
from ketab_ocr.book.convert import load_models
from ketab_ocr.book.analyze import analyze_page
from ketab_ocr.book.epub import write_epub
from ketab_ocr.book.toc import TocEntry,chunk_file,nav_html

DEVICE="CUDA" if "--gpu" in sys.argv else "CPU"
DLLS=[]

def load_engine():
    root=ensure()
    cv2.setNumThreads(1)
    if DEVICE=="CPU":
        return load_models(version="v8",model_dir=str(root),threads=max(1,min(6,(os.cpu_count() or 2)//2)))
    site=Path(sys.prefix)/"Lib"/"site-packages"
    dirs=sorted({str(f.parent) for f in (site/"nvidia").rglob("*.dll")})
    DLLS.extend(os.add_dll_directory(x) for x in dirs)
    os.environ["PATH"]=os.pathsep.join(dirs+[os.environ["PATH"]])
    ort.preload_dlls(directory=str(site))
    original=ort.InferenceSession
    # Ketab 1.3.0 requests CPU explicitly. Override only while creating its sessions.
    def cuda(path,options,providers):
        options.intra_op_num_threads=2
        options.add_session_config_entry("session.intra_op.allow_spinning","0")
        session=original(path,options,providers=[("CUDAExecutionProvider",{"device_id":"0","use_tf32":"0","arena_extend_strategy":"kSameAsRequested"}),"CPUExecutionProvider"])
        if session.get_providers()[0]!="CUDAExecutionProvider":
            raise RuntimeError("CUDA unavailable. Check your driver or run Setup.cmd in CPU mode.")
        return session
    ort.InferenceSession=cuda
    try:return load_models(version="v8",model_dir=str(root),threads=2)
    finally:ort.InferenceSession=original

def recognize(engine,doc,i):
    page=doc[i-1]
    try:
        # Cap oversized scans before allocating a bitmap.
        scale=min(200/72,4400/max(page.get_size()))
        bitmap=page.render(scale=scale)
        image=bitmap.to_pil().convert("RGB")
        bitmap.close()
    finally:page.close()
    image.thumbnail((2200,2200),Image.Resampling.LANCZOS,reducing_gap=None)
    result=analyze_page(engine,f"page{i:04}",image).page
    pairs=dict(result.pairs)
    skip=set(pairs.values())
    lines=[]
    previous=None
    for index in result.order:
        line=result.lines[index]
        role=str(line.role)
        if index in skip or role in {"header","pagenum","figure_text","other"} or not line.text.strip():continue
        if lines and (line.start or (previous!=role and "footnote" in (previous,role))):lines.append("")
        lines.append(line.text+("\t"+result.lines[pairs[index]].text if index in pairs else ""))
        previous=role
    return {"text":"\n".join(lines).strip(),"head":[l.text.strip() for l in result.lines if str(l.role)=="heading"]}

def write(file,s):
    tmp=file.with_suffix('.partial')
    tmp.write_text(s,encoding='utf8')
    tmp.replace(file)

def run(path):
    path=path.resolve()
    if not path.is_file() or path.suffix.lower()!='.pdf':raise ValueError('Select a PDF file')
    with path.open('rb') as f:key=hashlib.file_digest(f,'sha256').hexdigest()[:12]
    folder=path.parent/(path.stem+'-Ketab-'+key)
    folder.mkdir(exist_ok=True)
    print('Output:',folder,flush=True)
    lock=open(folder/'run.lock','a+b')
    msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    cache=folder/'pages'
    cache.mkdir(exist_ok=True)
    doc=pdfium.PdfDocument(str(path))
    total=len(doc)
    marks={}
    with pdfium.PdfDocument(str(path)) as pdf:
        try:
            for bm in pdf.get_toc():
                dest=bm.get_dest()
                if dest:
                    i=dest.get_index()+1
                    title=bm.get_title().strip()
                    if title and 1<=i<=total:marks.setdefault(i,title)
        except Exception as e: print('Bookmarks skipped:',e)
    print('Pages:',total,'| PDF bookmarks:',len(marks))
    rows=[]
    engine=None
    for i in range(1,total+1):
        f=cache/f'{i:06}.json'
        if not f.exists():
            if engine is None:
                print('Loading Ketab v8 on '+DEVICE+'...',flush=True)
                engine=load_engine()
                start=time.monotonic()
                offset=i-1
            row=recognize(engine,doc,i)
            write(f,json.dumps(row,ensure_ascii=False))
            elapsed=time.monotonic()-start
            left=int(elapsed*(total-i)/(i-offset))
            print(f'{DEVICE}  {i}/{total}  {100*i/total:5.1f}%  |  {elapsed/(i-offset):.2f}s/page  |  remaining {left//3600:02}:{left//60%60:02}:{left%60:02}  |  ETA {time.strftime("%H:%M",time.localtime(time.time()+left))}',flush=True)
        rows.append(json.loads(f.read_text(encoding='utf8')))
    doc.close()
    write(folder/'Full.txt','\n\n'.join(f"--- صفحهٔ {i} ---\n"+r['text'] for i,r in enumerate(rows,1)))
    build(folder,path.stem,rows,marks)
    lock.close()

chapter=re.compile(r'^(?:(?:فصل|بخش|باب|دفتر|جلد|کتاب|قسمت|گفتار|درس|پاره)\s*[:：.ـ-]?\s*(?:\d+|اول|نخست|یکم|دوم|سوم|چهارم|پنجم|ششم|هفتم|هشتم|نهم|دهم|یازدهم|دوازدهم|سیزدهم|چهاردهم|پانزدهم|شانزدهم|هفدهم|هجدهم|نوزدهم|بیستم|بیست|سی|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده|آخر)|(?:chapter|part|book)\s+(?:\d+|[ivxlc]+|one|two|three))(?=\W|$)',re.I)
special=re.compile(r'^(?:مدخل|مقدمه|پیش[ ‌]?گفتار|دیباچه|پیش[ ‌]?درآمد|سخن پایانی|درآمد|سرآغاز|فرجام|یادداشت(?:‌ها)?|پی[ ‌]?نوشت(?:‌ها)?|پیوست|منابع|واژه[ ‌]?نامه|نمایه|کتابنامه|introduction|preface|prologue|epilogue)(?:[ :‌]+(?:مترجم|نویسنده|ناشر))?$',re.I)
def clean(t):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]','',t).strip()

def detect(rows,marks):
    candidates={}
    for i,r in enumerate(rows,1):
        ls=[x.strip() for x in r['text'].splitlines() if x.strip()]
        for j,t in enumerate(ls[:3]):
            if j and not all(re.fullmatch(r'[\d. -]+',x) for x in ls[:j]):break
            if len(t)>100:continue
            if chapter.match(t) or special.fullmatch(t) or (t in r['head'] and len(t)<72 and not t.endswith(('،','؛','؟','.'))):
                label=t
                if j+1<len(ls) and ls[j+1] in r['head'] and len(ls[j+1])<75:
                    label+=' — '+ls[j+1]
                candidates[i]=label
                break
    freq=Counter(candidates.values())
    heads={i:t for i,t in candidates.items() if freq[t]<=2 or chapter.match(t)}
    numbered=any(chapter.match(t) for t in heads.values())
    if numbered:
        heads={i:t for i,t in heads.items() if chapter.match(t) or special.fullmatch(t.split(' — ')[0])}
    if len(marks)>=2:heads=dict(marks)
    else:heads.update(marks)
    if not numbered and len(heads)<2 and len(rows)>30:
        for i in range(1,len(rows)+1,25):heads.setdefault(i,f'صفحهٔ {i}')
    heads.setdefault(1,'آغاز کتاب')
    return heads

def build(folder,title,rows,marks):
    from ketab_ocr.book import epub
    for r in rows:r['text']=clean(r['text'])
    heads=detect(rows,marks)
    override=folder/'TOC-edit.txt'
    if override.exists():
        heads={}
        for line in override.read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():continue
            n,t=line.split(maxsplit=1)
            if not 1<=int(n)<=len(rows):raise ValueError('Invalid TOC page '+n)
            heads[int(n)]=clean(t)
        heads.setdefault(1,'آغاز کتاب')
    starts=sorted(heads)
    write(folder/'TOC.txt','\n'.join(f'{i}\t{heads[i]}' for i in starts))
    write(folder/'Empty-pages.txt',', '.join(str(i) for i,r in enumerate(rows,1) if not r['text']))
    if not any(r['text'] for r in rows):raise ValueError('No readable text found')
    toc=[TocEntry(chunk_file(k+1),heads[i],1) for k,i in enumerate(starts)]
    chunks=['<h1>'+escape(title)+'</h1><h2>فهرست</h2>'+nav_html(toc)]
    for a,b in zip(starts,starts[1:]+[len(rows)+1]):
        content=[]
        for i in range(a,b):
            r=rows[i-1]
            first=True
            for block in re.split(r'\n\s*\n',r['text']):
                ls=[l.strip() for l in block.splitlines() if l.strip()]
                while ls and i==a and ls[0] in heads[a].split(' — '):
                    content.append(['h2',ls.pop(0)])
                t=' '.join(ls)
                if not t:continue
                if first and i>a and content and content[-1][0]=='p' and not re.search(r'[.!؟»…:؛?]$',content[-1][1]) and not t.startswith(('«','“')):
                    content[-1][1]+=' '+t
                else:content.append(['p',t])
                first=False
        chunks.append(''.join(f'<{tag}>{escape(t)}</{tag}>' for tag,t in content) or '<p> </p>')
    epub.CSS+=' p{text-align:right;text-indent:1em;margin:.2em 0} h1,h2{text-align:center} li{margin:.5em 0}'
    dest=folder/(title+'.epub')
    temp=folder/'book.tmp'
    write_epub(temp,clean(title),chunks,toc,{})
    with zipfile.ZipFile(temp) as z:
        if z.testzip():raise ValueError('Invalid EPUB archive')
        for f in z.namelist():
            if f.endswith(('.xml','.xhtml','.opf')):ET.fromstring(z.read(f))
        for e in toc:
            if 'OEBPS/'+e.href not in z.namelist():raise ValueError(e.href)
    temp.replace(dest)
    print(f'DONE | {len(rows)} pages | {len(toc)} TOC links\n{dest}',flush=True)

def choose():
    args=[a for a in sys.argv[1:] if a not in ("--gpu","--cpu")]
    if args:return Path(args[0])
    files=sorted(HOME.glob('*.pdf'))
    for i,f in enumerate(files,1):print(f'  {i}. {f.name}')
    s=input('Enter PDF number, name or full path: ').strip().strip('"')
    if s.isdecimal() and 1<=int(s)<=len(files):return files[int(s)-1]
    if not s:raise ValueError('No PDF selected')
    if not s.lower().endswith('.pdf'):s+='.pdf'
    return HOME/s

if __name__=='__main__':
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        if "--check" in sys.argv:
            load_engine()
            print("Ketab ready:",DEVICE)
        else:run(choose())
    except KeyboardInterrupt:print('Stopped. Run again to resume.')
    except Exception:
        traceback.print_exc()
        print('ERROR. Completed pages are saved. Run again to resume.')
        sys.exit(1)
    finally:ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


