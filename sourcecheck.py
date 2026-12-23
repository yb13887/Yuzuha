import service as s,packs,tempfile
tmp=tempfile.TemporaryDirectory();packs.ROOT=s.Path(tmp.name)

from types import SimpleNamespace
link='https://shunheng.sooxie.com/detail/2387768'
photo='https://images.xiecdn.com/shop/test.jpg'
page=('<p>货号：C82</p><p>价格：40.00</p><p>颜色：米绿，灰红，黑色</p><p>尺码：39-46</p><div id="details"><img data-url="'+photo+'!bac"></div>').encode()
s.ONLINE=True
calls=[]
def fake(args,**kw):
 calls.append(args[-1])
 assert '--insecure' not in args and '--globoff' in args
 if len(calls)==1:return SimpleNamespace(returncode=35,stdout=b'000')
 if args[-1]==link:return SimpleNamespace(returncode=0,stdout=page+b'200')
 if args[-1]==photo:return SimpleNamespace(returncode=0,stdout=b'404')
 return SimpleNamespace(returncode=0,stdout=b'\xff\xd8\xff200')
s.subprocess.run=fake
def test_source():
 x=s.run(dict(op='source',link=link+'?ref=test'))
 assert calls==[link,link,photo,photo+'!bac'] and x['model']=='C82' and len(x['sizes'])==8
 for bad in ['https://sooxie.com.invalid/detail/1','https://www.sooxie.com/']:
  try:s.run(dict(op='source',link=bad));raise AssertionError
  except ValueError as e:assert '导入爱搜鞋商品' in str(e)
test_source()
print('PASS retry, original and fallback, supplier address checks')

