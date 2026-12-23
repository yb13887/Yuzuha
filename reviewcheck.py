import service as s
s.ONLINE=False
s.active_ai=lambda:('mock','mock')
photos=list(range(36))
d=dict(photos=list(map(str,photos)),squares=photos)
calls=[]
def fake(c,prompt,info,pics):
 pics=list(map(int,pics))
 refs=info['referenceCount']
 calls.append(pics[refs:])
 rows=[]
 for j,n in enumerate(pics,1):
  if n==4 and len(calls)==1:continue
  if n==14 and len(calls)==2:rows.append([j,True,False,False,88])
  rows.append([str(j),'false',0,'true' if n in (4,14,18,24) else False,'93.4'])
 return dict(reviews=rows,specPages=[len(pics)],sizePages=None)
s.ask_model=fake
meta={}
assert s.select_images(d,meta)==[4,14,18,24]
assert calls==[photos[:12],photos[12:24],photos[24:],[4,14]]
assert meta['skippedReviews']==0 and 23 in meta['specPages']
def partial(c,prompt,info,pics):
 return dict(reviews=[dict(index=i,hasChinese=False,cluttered=False,usable=True,score=89.5) for i,n in enumerate(pics,1) if n=='15'])
s.ask_model=partial
assert s.select_images(d,meta)==[15] and meta['skippedReviews']==35
s.ask_model=lambda *args:dict(reviews=[[1,'?',False,True,99]])
try:s.select_images(d,meta);raise AssertionError
except ValueError as e:assert '无需再次下载' in str(e)
print('PASS 36 images, missing/duplicate indexes, partial results, score formats, fail closed')

