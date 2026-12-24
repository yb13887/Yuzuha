from pathlib import Path
import service as m,tempfile,sys
from datetime import datetime,timezone
m.ONLINE=False
with tempfile.TemporaryDirectory() as td:
 m.HOME=Path(td)
 photos=[m.image(b'\xff\xd8\xff'+bytes([i])) for i in range(14)]
 attrs=[dict(id='1',name='Color'),dict(id='2',name='Size'),dict(id='3',name='Pattern',is_required=True,values=[dict(id='4',name='Solid')])]
 def ask(key,prompt,info,imgs):
  assert key==('DeepSeek','fake')
  if 'one natural' in prompt:return dict(title='A'*155)
  if 'Image numbers start' in prompt:return dict(details=[2,1,999,2],colors={'1':[1,98],'2':[2,96],'3':[3,90]})
  if 'reviews' in prompt:return {'reviews':[[i,i==14,i==13,i!=12,i] for i in range(1,15)]}
  if 'props' in prompt:return dict(color='1',size='2',props={'3':'4'})
  return dict(title='Test',desc='Test desc',cat='12',colors='黑')
 m.ask_model=ask
 m.keys=lambda name:{'active':'DeepSeek','providers':{'DeepSeek':'fake'}}
 m.stores=lambda:[dict(id=r,name=r,cipher=r,region=r,seller_type="CROSS_BORDER" if r=="MX" else "LOCAL") for r in ('US','MX')]
 real_api=m.api;real_upload=m.upload
 calls=[]
 def api(endpoint,c,body=None,**kw):
  if endpoint.endswith('/categories'):return {'categories':[dict(id='12',name='Kids Shoes',is_leaf=True,permission_statuses=['AVAILABLE'])]}
  if endpoint.endswith('warehouses'):return {'warehouses':[dict(id='10',name='W')]}
  if endpoint.endswith('attributes'):return dict(attributes=attrs)
  if endpoint.endswith('/rules'):return {}
  if endpoint.endswith('/global_listing_rules'):return dict(listing_methods=['LOCAL_REPLICATION'])
  if endpoint.endswith('/products/111'):
   created=calls[-1]['skus'][0]
   price=created['price']
   return dict(id='111',status='DRAFT',skus=[dict(seller_sku=created['seller_sku'],price=dict(currency=price['currency'],sale_price=price.get('sale_price',price.get('amount')),tax_exclusive_price='200'))])
  assert endpoint.endswith('/products')
  calls.append(body)
  return dict(product_id='111')
 import struct
 details=[m.image(b'\x89PNG\r\n\x1a\n'+bytes(8)+struct.pack('>II',800,800)+bytes([i])) for i in range(9)]
 def upload(p,use='MAIN_IMAGE'):
  if use=='DESCRIPTION_IMAGE':return 'https://example.invalid/image/'+str(details.index(p))+'?a=1&b=2'
  return photos.index(p)
 m.api=api;m.upload=upload
 media=m.match_media(dict(photos=photos[:9],colors=['蓝','红','黑']))
 assert media==dict(details=[1,0],colors={'蓝':0,'红':1,'黑':2})
 for us in (True,False):
  x=dict(model='AA',pid='123',colors='黑',sizes=['23-24'],currency='USD' if us else 'MXN',price=35 if us else 34,grams=300 if us else 600,fee=11,fixed=18,aff=0,ad=0,ret=10 if us else 0,rate=108 if us else 98,fx=6.7 if us else 2.98,margin=15,shipping=0,override='18.99' if us else '359')
  result=m.pricing(x);print(result)
  assert result['profit']==('2.74' if us else '65.49')
  d=dict(shop='US' if us else 'MX',currency=x['currency'],photos=photos,x=x,cat='12',photo=photos[0])
  d.update(m.catalog(d))
  r=m.generate(d)
  assert r['ids']==list(range(10,1,-1)) and r['cat']=='12'
  assert len(r['title'])==155
  d.update(details=details,colorPics={'黑':photos[2]})
  x.update(pics=[photos[i] for i in r['ids']],title=r['title'],desc=r['desc'])
  d.update(m.attributes(d)['values'])
  d.update(warehouse='10',op='check',mode='AS_DRAFT',mapping={'1':{'黑':'Black' if us else 'Negro'},'2':{'23-24':'6'}},feed='123,黑,23-24,9,'+datetime.now(timezone.utc).isoformat(timespec="seconds"))
  extra=dict(id='8',name='Material',type='PRODUCT_PROPERTY',values=[dict(id='20',name='MD'),dict(id='21',name='TPR')])
  attrs.append(extra)
  d['props']['8']='20'
  d['chart']=photos[12]
  if not us:
   import copy
   sample=copy.deepcopy(d)
   colors=['Blue','Red','Black'];sizes=[str(i) for i in range(39,45)]
   sample['x'].update(model='Y3015',colors=','.join(colors),sizes=sizes,override='497.58')
   codes=['Y3015-'+c+'-'+z for c in colors for z in sizes]
   sample['colorPics']=dict(zip(colors,photos[1:4]))
   sample.update(mapping={'1':dict(zip(colors,colors)),'2':dict(zip(sizes,sizes))},feed='',presets=codes,limits={k:50 for k in codes})
   checked=m.submit(sample)
   assert checked['count']==18 and checked['amount']=='497.58' and checked['units']==900
   rows=m.payload(sample['x'],sample,attrs,{},'sale_price')[0]['skus']
   assert all(row['price']==dict(currency='MXN',sale_price='497.58') for row in rows)
   sizes,assigned,selected=m.listing_media(sample['x'],sample,{'title':r['title'],'skus':rows})
   body=dict(description='<p>test</p>',skus=rows)
   m.attach_media(body,details,sizes,assigned,selected)
   assert body['description'].count('<img ')==9 and '&amp;' in body['description']
   assert [row['sales_attributes'][0]['sku_img']['uri'] for row in rows]==[1]*6+[2]*6+[3]*6
   assert all('sku_img' not in row['sales_attributes'][1] for row in rows)
   for mode in ('AS_DRAFT','LISTING'):
    partial=dict(sample,x=dict(sample['x'],pics=photos[:8]),mode=mode,details=details[:8])
    assert m.submit(partial)['count']==18
    assert m.submit(dict(partial,details=[]))['count']==18
   print('PASS 8 gallery + 8 details and optional details, both modes')
   for change in [dict(details=details[:8]+details[:1]),dict(colorPics={}),dict(x=dict(sample['x'],title='A'*154))]:
    try:m.submit(dict(sample,**change));raise AssertionError('invalid media accepted')
    except ValueError:pass
   print('PASS nine detail images, three colors x six sizes, title length and missing media checks')
   sample['prices']={codes[0]:'499.99'}
   assert m.submit(sample)['amount']=='497.58 – 499.99'
   print('PASS 18 x MXN 497.58, per-SKU override')
  preset=dict(d,feed='',presets=['AA-Black-23-24'],limits={'AA-Black-23-24':50})
  assert m.submit(preset)['units']==50
  try:m.submit(dict(preset,feed=d['feed']));raise AssertionError()
  except ValueError as e:assert '冲突' in str(e)
  if not us:
   d['details']=details[:8];x['pics']=x['pics'][:8]
  d.update(sig=m.submit(d)['sig'],op='publish')
  attrs.reverse()
  for changed in [dict(details=d['details'][::-1]),dict(colorPics={'黑':photos[5]}),dict(chart=photos[13]),dict(props={**d['props'],'8':'21'}),dict(mode='LISTING'),dict(x=dict(x,pics=x['pics'][::-1])),dict(x=dict(x,override='22.99')),dict(limits={'AA-Black-23-24':3})]:
   try:m.submit(dict(d,**changed));raise AssertionError('accepted change')
   except ValueError as exc:assert '重新确认' in str(exc),str(exc)
  result=m.submit(d)
  assert '111' in result and '零售价全部一致' in result
  assert calls[-1]['skus'][0]['price']=={'currency':x['currency'],('amount' if us else 'sale_price'):x['override']}
  attrs.reverse();attrs.remove(extra)
  b=calls[-1];sku=b['skus'][0]
  assert b['description'].count('<img ')==len(d['details']) and len(b['main_images'])==len(x['pics']) and sku['sales_attributes'][0]['sku_img']=={'uri':2}
  assert b['main_images'][0]['uri']==10 and sku['price']['currency']==x['currency'] and sku['seller_sku']=='AA-Black-23-24'
  try:m.submit(d);raise AssertionError()
  except ValueError as e:assert '已提交' in str(e)
 assert len(calls)==2
 original_api=m.api
 lock=m.HOME/(m.hashlib.sha256(b'MX|123').hexdigest()+'.lock')
 for status in ['DRAFT','ACTIVATE','FREEZE','SELLER_DEACTIVATED',None]:
  m.api=lambda *a:dict(id='111',status=status)
  try:m.prior_listing(lock,'MX');raise AssertionError()
  except ValueError as exc:assert '111' in str(exc)
 def timeout(*args):raise TimeoutError()
 m.api=timeout
 try:m.prior_listing(lock,'MX');raise AssertionError()
 except ValueError as exc:assert '暂时' in str(exc)
 def deleted_api(path,*a,**kw):
  if path.endswith('/products/111'):return dict(id='111',status='DELETED',product_status='DELETED',has_draft=True)
  if path.endswith('/products'):return dict(product_id='222')
  if path.endswith('/products/222'):return dict(id='222',status='DRAFT')
  return original_api(path,*a,**kw)
 m.api=deleted_api
 d['op']='check'
 d.update(sig=m.submit(d)['sig'],op='publish')
 assert lock.read_text()=='111'
 assert '222' in m.submit(d) and lock.read_text()=='222'
 try:m.submit(d);raise AssertionError()
 except ValueError as exc:assert '222' in str(exc) and '店铺草稿' in str(exc)
 attempts=[]
 def stalled_create(path,*args,**kw):
  if path.endswith('/products/222'):return dict(id='222',status='DELETED')
  if path.endswith('/products'):
   attempts.append(path)
   raise TimeoutError()
  return original_api(path,*args,**kw)
 m.api=stalled_create
 d['op']='check'
 d.update(sig=m.submit(d)['sig'],op='publish')
 try:m.submit(d);raise AssertionError('timeout')
 except ValueError as exc:assert '结果未知' in str(exc)
 assert lock.read_text()=='pending'
 try:m.submit(d);raise AssertionError('duplicate')
 except ValueError as exc:assert '未确认' in str(exc)
 assert len(attempts)==1
 print('PASS timeout after create blocked duplicate submission')
 try:m.prior_listing(lock,'MX');raise AssertionError()
 except ValueError as exc:assert '未确认' in str(exc)
 print('PASS deleted listing recreated once, active/draft/unknown/timeout blocked')
 print('PASS US MX profit, gallery, category, attributes, SKU, store isolation, mock draft, retry protection')


