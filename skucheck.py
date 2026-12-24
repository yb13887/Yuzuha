import service as m
from datetime import datetime,timezone,timedelta
m.ONLINE=False
a=[dict(id='11',name='Color',type='SALES_PROPERTY'),dict(id='12',name='Talla',type='SALES_PROPERTY',values=[dict(id='99',name='25')]),dict(id='13',name='Material',type='PRODUCT_PROPERTY',is_requried=True)]
rules=dict(package_dimension=dict(is_required=True))
m.api=lambda path,*args,**kw:dict(attributes=a) if path.endswith('attributes') else rules
attrs,r=m.schema('mock','123')
assert attrs[2]['is_required']
x=dict(model='C82',colors='黑色,米绿',sizes=['39'],price='40',grams='300',margin=15,rate=98,fixed=18,fx=2.98,fee=11,ret=0,aff=0,ad=0,shipping=0,currency='MXN',title='test',desc='test',pid='2387768',pics=[m.image(b'\xff\xd8\xff')])
def feed(age):
 t=(datetime.now(timezone.utc)-timedelta(seconds=age)).isoformat(timespec='seconds')
 return f'2387768,黑色,39,9,{t}\n2387768,米绿,39,5,{t}'
d=dict(color='11',size='12',warehouse='1',mode='AS_DRAFT',cat='123',feed=feed(3),mapping={'11':{'黑色':'Negro','米绿':'Beige / Verde'},'12':{'39':'#99'}},props={'13':'sample'},dims=['30','20','10'],prices={'C82-Black-39':'400.50'},limits={'C82-Black-39':8,'C82-BeigeGreen-39':3})
b,_=m.payload(x,d,attrs,r)
k=b['skus'][0]
assert k['sales_attributes'][1]['value_id']=='99' and k['price']['amount']=='400.50' and k['inventory'][0]['quantity']==8 and k['seller_sku']=='C82-Black-39'
for case in [dict(feed=feed(901)),dict(props={}),dict(dims=['','','']),dict(limits={'C82-Black-39':10}),dict(mapping={})]:
 try:m.payload(x,{**d,**case},attrs,r);raise AssertionError()
 except ValueError:pass
print('PASS mapped IDs, original SKU, row pricing, required material/dimensions, inventory bounds')

custom=dict(x,formula='(综合成本 + 50) ÷ (1 - 平台费率 - 达人佣金率) - 买家运费')
quote=m.pricing(custom)
assert quote['profit']=='50.00' or quote['profit']=='50.01'
b,_=m.payload(custom,d,attrs,r)
assert [sku['price']['amount'] for sku in b['skus']]==['400.50',quote['amount']]
assert m.pricing(dict(custom,override='499.95'))['amount']=='499.95'
assert m.pricing(dict(x,formula=m.DEFAULT_PRICE_RULE))==m.pricing(x)
for text in ['1/0','综合成本*','1.5 10','-10','0','a()','__import__("os")','综合成本 ** 3','(采购成本','1'*257,'1.5+物流成本']:
 try:m.pricing(dict(x,formula=text));raise AssertionError(text)
 except ValueError:pass
print('PASS formula validation, profit, overrides and TikTok SKU pricing')
