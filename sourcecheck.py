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
  except ValueError as e:assert '导入货源商品' in str(e)
test_source()
print('PASS retry, original and fallback, supplier address checks')

import suppliers as sp
h=sp.identify('https://www.huomancang.com/store/goods.html?from=test&uid=339067535490023424')
q=sp.identify('https://www.qihangkids.com/products/601/')
assert h[1]=='01339067535490023424' and q[1]=='02601'
assert not sp.identify('https://www.huomancang.com.evil.invalid/store/goods.html?uid=123')
assert not sp.identify('https://www.huomancang.com/store/goods.html?uid=1&uid=2')
img='https://statics-master.huomancang.com/12/339067535490023424/window/1.jpg'
wrong=img.replace('339067535490023424','999')
assert not sp.allowed_image(h,wrong)
hpage=f'<h1>货号: K12</h1><div class="m-prop-name fl">白色</div><span class="m-wholesale-money m-y fl">37.00</span><div class="m-sku-size">36</div><img src="{img}?size=12"><img src="{wrong}">'
qimg='https://www.qihangkids.com/product-media/seo/shoe-601.jpg'
qpage=f'<dt>货号</dt><dd>601</dd><dt>尺码</dt><dd>26–37 码</dd><dt>颜色</dt><dd>蓝色、米色</dd><dt>批发价</dt><dd>14 美元</dd><meta property="og:image" content="{qimg}">'
def public_page(link,referer=None):
 if referer:
  assert link in (img,qimg)
  return b'\xff\xd8\xff'
 return (hpage if link==h[2] else qpage).encode()
s.supplier_bytes=public_page
for info,price,count in [(h,'37.00',1),(q,'',12)]:
 data=s.run(dict(op='source',link=info[2]))
 assert data['price']==price and data['pid']==info[1] and len(data['sizes'])==count and len(data['pics'])==1
 assert (packs.ROOT/data['pack']).is_file()
print('PASS two public suppliers, exact IDs, quote currency and image isolation')
