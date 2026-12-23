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
