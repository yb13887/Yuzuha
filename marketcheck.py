import service as s,suppliers as m
urls=['https://detail.1688.com/offer/123.html','https://item.taobao.com/item.htm?id=123','https://detail.tmall.com/item.htm?id=123','https://mobile.yangkeduo.com/goods.html?goods_id=123']
for i,url in enumerate(urls):
 info=m.identify(url)
 assert info[1]=='0'+str(3+i)+'123'
 pic='https://img.pddpic.com/test.jpeg' if i==3 else 'https://img.alicdn.com/test.jpg'
 assert m.allowed_image(info,pic) and not m.allowed_image(info,'https://img.alicdn.com.fake.com/x.jpg')
 page=dict(title='休闲运动鞋',colors=['黑色','白色'],sizes=['39','40码','42'],prices=['30','25'],tiers=[['1','9','30'],['10','','25']],images=[pic])
 item,links=m.market_data(info,page,15)
 assert links==[pic] and len(s.variants(item,''))==6
 assert item['price']==('25' if i==0 else '')
 page['tiers']=[];page['prices']=['32.00']
 assert m.market_data(info,page,1)[0]['price']=='32.00'
print('PASS 4 suppliers, image scope, tier price, SKU generation')
info=m.identify(urls[0])
page=dict(title='休闲鞋',colors=['1','2'],sizes=['39','40'],prices=['368.00','368'],tiers=[['1','','368.00'],['1','','368']],images=['https://cbu01.alicdn.com/img/ibank/x!!123-0-cib.jpg'])
item,links=m.market_data(info,page,1)
assert float(item['price'])==368 and links==page['images']
page['masked']=True
assert not m.market_data(info,page,1)[0]['price']
print('PASS CDN punctuation, equal quotes, hidden prices')
info=m.identify(urls[0])
page=dict(title='运动鞋',prices=['25'],tiers=[],images=['https://cbu01.alicdn.com/img/x!!1.jpg'],minOrder=3,colors=['黑色'],sizes=['39'],stock=[['黑色','39',0],['白色','40',888]])
assert m.market_data(info,page,1)[0]['price']==''
out=m.market_data(info,page,3)[0]
assert out['price']=='25' and out['supply']['inventory']==[['黑色','39',0]]
page.update(offers=[['券后价','20']])
assert m.market_data(info,page,3)[0]['price']==''
page.update(offers=[],range=True)
assert m.market_data(info,page,3)[0]['price']==''
print('PASS minimum, labelled quotes, visible stock, range')
