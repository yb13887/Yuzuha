import service as s,tempfile,json,time
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
 s.HOME=Path(td)
 calls=[]
 def fake(u):
  p=s.url.urlsplit(u)
  assert p.hostname=='auth.tiktok-shops.com'
  q=s.url.parse_qs(p.query)
  calls.append(p.path)
  if p.path.endswith('/get'):assert q['auth_code']==['mock']
  else:assert q['refresh_token']==['rotate']
  return json.dumps(dict(code=0,data=dict(access_token='mock'+str(len(calls)),refresh_token='rotate',access_token_expire_in=int(time.time())+800,refresh_token_expire_in=int(time.time())+8000,user_type=0)))
 s.get=fake
 def save(a):return s.config(dict(service='TikTok',secrets=dict(ak=a,sk='fake-secret')))
 assert '已保存' in save('fake')
 s.memory.clear()
 assert s.keys('TikTok')['ak']=='fake'
 def reject(fn):
  try:fn()
  except ValueError:return
  raise AssertionError
 reject(s.credential)
 reject(lambda:s.authorize_link('https://example.invalid/?app_key=other&code=mock'))
 assert not calls
 s.authorize_link('https://example.invalid/?app_key=fake&code=mock')
 save('fake');s.memory.clear()
 c=s.credential();assert c['tk']=='mock1'
 c['exp']=int(time.time())+10;s.persist('TikTok',c)
 assert s.credential()['tk']=='mock2'
 s.memory.clear();assert s.credential()['tk']=='mock2'
 save('different');reject(s.credential)
 assert len(calls)==2
 print('PASS app-only DPAPI restart, mismatch, exchange, renewal, rotation, app switch')
