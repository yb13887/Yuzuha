import service as s, tempfile,zipfile,packs
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
 packs.ROOT=Path(td)
 file='2387768_幸福街原包_20261222_120000_001.zip'
 with zipfile.ZipFile(packs.ROOT/file,'w') as z:
  for i in range(12):z.writestr('主图/'+str(i)+'.jpg',b'\xff\xd8\xff'+bytes([i]))
  z.writestr('../outside.txt',b'test')
 raw='<p>货号：C82</p><p>颜色：米绿 灰红 黑色</p><p>尺码：39-46</p>'
 s.supplier_bytes=lambda u:raw.encode()
 x=s.source('https://shunheng.sooxie.com/detail/2387768',36,file)
 assert x['packed']==12 and len(x['pics'])==12
 rows=s.variants(x,'')
 assert len(rows)==24 and rows[0][0]=='C82-BeigeGreen-39' and rows[-1][0]=='C82-Black-46'
 assert not (packs.ROOT.parent/'outside.txt').exists()
 print('PASS ZIP priority, English SKU, 24 rows')
