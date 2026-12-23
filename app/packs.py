from pathlib import Path
import zipfile,hashlib,re,uuid
ROOT=Path(__file__).resolve().parent.parent/'图包'

def archive(model,pid,images):
 ROOT.mkdir(exist_ok=True)
 model=re.sub(r'[^a-zA-Z0-9_.一-龥-]','_',model)[:56]
 digest=hashlib.sha256()
 for data in images:digest.update(hashlib.sha256(data).digest())
 target=ROOT/f'{model}_{pid}_网页原图_{digest.hexdigest()[:10]}.zip'
 if target.exists() and zipfile.is_zipfile(target):return target.name
 tmp=ROOT/(uuid.uuid4().hex+'.tmp')
 try:
  with zipfile.ZipFile(tmp,'w') as z:
   for i,b in enumerate(images,1):
    ext='jpg' if b.startswith(b'\xff\xd8') else 'png'
    z.writestr(f'{i:02d}.{ext}',b)
  tmp.replace(target)
 finally:tmp.unlink(missing_ok=True)
 return target.name

def read_pack(pid,file):
 if not re.fullmatch(re.escape(pid)+r'_幸福街原包_[0-9_]+[.](zip|rar|7z)',file):raise ValueError('图包与商品编号不符')
 p=ROOT/file
 if not p.is_file() or p.stat().st_size>200*1024*1024:raise ValueError('图包不存在或超过 200 MB')
 def allowed(name):
  return name.lower().endswith(('.jpg','.png','.jpeg')) and not name.startswith('__MACOSX') and not name.split('/')[-1].startswith('.')
 def priority(name):
  return (0 if re.search('主图|首图|main|cover',name,re.I) else 1,name)
 total=0;seen=set()
 def accept(b):
  nonlocal total
  key=hashlib.sha256(b).digest()
  if key in seen or not b.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')):return False
  total+=len(b);seen.add(key);return True
 if zipfile.is_zipfile(p):
  with zipfile.ZipFile(p) as z:
   def rank(member):
    with z.open(member) as f:w,h=dimensions(f.read(131072))
    return (not (w==h and w>0),priority(member.filename)[0],-min(w,h),member.filename)
   images=[f for f in z.infolist() if allowed(f.filename) and 0<f.file_size<=10000000]
   for member in sorted(images,key=rank):
    if len(seen)>=36 or total>=85000000:break
    if not allowed(member.filename) or not 0<member.file_size<=10000000:continue
    b=z.read(member)
    if accept(b):yield b
 else:
  import os,subprocess
  tar=Path(os.environ['SystemRoot'])/'System32'/'tar.exe'
  args=dict(creationflags=0x08000000,stderr=subprocess.DEVNULL)
  names=subprocess.check_output([str(tar),'-tf',str(p)],timeout=10,**args).decode('utf8','replace').splitlines()
  for name in sorted(names,key=priority)[:100]:
   if len(seen)>=36 or total>=85000000:break
   if not allowed(name) or any(x in name for x in '*?[]'):continue
   with subprocess.Popen([str(tar),'-xOf',str(p),'--',name],stdout=subprocess.PIPE,**args) as proc:
    b=proc.stdout.read(10000001)
    if len(b)>10000000:proc.kill();continue
    if proc.wait()==0 and accept(b):yield b
def dimensions(b):
 if b.startswith(b'\x89PNG') and len(b)>=24:return int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big')
 if b.startswith(b'\xff\xd8'):
  i=2
  while i+9<len(b) and b[i]==255:
   m=b[i+1]
   if m==255:i+=1;continue
   if m in (192,193,194,195,197,198,199,201,202,203,205,206,207):
    return int.from_bytes(b[i+7:i+9],'big'),int.from_bytes(b[i+5:i+7],'big')
   n=int.from_bytes(b[i+2:i+4],'big')
   if n<2:break
   i+=2+n
 return 0,0


def details(pid,file):
 # Separate reference photos from the square-first listing pool.
 if not re.fullmatch(r'\d+',pid) or not re.fullmatch(pid+r'_幸福街原包_[0-9_]+[.]zip',file,re.I):return
 p=ROOT/file
 if p.stat().st_size>200*1024*1024:return
 def rank(m):
  n=m.filename
  return (not re.search('参数|材质|specification',Path(n).stem,re.I),not re.search(r'[_-]0?2[.]',n),n)
 with zipfile.ZipFile(p) as z:
  candidates=[m for m in z.infolist() if 0<m.file_size<=2000000 and re.search(r'[.](png|jpe?g)$',m.filename,re.I) and re.search('参数|材质|specification|750手机|详情|detail|淘宝|天猫',m.filename,re.I)]
  seen=set()
  for m in sorted(candidates,key=rank)[:12]:
   b=z.read(m)
   w,h=dimensions(b)
   if b in seen or not (0<w*h<=16000000):continue
   seen.add(b)
   yield b
   if len(seen)==4:break
