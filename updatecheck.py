import io,os,tempfile,zipfile,shutil,subprocess,sys
from pathlib import Path
import maintenance as m, network as n
from contextlib import contextmanager
@contextmanager
def patch(obj,key,func):
 old=getattr(obj,key);setattr(obj,key,func)
 try:yield
 finally:setattr(obj,key,old)
class Fake:
 def open(self,*a,**kw):self.count+=1;raise TimeoutError()

def rejects(fn,kind=ValueError):
 try:fn()
 except kind:return
 raise AssertionError('expected rejection')
with tempfile.TemporaryDirectory() as td:
 d=Path(td).resolve()
 n.HOME=d;n.PREF=d/'network.txt'
 assert n.setting()=='auto' and not n.proxies('https://sooxie.com/')
 assert not n.domestic('https://sooxie.com.example.org/')
 for mode in ('http://127.0.0.1:7890','direct','system'):
  n.save(mode);assert n.setting()==mode
 rejects(lambda:n.save('http://user:pw@host:7890'))
 assert '额度' in n.http(429,'insufficient_quota') and '地区' in n.http(403,'unsupported_country')
 assert '请求受限' in n.http(429)
 op=Fake()
 with patch(n.web,'build_opener',lambda *args:op),patch(n.time,'sleep',lambda n:None):
  for path,body,count in [('/models',None,2),('/products',b'{}',1),('/token/get',None,1)]:
   op.count=0
   rejects(lambda:n.request('https://example.invalid'+path,body),TimeoutError)
   assert op.count==count
 print('PASS proxy settings, errors, read-only retries')
 root=d/'old';source=m.ROOT
 for name in m.FILES:
  (root/name).parent.mkdir(exist_ok=True,parents=True)
  shutil.copy2(source/name,root/name)
 m.ROOT=root
 m.release('1.0.0')
 old=m.local()
 with patch(m,'remote',lambda *a,**kw:old):assert not m.check()['new']
 with patch(m,'remote',lambda *a,**kw:['1.10.0','f'*64]):assert m.check()['new']
 def fixture():
  buf=io.BytesIO()
  with zipfile.ZipFile(buf,'w') as z:
   for name in m.FILES+['VERSION']:z.write(root/name,'Yuzuha-main/'+name)
   z.writestr('Yuzuha-main/../outside','no')
  return buf.getvalue()
 (root/'app/studio.html').write_bytes((root/'app/studio.html').read_bytes()+b'\n')
 damaged=fixture()
 rejects(lambda:m.extract(damaged,d/'bad',old))
 m.release('1.1.0');new=m.local();data=fixture()
 stage=d/'stage';m.extract(data,stage,new)
 assert not (d/'outside').exists()
 shutil.copy2(source/'app/studio.html',root/'app/studio.html')
 m.release('1.0.0')
 original=os.replace
 def fail(src,dst):
  if dst==root/m.FILES[-1]:raise PermissionError()
  original(src,dst)
 with patch(os,'replace',fail):rejects(lambda:m.replace(root,stage,d/'failbackup'),PermissionError)
 assert m.local()==old and m.digest(lambda n:(root/n).read_bytes())==old[1]
 (root/'图包').mkdir();(root/'图包/keep').write_text('yes')
 if '--desktop' in sys.argv:
  with patch(m,'remote',lambda *a,**kw:new),patch(n,'request',lambda *a,**kw:data):stage=m.prepare('1.1.0')
 else:m.extract(data,stage,new)
 m.replace(root,stage,d/'backup')
 assert m.local()==new and (root/'图包/keep').read_text()=='yes'
 assert (d/'backup/VERSION').read_text().startswith('1.0.0')
 print('PASS version, corruption, rollback, upgrade and data retention')