import io,json
def reject(*args):
 raise m.urllib.error.HTTPError('https://invalid',400,'Bad Request',{},io.BytesIO(json.dumps(dict(code=1234,message='invalid image fake_token')).encode()))
m.get=reject
try:real_api('/product/202309/images/upload',cred={'ak':'fake_key','sk':'fake_secret','tk':'fake_token'});raise AssertionError()
except ValueError as e:
 assert 'fake_token' not in str(e) and '1234' in str(e) and 'invalid image' in str(e) and 'HTTP 400' in str(e)
print('PASS automatic preset, feed conflict, HTTP 400 details')

from urllib.parse import urlsplit,parse_qs
m.api=real_api;m.upload=real_upload
m.credential=lambda:dict(ak='fake_key',sk='fake_secret',tk='fake_token')
uploads=[]
def capture(uri,body,headers):
 u=urlsplit(uri)
 query=parse_qs(u.query)
 assert headers['x-tts-access-token']=='fake_token'
 if u.path=='/product/202309/images/upload':
  assert set(query)=={'timestamp','app_key','sign'},'Unexpected identifier 36009004'
  assert headers['Content-Type'].startswith('multipart/form-data; boundary=')
  uploads.append(body)
  return b'{"code":0,"data":{"uri":"test-uri","url":"https://example.invalid/detail"}}'
 assert u.path=='/product/202309/products' and query['shop_cipher']==['selected-shop']
 return b'{"code":0,"data":{"product_id":"111"}}'
