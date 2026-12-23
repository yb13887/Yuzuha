"""Public product pages. Keep identifiers as strings, including 18-digit IDs."""
import html,re
from urllib.parse import urlsplit,parse_qs
HMC='www.huomancang.com'
QH='www.qihangkids.com'
MARKETS={'1688':'03','淘宝':'04','天猫':'05','拼多多':'06'}
def identify(link):
 u=urlsplit(link.strip())
 if u.scheme not in ('http','https'):return
 host=u.netloc.lower()
 m=re.fullmatch(r'/offer/([0-9]{1,24})\.html',u.path)
 if host=='detail.1688.com' and m:return '1688','03'+m[1],'https://'+host+u.path
 targets={'item.taobao.com':('淘宝','/item.htm','id'),'detail.tmall.com':('天猫','/item.htm','id'),'mobile.yangkeduo.com':('拼多多','/goods.html','goods_id')}
 if host in targets:
  name,path,key=targets[host]
  ids=parse_qs(u.query).get(key,[])
  if u.path==path and len(ids)==1 and re.fullmatch('[0-9]{1,24}',ids[0]):
   return name,MARKETS[name]+ids[0],'https://'+host+path+'?'+key+'='+ids[0]
 if host in (HMC,HMC[4:]) and u.path=='/store/goods.html':
  ids=parse_qs(u.query).get('uid',[])
  if len(ids)==1 and re.fullmatch('[0-9]{1,24}',ids[0]):
   return '货满仓','01'+ids[0],'https://'+HMC+u.path+'?uid='+ids[0]
 m=re.fullmatch('/products/([0-9]{1,20})/?',u.path)
 if host in (QH,QH[4:]) and m:
  return '启航童鞋','02'+m[1],'https://'+QH+'/products/'+m[1]+'/'

def allowed_image(info,link):
 if not info:return False
 if info[0] in MARKETS:
  roots=r'(?:pddpic|yangkeduo)' if info[0]=='拼多多' else r'(?:alicdn|taobaocdn)'
  return bool(re.fullmatch(r'https://(?:[a-z0-9-]+\.)*'+roots+r'\.com/[a-zA-Z0-9_./%+@!~-]+\.(?:png|jpe?g|webp|avif)',link,re.I))
 if info[0]=='货满仓':
  return bool(re.fullmatch(r'https://statics-master\.huomancang\.com/\d+/'+info[1][2:]+r'/(?:window|detail)/[\w.-]+\.(?:jpe?g|png)',link,re.I))
 return bool(re.fullmatch(r'https://www\.qihangkids\.com/product-media/seo/[\w-]+-'+info[1][2:]+r'\.(?:jpe?g|png)',link,re.I))

def parse(info,raw):
 site,pid,link=info
 def clean(v):return html.unescape(re.sub('<[^>]*>','',v)).strip()
 def one(pattern):
  m=re.search(pattern,raw,re.S|re.I)
  return clean(m[1]) if m else ''
 facts={'来源':site,'网页标题':one(r'<title>(.*?)</title>')[:160]}
 price=''
 if site=='货满仓':
  model=one(r'<h1\b[^>]*>[^<]*(?:<em[^>]*>.*?</em>)?\s*货号[:：]\s*([^<]+)</h1>')
  price=one(r'class="m-wholesale-money[^"]*">([^<]+)')
  if not re.fullmatch(r'\d+(?:\.\d+)?',price) or float(price)<=0:price=''
  colors=[clean(t) for t in re.findall(r'class="m-prop-name[^"]*">([^<]+)',raw)]
  sizes=[t.strip() for t in re.findall(r'class="m-sku-size[^"]*">([^<]+)',raw) if re.fullmatch(r'\s*\d{2}\s*',t)]
  urls=re.findall(r'https://statics-master\.huomancang\.com/\d+/\d+/(?:window|detail)/[\w.-]+\.(?:jpe?g|png)',raw,re.I)
 else:
  fields={clean(k):clean(v) for k,v in re.findall(r'<dt>(.*?)</dt>\s*<dd>(.*?)</dd>',raw,re.S)}
  model=fields.get('货号','')
  if model!=pid[2:]:raise ValueError('启航商品货号不匹配')
  colors=re.split('[、，,]',fields.get('颜色',''))
  facts['报价说明']=fields.get('批发价','请询价')[:160]
  span=re.fullmatch(r'(\d\d)\s*[-–—~至]\s*(\d\d)\s*码?',fields.get('尺码',''))
  sizes=list(map(str,range(int(span[1]),int(span[2])+1))) if span else []
  urls=re.findall(r'<meta property="og:image" content="([^"]+)"',raw)
 images=list(dict.fromkeys(u for u in urls if allowed_image(info,u)))
 if not model or not images:raise ValueError(site+' 未公开有效货号或商品图片，请确认商品链接和上架状态')
 return dict(site=site,link=link,pid=pid,model=model,price=price,colors=','.join(dict.fromkeys(filter(None,colors))),sizes=list(dict.fromkeys(sizes)),facts=facts,grams='',packed=0,cached=False),images

