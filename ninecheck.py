import service as s
s.ONLINE=False
s.active_ai=lambda:('fake','fake')
s.shop=lambda d:dict(cipher='mock')
attrs=[dict(id=str(i),name=n,is_required=True,type='PRODUCT_PROPERTY',values=[dict(id=str(10+i),name=v)]) for i,(n,v) in enumerate([('Material superior','Mesh'),('Material de la suela','EVA'),('Shoe height type','Low')])]
s.schema=lambda *a:(attrs,{})
calls=[]
def ask(key,prompt,data,photos):
 if 'reviews' in prompt:return dict(reviews=[[i,i==11,i==12,i!=13,100-i] for i in range(1,14)],specPages=[11])
 data=data['fields']
 calls.append(len(data))
 return dict(props={'0':'Mesh','1':'11'} if len(data)==3 else {'2':'Low'})
s.ask_model=ask
meta={}
d=dict(photos=['dummy']*13,photo=['dummy'],currency='MXN',cat='601357')
assert s.select_images(d,meta)==list(range(9)) and meta['specPages']==[10]
assert s.select_images(dict(d,refs=3))==list(range(3,10))
assert s.attributes(d)['values']['props']=={'0':'10','1':'11','2':'12'} and calls==[3,1]
print('PASS 9 distinct candidates, reject Chinese and clutter, supplemental checks, three required attributes, retry')
assert s.select_images(dict(d,squares=list(range(1,10))))==list(range(1,10))
assert s.select_images(dict(d,squares=[7,8,9]))==[7,8,9,0,1,2,3,4,5]
s.api=lambda *a,**kw:dict(warehouses=[dict(name='顺辉见龙亭仓库',id='1',type='RETURN_WAREHOUSE'),dict(name='顺辉见龙亭仓库',id='2',type='SALES_WAREHOUSE',effect_status='ENABLED')])
assert s.warehouses('mock')=={'2':'顺辉见龙亭仓库'}
print('PASS square-first and sales warehouse')
attrs[1]['values']=[dict(id='72',name='Goma')]
s.ask_model=lambda *a:dict(props={'1':[{'name':'橡胶底'}]})
assert s.attributes(d)['values']['props']['1']=='72'
s.ask_model=lambda *a:dict(props={'1':'软弹大底'})
assert '1' not in s.attributes(d)['values']['props']
print('PASS sole material translation and unknown material')
s.ask_model=lambda *a:dict(index='1')
assert s.match_category(None,{'1':'Ropa','2':'Calzado / Zapatos'},'Test')=='2'
s.ask_model=lambda *a:dict(index=23)
assert not s.match_category(None,{'2':'Calzado / Zapatos'},'Test')
print('PASS category mapping')

attrs.append(dict(id='5',name='Tipo de garantía',is_required=True,type='PRODUCT_PROPERTY',values=[dict(id='99',name='Garantía del fabricante'),dict(id='88',name='Sin garantía')]))
def estimate(c,prompt,data,photo):
 assert data['listing']['title']=='Sneakers'
 if 'unresolved' in prompt:
  assert set(data['fields'])=={'1','5'}
  return dict(props={'1':'Rubber','5':'99'})
 return dict(props={'0':'Mesh','2':'Low','5':'99'})
s.ask_model=estimate
r=s.attributes(dict(d,listing=dict(title='Sneakers')))
assert r['values']['props']=={'0':'10','1':'72','2':'12','5':'88'} and set(r['inferred'])=={'1','5'}
attrs[-1]['values'].pop()
assert '5' not in s.attributes(dict(d,listing=dict(title='Sneakers')))['values']['props']
print('PASS inferred material, no unsupported warranty on fallback')

attrs[1]['values'].append(dict(id='73',name='MD'))
product=dict(d,listing=dict(title='Tenis ligeros'))
s.ask_model=lambda *a:dict(props={})
r=s.attributes(product)
assert r['values']['props']['1']=='73' and r['local']==['1']
s.ask_model=lambda *a:dict(props={'sole_material':['invalid',{'value_id':'72'},'73']}) if 'unresolved' in a[1] else {}
r=s.attributes(product)
assert r['values']['props']['1']=='72' and r['inferred']==['1'] and not r['local']
s.ask_model=lambda *a:dict(props={'1':'EVA'})
r=s.attributes(dict(d,listing=dict(title='Tenis casuales')))
assert r['values']['props']['1']=='72' and r['local']==['1']
attrs[1]['values']=[dict(id='999',name='Wood')]
assert '1' not in s.attributes(product)['values']['props']
print('PASS sole ranking, local suggestion, no invented IDs')