m.get=capture
assert m.upload(photos[0])=='test-uri'
assert m.upload(photos[1],use='SIZE_CHART_IMAGE')=='test-uri'
assert m.upload(photos[2],use='DESCRIPTION_IMAGE')=='https://example.invalid/detail'
assert m.upload(photos[3],use='ATTRIBUTE_IMAGE')=='test-uri'
assert b'DESCRIPTION_IMAGE' in uploads[2] and b'ATTRIBUTE_IMAGE' in uploads[3]
assert b'MAIN_IMAGE' in uploads[0] and b'SIZE_CHART_IMAGE' in uploads[1]
assert m.api('/product/202309/products','selected-shop',{})['product_id']=='111'
print('PASS 36009004: image and size chart omit shop_cipher, product retains selected shop')

expected=[dict(seller_sku='Y3015-Blue-39',price=dict(currency='MXN',sale_price='497.58'))]
m.api=lambda *a:dict(skus=[dict(seller_sku='Y3015-Blue-39',price=dict(currency='MXN',sale_price='861.34',tax_exclusive_price='497.58'))])
assert '861.34' in m.check_retail('mock','111',expected,'sale_price')
m.api=lambda *a:dict(skus=[])
assert '暂未返回' in m.check_retail('mock','111',expected,'sale_price')
print('PASS retail mismatch and delayed readback')
