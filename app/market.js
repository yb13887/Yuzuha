function readMarket(site,id,manual){
 const loc=new URL(location.href),host=loc.hostname
 const ali=site===1||site===2
 const ok=site===0?/^(detail|m)\.1688\.com$/.test(host)&&loc.pathname==='/offer/'+id+'.html':
  ali?/^(item\.taobao\.com|detail\.tmall\.com|h5\.m\.taobao\.com|detail\.m\.tmall\.com)$/.test(host)&&loc.searchParams.get('id')===id:
  /^(mobile\.yangkeduo\.com|mobile\.pinduoduo\.com)$/.test(host)&&loc.searchParams.get('goods_id')===id
 const text=(document.body?.innerText||'').slice(0,24000)
 if(!ok||/请完成验证|请拖动滑块|请完成安全验证|扫码登录|账号密码登录|请先登录后查看|安全校验/.test(text))return 'login'
 if(!manual&&document.readyState!=='complete')return 'wait'
 const all=(s,el=document)=>[...el.querySelectorAll(s)]
 const clean=s=>(s||'').replace(/\s+/g,' ').trim()
 const get=s=>all(s).map(el=>clean(el.innerText||el.content)).find(Boolean)||''
 let title=(get('h1,[class*="mainTitle"],[class*="titleText"],[class*="goods-name"],[class*="goodsName"],[class*="offer-title"],meta[property="og:title"]')||document.title).slice(0,180)
 const lines=text.split('\n').map(clean).filter(Boolean)
 if(site===0)title=get('.module-od-title h1,.od-offer-title,[class*="offer-title"],meta[property="og:title"]')||document.title.replace(/[-_ ]*阿里巴巴.*$/,'')||title
 if(site===3&&/^拼多多(商城)?$/.test(title)){
  const start=lines.findIndex(l=>/^已拼/.test(l))
  title=lines.slice(Math.max(0,start+1),Math.max(0,start+1)+6).find(l=>l.length>=10&&!/送达|发货|退款|优惠|配送|领取|评价|下单|登录/.test(l))||title
 }
 title=clean(title).slice(0,180)
 if(title.length<4||/登录|已下架|宝贝不存在|商品不存在|商品已售罄|安全验证/.test(title))return 'wait'
 const links=new Set(),goodHost=site===3?/(^|\.)pddpic\.com$|(^|\.)yangkeduo\.com$/:/(^|\.)alicdn\.com$|(^|\.)taobaocdn\.com$/
 const reject='[class*="recommend" i],[class*="similar" i],[class*="guess" i],footer,header,[class*="avatar" i],[class*="shopLogo" i]'
 function collect(el){
  if(el.closest(reject))return
  const raw=el.getAttribute('data-ks-lazyload')||el.getAttribute('data-lazyload')||el.getAttribute('data-src')||el.getAttribute('data-lazy-src')||el.getAttribute('data-original')||el.currentSrc||el.src||el.content||el.style.backgroundImage?.match(/url\(["']?([^"')]+)/)?.[1]
  if(!raw)return
  try{
   const u=new URL(raw,loc)
   if(!goodHost.test(u.hostname)||!/^https?:$/.test(u.protocol)||u.port||u.username||u.password)return
   let path=u.pathname.replace(/(\.(?:png|jpe?g|webp))_.+$/i,'$1')
   if(!/\.(?:png|jpe?g|webp|avif)$/i.test(path)||/logo|icon|avatar|sprite|qrcode/i.test(path))return
   const src='https://'+u.hostname+path
   links.add(src);return src
  }catch{}
 }
 for(const node of all('meta[property="og:image"],[class*="gallery" i] img,[class*="swiper" i] img,[class*="carousel" i] img,[class*="preview" i] img,[class*="sku" i] img,[class*="prop" i] img,[class*="sku" i] [style*="background-image"],[class*="slider" i] img,[class*="mainPic" i] img,[class*="offer-img"] img'))collect(node)
 for(const node of all('img')){
  if(node.naturalWidth<300||node.naturalHeight<300||node.closest('a[href*="item.htm"],a[href*="goods.html"],a[href*="/offer/"]'))continue
  if(node.getBoundingClientRect().top+scrollY<1800)collect(node)
 }
 for(const node of all('#description img,#desc img,[class*="desc" i] img,[class*="detailContent"] img,[class*="detail-img"] img'))collect(node)
 if(!links.size)return 'wait'
 const colors=new Set(),sizes=new Set()
 const add=(set,v)=>{if(v&&v.length<=32&&!/购买|库存|销量|加入|优惠|配送|运费|评价|已选|客服|店铺|推荐|登录|手机|账号/.test(v))set.add(v)}
 const extraSizes=new Set()
 function readSize(v){
  if(/^\d\d码?$/.test(v))add(sizes,v)
  else if(/^(?:[2-9]?X{0,4}[SL]|M|均码)(?:【.*】)?$/i.test(v))add(extraSizes,v)
 }
 const specs=site===0?[]:all('[class*="skuItem--"],[class*="sku-item"],[class*="propItem"],[class*="prop-item"],[class*="sku-select"]')
 for(const block of specs){
  const [label,...opts]=(block.innerText||'').split('\n').map(clean)
  if(!/^(颜色分类|颜色|款式分类|尺码|鞋码)[:：]?$/.test(label))continue
  for(const opt of opts){
   if(/^(?:尺码|鞋码|颜色分类|颜色|数量)[:：]?$/.test(opt))break
   if(!opt||/切换|模式|更多|收起|展开|查看|选择|尺码表|[¥￥]/.test(opt))continue
   if(/尺码|鞋码/.test(label))readSize(opt)
   else if(!/毫米|件套|套装|\dmm|含钴/.test(opt))add(colors,opt)
  }
 }
 if(site===3)for(const key of all('.sku-specs-key')){
  const label=clean(key.innerText),opts=clean(key.parentElement.innerText).slice(label.length)
  for(const opt of opts.split(/[、,，\s]+/)){
   if(/^颜色(分类)?$/.test(label))add(colors,opt)
   if(/^(鞋码|尺码)$/.test(label))readSize(opt)
  }
 }
 const scope=site===0?get('.module-od-sku-selection'):''
 const skuLines=scope?all('.module-od-sku-selection')[0].innerText.split('\n').map(clean).filter(Boolean):lines
 const needColors=!colors.size,needSizes=!sizes.size&&!extraSizes.size
 for(let i=0;i<skuLines.length;i++){
  const m=skuLines[i].match(/^(颜色分类|颜色|尺码|鞋码)[:：]?\s*(.*)$/)
  if(!m)continue
  const isColor=m[1].startsWith('颜色')
  if(isColor?!needColors:!needSizes)continue
  for(const v of [m[2],...skuLines.slice(i+1,i+40)]){
   if(!v)continue
   if(/^(尺码|颜色|数量|购买|参数|配送|服务|评价|运费|发货|加入|商品|店铺|已选|立即|领券|保障|支持|合计)/.test(v))break
   for(const t of v.split(/[、,，\s]+/)){
    if(!isColor)readSize(t)
    else if(/色|白|灰|蓝|粉|棕|米|红|黑|紫|绿|黄|卡其|咖/.test(t)||scope&&/^\d{1,3}$/.test(t))add(colors,t)
   }
  }
 }
 const swatches=[],stock=[]
 for(const el of all('[class*="sku" i] img,[class*="prop" i] img,[class*="sku" i] [style*="background-image"]')){
  const wrapper=el.closest('[title],li,button,[class*="skuValue"],[class*="sku-filter-button"]')
  const name=[el.alt,el.title,wrapper?.title,wrapper?.innerText].map(clean).find(n=>colors.has(n))
  if(!name)continue
  const src=collect(el)
  if(src&&!swatches.some(x=>x[0]===name))swatches.push([name,src])
 }
 const active=all('.sku-filter-button.active,[aria-selected="true"],[aria-checked="true"],[class*="skuValue"][class*="selected" i]').map(el=>clean(el.title||el.innerText)).filter(v=>colors.has(v))
 const selected=colors.size===1?[...colors][0]:new Set(active).size===1?active[0]:''
 for(let n=0;n<skuLines.length;n++){
  const size=skuLines[n]
  if(!sizes.has(size))continue
  for(const line of skuLines.slice(n+1,n+5)){
   if(sizes.has(line)||/定制|颜色|已选/.test(line))break
   const match=line.match(/^库存\s*[:：]?\s*(\d{1,8})\s*(双|件|个)?$/)
   if(match){stock.push([selected,size,Number(match[1])]);break}
  }
 }
 const model=text.match(/(?:商家货号|货号|款号)[\s:：]*([A-Za-z0-9][-A-Za-z0-9._]{1,32})/)?.[1]||''
 const priceBlocks=all('[class*="price" i],[class*="ladder" i],[class*="rangePrice"]').filter(n=>!n.closest(reject)).map(n=>n.innerText||'').filter(t=>t.length<300&&/\d/.test(t))
 const masked=/[¥￥]\s*[\d.]*[?？*＊]/.test(text)
 if(masked&&!manual)return 'login'
 const compact=t=>clean(t).replace(/(\d)\s*\.\s*(\d)/g,'$1.$2')
 const tiers=[]
 if(site===0){
  for(const el of all('[class*="price" i],[class*="range" i],tr')){
   const txt=compact(el.innerText)
   if(el.closest(reject)||txt.length>70)continue
   const amounts=txt.match(/[¥￥]\s*\d+(?:\.\d{1,2})?/g)||[]
   const bands=[...txt.matchAll(/(?:≥|>=)?\s*(\d+)\s*(?:[-~–至]\s*(\d+))?\s*(?:双|件|个|套)(?:起批|以上)?/g)]
   if(amounts.length===1&&bands.length===1)tiers.push([bands[0][1],bands[0][2]||'',amounts[0].slice(1).trim()])
  }
 }
 const prices=priceBlocks.flatMap(t=>[...compact(t).matchAll(/[¥￥]\s*(\d+(?:\.\d{1,2})?)/g)].map(m=>m[1]))
 if(!prices.length){
  const visible=compact(lines.slice(0,100).join(' ')).match(/[¥￥]\s*(\d+(?:\.\d{1,2})?)(?![\d.,?？*＊]|\s*[-~至])/)
  if(visible)prices.push(visible[1])
 }
 const meta=get('meta[property="product:price:amount"],meta[itemprop="price"]')
 if(meta)prices.push(meta)
 if(masked){prices.length=0;tiers.length=0}
 const offers=[]
 const labels='拼单价|发起拼单|参与拼单|拼团价|单独购买|单买价|单人购买|券后价|券后|到手价|活动价|优惠价|促销价|原价|日常价|折后价|补贴价'
 const zones=[...priceBlocks,...lines.slice(0,90).filter(l=>l.length<60)]
 for(const el of all('button,[role="button"],[class*="buy" i],[class*="group" i]')){
  if(el.closest(reject))continue
  const value=(el.innerText||'').trim()
  if(value.length<40&&/[¥￥]/.test(value)&&new RegExp(labels).test(value))zones.push(value)
 }
 for(const zone of zones){
  const t=compact(zone).replace(/(\d)\s+\.(?=\d)/g,'$1.')
  for(const pattern of [new RegExp('('+labels+')[：: ]*[¥￥]?\\s*(\\d+(?:\\.\\d{1,2})?)(?![.\\d?？~\\-])','g'),new RegExp('[¥￥]\\s*(\\d+(?:\\.\\d{1,2})?)\\s*('+labels+')','g')]){
   for(const m of t.matchAll(pattern)){
    const pair=/^\d/.test(m[1])?[m[2],m[1]]:[m[1],m[2]]
    if(!masked&&!offers.some(o=>o.join()===pair.join()))offers.push(pair)
   }
  }
 }
 const minOrder=site===0?Number(text.match(/(\d{1,6})\s*(?:双|件|个|套)\s*起批/)?.[1]||text.match(/起订量\s*[:：]?\s*(\d{1,6})/)?.[1]||0):0
 const range=zones.some(z=>/[¥￥]\s*\d+(?:\.\d+)?\s*[-~至–]\s*[¥￥]?\s*\d/.test(compact(z)))
 const result={title,model,masked,minOrder,range,offers:offers.slice(0,12),stock:stock.slice(0,80),swatches:swatches.slice(0,40),otherSizes:[...extraSizes].slice(0,30),colors:[...colors].filter(v=>!/颜色|分类|尺码/.test(v)).slice(0,40),sizes:[...sizes].filter(v=>/^\d\d码?$/.test(v)).slice(0,38),prices:[...new Set(prices)].slice(0,20),tiers:tiers.slice(0,40),images:[...links].slice(0,36)}
 if(!manual&&(!result.sizes.length||!result.colors.length||result.images.length<2))return 'wait'
 return result
}