def market_data(info,page,qty):
 site,pid,link=info
 if not isinstance(page,dict) or site not in MARKETS:raise ValueError('请在平台窗口中打开商品详情页')
 name=str(page.get('title','')).strip()[:180]
 if not name:raise ValueError('未识别商品标题')
 model=str(page.get('model',''))
 if not re.fullmatch(r'[\w.-]{2,32}',model):model='M'+pid
 def money(v):return bool(re.fullmatch(r'\d{1,7}(\.\d{1,2})?',str(v)) and float(v)>0)
 def distinct(values):
  return list({int(round(float(v)*100)):v for v in values}.values())
 prices=distinct(str(v) for v in page.get('prices',[]) if money(v))
 tiers=set()
 if site=='1688':
  for row in page.get('tiers',[]):
   if not isinstance(row,list) or len(row)!=3:continue
   low,high,price=map(str,row)
   if low.isdigit() and int(low)>0 and (not high or high.isdigit() and int(high)>=int(low)) and money(price):
    tiers.add((int(low),int(high or 0),str(int(float(price))) if float(price).is_integer() else price))
 matches=[row for row in sorted(tiers) if row[0]<=qty and (not row[1] or qty<=row[1])]
 price=prices[0] if len(prices)==1 and not tiers else ''
 if matches:
  hits=distinct(r[2] for r in matches if r[0]==matches[-1][0])
  if len(hits)==1:price=hits.pop()
 notes='；'.join(str(l)+('–'+str(h) if h else ' 起')+' ¥'+v for l,h,v in sorted(tiers)) if tiers else '、'.join('¥'+v for v in prices[:6])
 limits=[l for l,h,v in tiers]
 minimum=page.get('minOrder') if site=='1688' else 0
 if not isinstance(minimum,int) or not 0<minimum<=999999:minimum=min(limits,default=0)
 offers=[]
 for pair in page.get('offers',[]):
  if isinstance(pair,list) and len(pair)==2 and re.fullmatch('[一-鿿]{2,6}',str(pair[0])) and money(pair[1]):
   offers.append((str(pair[0]),str(pair[1])))
 if offers and not page.get('masked'):
  notes+=' · '+' / '.join(k+' ¥'+v for k,v in offers)
  if not tiers and (len(distinct(prices+[v for k,v in offers]))>1 or any(k not in ('单买价','单独购买','单人购买') for k,v in offers)):
   price=''
 if page.get('range') and not tiers:price='';notes+=' · 区间报价，需核对规格'
 if minimum:
  notes+=' · 起订 '+str(minimum)
  if qty<minimum:price='';notes+=' · 当前数量不足'
 if page.get('masked'):
  price=''
  notes='报价被隐藏，请登录或验证后查看'
 others=[v for v in page.get('otherSizes',[]) if isinstance(v,str) and len(v)<=32]
 if others and not page.get('sizes'):notes+=' · 页面原规格 '+' / '.join(others[:12])+'（未转换为鞋码）'
 colors=[v.strip() for v in page.get('colors',[]) if isinstance(v,str) and 0<len(v.strip())<=32]
 sizes=[v.rstrip('码') for v in page.get('sizes',[]) if isinstance(v,str) and re.fullmatch('[0-9]{2}码?',v) and 15<=int(v[:2])<=48]
 urls=list(dict.fromkeys(u for u in page.get('images',[]) if isinstance(u,str) and allowed_image(info,u)))[:36]
 if not urls:raise ValueError('没有可读取的商品图片，请确认商品已加载')
 inventory=[]
 for row in page.get('stock',[])[:80]:
  if isinstance(row,list) and len(row)==3 and (not row[0] or row[0] in colors) and str(row[1]).rstrip('码') in sizes and isinstance(row[2],int) and 0<=row[2]<100000000:
   inventory.append([row[0] or '页面当前款',str(row[1]).rstrip('码'),row[2]])
 return dict(supply=dict(inventory=inventory,minimum=minimum,qty=qty),site=site,link=link,pid=pid,model=model,price=price,colors=','.join(dict.fromkeys(colors)),sizes=list(dict.fromkeys(sizes)),facts={'网页标题':name,'来源':site,'报价说明':notes or '未读取到明确标价'},grams='',packed=0,cached=False),urls
