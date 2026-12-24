import service as m
m.ONLINE=False
m.stores=lambda:[dict(id='10',cipher='mock',region='MX')]
d=dict(shop='10',currency='MXN')
def fake(path,*a,**kw):
 if path.endswith('categories'):
  if fail=='cats':raise TimeoutError()
  return dict(categories=[dict(id=1,local_name='Zapatos'),dict(id=2,parent_id=1,local_name='Niños',is_leaf=True,permission_statuses=['AVAILABLE'])])
 if fail=='wh':raise ValueError('模拟仓库权限不足')
 return dict(warehouses=[dict(warehouse_id='3',warehouse_name='MX')])
m.api=fake
fail=''
r=m.catalog(d)
assert r['cats']=={'2':'Zapatos / Niños'} and r['wh']=={'3':'MX'}
for fail in ('cats','wh'):
 r=m.catalog(d,True)
 assert not r[fail] and (r['wh'] or r['cats']) and len(r['warnings'])==1
 print(r['warnings'])
 try:m.catalog(d);raise AssertionError
 except ValueError:pass
print('PASS')

rows=[dict(id=1,local_name='Calzado',permission_statuses=['AVAILABLE'])]
for i,status in enumerate([['AVAILABLE'],['NON_MAIN_CATEGORY'],['NON_MAIN_CATEGORY','INVITE_ONLY'],['INVITE_ONLY'],[],None],10):
 rows.append(dict(id=i,parent_id=1,local_name=str(i),is_leaf=True,permission_statuses=status))
m.api=lambda *a,**kw:dict(categories=rows,warehouses=[dict(id='3',name='MX')])
assert m.catalog(d)['cats']=={'10':'Calzado / 10'}
try:m.submit(dict(d,x=dict(currency='MXN'),warehouse='3',cat='11'));raise AssertionError()
except ValueError as e:assert '未上传图片' in str(e)
print('PASS 12052225 blocked before upload')

import threading
pair=threading.Barrier(2,timeout=3)
def parallel(path,*args,**kw):
 pair.wait()
 return dict(categories=rows,warehouses=[dict(id='3',name='MX')])
m.api=parallel
assert m.catalog(d)['wh']=={'3':'MX'}
def paired_upload(p,use):
 pair.wait()
 return str(p)
m.upload=paired_upload
assert m.upload_group(range(6),'mock')==list('012345')
print('PASS parallel catalog, warehouse and ordered two-image uploads')
