"""Release checks run outside the serialized product API worker."""
import hashlib,io,json,os,re,shutil,subprocess,sys,tempfile,time,urllib.error,uuid,zipfile
from pathlib import Path
import network
ROOT=Path(__file__).resolve().parent.parent
MANIFEST=network.TARGETS['GitHub 更新清单']
ARCHIVE='https://codeload.github.com/yb13887/Yuzuha/zip/refs/heads/main'
FILES=['Yuzuha.exe','WebView2Loader.dll','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','使用说明.txt']+['app/'+s for s in 'LICENSE.txt _bz2.pyd _ctypes.pyd _decimal.pyd _hashlib.pyd _lzma.pyd _queue.pyd _socket.pyd _sqlite3.pyd _ssl.pyd _uuid.pyd flower.ico flower.png libcrypto-3.dll libffi-8.dll libssl-3.dll maintenance.py market.js network.py packs.py python.exe python3.dll python312._pth python312.dll python312.zip select.pyd service.py sqlite3.dll studio.html suppliers.py unicodedata.pyd vcruntime140.dll vcruntime140_1.dll zlib1.dll'.split()]
def digest(read):
 h=hashlib.sha256()
 for name in FILES:
  b=read(name)
  if name.endswith(('.txt','.py','.html','.js','._pth')):b=b.replace(b'\r\n',b'\n')
  h.update(name.encode()+b'\0'+hashlib.sha256(b).digest())
 return h.hexdigest()
def parse(text):
 if not re.fullmatch(r'\d{1,5}\.\d{1,5}\.\d{1,5} [a-f0-9]{64}',text.strip()):raise ValueError('版本清单格式有误')
 return text.strip().split()
def version(s):return tuple(map(int,s.split('.')))
def local():return parse((ROOT/'VERSION').read_text(encoding='ascii'))
def release(v):
 parse(v+' '+'0'*64)
 (ROOT/'VERSION').write_text(v+' '+digest(lambda n:(ROOT/n).read_bytes())+'\n',encoding='ascii')
def remote():
 return parse(network.request(MANIFEST+'?v='+str(int(time.time()//300)),timeout=7,limit=512,h={'Cache-Control':'no-cache'}).decode('ascii'))
def check():
 v,sha=remote()
 return dict(version=v,new=version(v)>version(local()[0]))
def extract(data,target,expected):
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  names=FILES+['VERSION']
  keys=['Yuzuha-main/'+n for n in names]
  if len(z.namelist())!=len(set(z.namelist())) or sum(z.getinfo(k).file_size for k in keys)>120000000:raise ValueError('安装包不完整或大小异常')
  def read(n):return z.read('Yuzuha-main/'+n)
  if parse(read('VERSION').decode('ascii'))!=expected or digest(read)!=expected[1]:raise ValueError('安装包与版本清单不一致，未安装，请稍后再试')
  for n in names:
   dest=target/n
   dest.parent.mkdir(exist_ok=True,parents=True)
   dest.write_bytes(read(n))
def restore(root,backup,names):
 for n in reversed(names):
  if (backup/n).exists():os.replace(backup/n,root/n)
def replace(root,stage,backup):
 root=root.resolve()
 names=FILES+['VERSION']
 backup.mkdir(parents=True)
 changed=[]
 try:
  for n in names:
   dest=root/n
   if dest.is_symlink() or dest.parent.resolve() not in (root,root/'app'):raise ValueError('安装位置异常')
   (backup/n).parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(dest,backup/n)
   os.replace(stage/n,dest)
   changed.append(n)
 except Exception:
  restore(root,backup,changed)
  raise
def prepare(wanted):
 expected=remote()
 if wanted!=expected[0] or version(wanted)<=version(local()[0]):raise ValueError('版本已变化，请重新检查')
 if digest(lambda n:(ROOT/n).read_bytes())!=local()[1]:raise ValueError('程序文件已被修改，为避免覆盖，请另行下载新版')
 folder=Path(tempfile.mkdtemp(prefix='.yuzuha-',dir=ROOT))
 try:
  extract(network.request(ARCHIVE,timeout=60,limit=50000000),folder,expected)
  env=dict(os.environ,LOCALAPPDATA=str(folder/'check'))
  (folder/'check').mkdir()
  result=subprocess.run([str(folder/'Yuzuha.exe'),'--test'],cwd=folder,env=env,timeout=40)
  if result.returncode:raise ValueError('新版自测未通过，已保留原版本')
  for _ in range(20):
   if not (folder/'check').exists():break
   try:shutil.rmtree(folder/'check')
   except OSError:time.sleep(.3)
  # Run the old installer using an independent copy of the embedded runtime.
  runner=folder/'runner'
  runner.mkdir()
  for n in FILES:
   if n.startswith('app/'):shutil.copy2(ROOT/n,runner/Path(n).name)
  return folder
 except Exception:
  shutil.rmtree(folder,ignore_errors=True)
  raise
def install():
 import ctypes
 stage=Path(__file__).resolve().parent.parent
 root=stage.parent
 if not stage.name.startswith('.yuzuha-'):raise ValueError('无效安装目录')
 backup=root/'更新备份'/(time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:5])
 try:
  for _ in range(100):
   try:
    with open(root/'Yuzuha.exe','ab'):pass
    break
   except PermissionError:time.sleep(.3)
  else:raise ValueError('请关闭其他 Yuzuha 窗口再试')
  if digest(lambda n:(stage/n).read_bytes())!=parse((stage/'VERSION').read_text())[1]:raise ValueError('安装包校验失败')
  if (root/'.git').exists():
   dest=root.parent/('Yuzuha-'+parse((stage/'VERSION').read_text())[0])
   if dest.exists():raise ValueError('同级目录已存在该版本，请直接打开该版本。')
   dest.mkdir()
   for name in FILES+['VERSION']:
    (dest/name).parent.mkdir(exist_ok=True)
    shutil.copy2(stage/name,dest/name)
   root=dest
  else:
   replace(root,stage,backup)
 except Exception as e:
  ctypes.windll.user32.MessageBoxW(None,'未完成更新。'+(str(e) if type(e)==ValueError else '请检查目录权限及更新备份。'),'Yuzuha',16)
 subprocess.Popen([str(root/'Yuzuha.exe')],cwd=root)
def main():
 action=sys.argv[1]
 if action=='release':release(sys.argv[2]);return
 if action=='install':install();return
 try:
  if action=='check':out=check()
  elif action=='diagnose':out=dict(rows=network.diagnose())
  elif action=='prepare':out=dict(stage=prepare(sys.argv[2]).name)
  else:raise ValueError('未知操作')
 except urllib.error.HTTPError as e:out=dict(error='更新服务 HTTP '+str(e.code)+' · '+('尚未发布版本清单' if e.code==404 else network.http(e.code)))
 except (urllib.error.URLError,TimeoutError,ConnectionError) as e:out=dict(error=network.message(e))
 except PermissionError:out=dict(error='目录不可写，请将完整程序移至可写目录')
 except Exception as e:out=dict(error=str(e) if type(e)==ValueError else '更新包读取或自测失败，请稍后重试')
 print(json.dumps(out))
if __name__=='__main__':main()
