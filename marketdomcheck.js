const readMarket=require('vm').runInThisContext('('+require('fs').readFileSync('app/market.js','utf8')+')')
const assert=require('assert')
const links=['https://detail.1688.com/offer/123.html','https://item.taobao.com/item.htm?id=123','https://detail.tmall.com/item.htm?id=123','https://mobile.yangkeduo.com/goods.html?goods_id=123']
for(const [i,href] of links.entries()){
 global.location={href}
 const pic=i===3?'img.pddpic.com':'cbu01.alicdn.com'
 let gallery=['1.jpg','2.jpeg','3.webp'].map(n=>({getAttribute:()=>null,src:'https://'+pic+'/img/'+n,closest:()=>null}))
 let prices=['1-9 双 ¥38.00','≥10双 ¥32.50'].map(innerText=>({innerText,closest:()=>null}))
 global.document={title:'运动休闲鞋白色',readyState:'complete',body:{innerText:'休闲运动鞋\n货号：XY11\n颜色分类\n黑色\n白色\n尺码\n39\n40\n41\n立即购买'},querySelectorAll(s){
  if(s.startsWith('meta[property="og:image"'))return gallery
  if(s.startsWith('[class*="price"'))return prices
  return []
 }}
 let result=readMarket(i,'123',false)
 assert.deepStrictEqual(result.colors,['黑色','白色'])
 assert.deepStrictEqual(result.sizes,['39','40','41'])
 assert.strictEqual(result.model,'XY11')
 assert.strictEqual(result.images.length,3)
 if(i===0)assert.deepStrictEqual(result.tiers,[['1','9','38.00'],['10','','32.50']])
 assert.strictEqual(readMarket(i,'124',true),'login')
 document.body.innerText='请完成验证'
 assert.strictEqual(readMarket(i,'123',true),'login')
 console.log('PASS market DOM fixture',i)
}
global.location={href:links[0]}
const sku={innerText:'颜色\n1\n2\n3\n4\n尺码\n39\n¥368\n库存1000双\n40\n¥368\n库存999双\n38定制不可退'}
const gallery=[1,2].map(n=>({getAttribute:()=>null,src:'https://cbu01.alicdn.com/'+n+'!!123.jpg',closest:()=>null}))
document.title='男款运动休闲鞋 - 阿里巴巴'
document.body.innerText='¥\n368\n.\n00\n1双起批\n'+sku.innerText
document.querySelectorAll=s=>s.startsWith('meta[property="og:image"')?gallery:s==='.module-od-sku-selection'||s.startsWith('[class*="skuItem')?[sku]:[]
const shoe=readMarket(0,'123',false)
assert.deepStrictEqual(shoe.colors,['1','2','3','4'])
assert.deepStrictEqual(shoe.sizes,['39','40'])
assert.deepStrictEqual(shoe.prices,['368.00'])
global.location={href:links[3]}
document.title='拼多多商城'
document.body.innerText='¥\n2?.?\n已拼100件\n夏季透气网面运动休闲鞋'
document.querySelectorAll=s=>s.startsWith('meta[property="og:image"')?gallery.map(x=>({...x,src:x.src.replace('cbu01.alicdn','img.pddpic')})):s==='.sku-specs-key'?['颜色','尺码'].map((innerText,i)=>({innerText,parentElement:{innerText:innerText+(i?'39 40':'黑色 白色')}})):[]
assert.strictEqual(readMarket(3,'123',false),'login')
assert.deepStrictEqual(readMarket(3,'123',true).prices,[])
document.body.innerText=document.body.innerText.replace('2?.?','22.8')
const cleanPage=readMarket(3,'123',false)
assert.deepStrictEqual(cleanPage.prices,['22.8'])
assert.deepStrictEqual(cleanPage.sizes,['39','40'])
assert.deepStrictEqual(cleanPage.colors,['黑色','白色'])
console.log('PASS numeric colors, split decimals, masked prices, PDD SKU')
assert.deepStrictEqual(shoe.stock,[['','39',1000],['','40',999]])
assert.strictEqual(shoe.minOrder,1)
document.body.innerText='单独购买 ¥23.9\n发起拼单 ¥22.8\n已拼100件\n时尚运动休闲鞋子黑白双色'
assert.deepStrictEqual(readMarket(3,'123',true).offers,[['单独购买','23.9'],['发起拼单','22.8']])
console.log('PASS split offers and stock')
