import service as s
from decimal import Decimal as D
for lower,upper,fee in zip([0,100,200,300,400,500,600,700,800,900,1000,1500,2000,3000,4000,5000],[100,200,300,400,500,600,700,800,900,1000,1500,2000,3000,4000,5000,15000],[14,35,54,71,90,108,126,145,163,180,212,327,453,717,838,838]):
 assert s.mx_cross(lower+1)==s.mx_cross(upper)==fee
assert s.mx_cross(15500)==D('935.50')
x=dict(currency='MXN',price=40,grams=400,L=16,W=10,H=30,fx=2.98,margin=15,fee=11,rate=97.6,fixed=31)
assert s.pricing(x)['amount']=='367.44'
assert s.pricing(dict(x,mxLocal='25'))['amount']=='401.22'
assert s.pricing(dict(x,L=10))['freight']=='115.70'
assert s.pricing(dict(x,grams=601))['freight']=='170.70'
assert s.pricing(x)['domestic']=='44.70'
assert s.pricing(dict(x,fx=3,override='400'))['freight']=='153.00'
assert s.pricing(dict(x,currency='USD',fx=6.7,rate=108,fixed=18))['freight']=='61.20'
print('PASS MX bands, local fee, dimensional weight, legacy rates ignored')

import tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
 s.HOME=Path(td)
 for currency,formula,expected in [('MXN','综合成本 × (1 + 30%)','353.47'),('USD','采购成本 + 5','10.98')]:
  test=dict(x,currency=currency,formula=formula)
  if currency=='USD':test.update(fx=6.7,rate=108,fixed=18)
  assert s.pricing(test)['amount']==expected
  assert s.run(dict(op='formulaSave',x=test))
 prefs=s.run(dict(op='formulaDefaults'))
 assert prefs['MXN']!=prefs['USD'] and prefs['USD']==formula
 s.run(dict(op='formulaSave',x=dict(currency='MXN',formula='')))
 assert s.run(dict(op='formulaDefaults'))['MXN']==''
 assert s.run(dict(op='formulaDefaults'))['USD']==formula
print('PASS custom pricing and separate currency preferences')

with tempfile.TemporaryDirectory() as td:
 s.HOME=Path(td)
 costs=s.run(dict(op='costDefaults'))
 m=dict(costs['factory']['MXN'],currency='MXN',domesticCny='20',packCny='2',otherCny='3',
        band600='110',band15000='900',overKg='100',divisor='12000',mxLocal='30')
 assert s.run(dict(op='costSave',x=dict(m,price=99,model='private')))=={k:m[k] for k in costs['factory']['MXN']}
 loaded=s.run(dict(op='costDefaults'))['saved']
 assert loaded['USD']==costs['factory']['USD']
 quote=s.pricing(dict(x,**loaded['MXN']))
 assert quote['billable']=='400' and quote['freight']=='160.60' and quote['extras']=='14.90'
 assert s.pricing(dict(x,**loaded['MXN']) | {'grams':15500})['cross']=='950.00'
 us=dict(loaded['USD'],currency='USD',price=40,grams=400,fx='5',packCny='5',otherCny='5',domesticCny='7',rate='0',fixed='0')
 assert s.pricing(us)['freight']=='7.00' and s.pricing(us)['extras']=='2.00'
 for bad in [dict(fx='0'),dict(divisor='0'),dict(band100='-1'),dict(ret='100'),dict(aff='NaN'),dict(currency='../')]:
  try:s.run(dict(op='costSave',x=m|bad))
  except ValueError:pass
  else:raise AssertionError(bad)
 assert s.run(dict(op='costDefaults'))['saved']==loaded
 assert s.pricing(x)['amount']=='367.44'
print('PASS local costs, currency isolation, overrides, legacy pricing and validation')
