import service as s,json
db={'oa':'mock-one'}
s.keys=lambda k:dict(db)
def save(g,v):
 db.clear();db.update(v)
s.persist=save
def fake(u,data=None,h=None):
 deep=u.startswith('https://api.deepseek.com/')
 assert h['Authorization']=='Bearer '+('mock-one' if deep else 'mock-two')
 if u.endswith('/models'):return json.dumps(dict(data=[dict(id='deepseek-flash' if deep else 'gpt-4.1-mini')]))
 b=json.loads(data)
 if deep:
  assert u.endswith('/chat/completions') and b['messages'][1]['content'][1]['type']=='image_url'
  return json.dumps(dict(choices=[dict(finish_reason='stop',message=dict(content='{"ok":true}'))]))
 assert u.endswith('/responses') and b['input'][0]['content'][1]['type']=='input_image'
 return json.dumps(dict(output=[dict(content=[dict(type='output_text',text='{"ok":true}')])]))
s.get=fake
for name,key in [('DeepSeek',''),('OpenAI','mock-two'),('DeepSeek','')]:
 before=dict(db)
 d=dict(provider=name,key=key,useLegacy=True)
 s.ai_settings(dict(d,op='aiTest'))
 assert db==before
 r=s.ai_settings(dict(d,op='aiSave'))
 assert 'mock' not in str(r) and r['active']==name
 assert s.ask_model(s.active_ai(),'test',{},s.image(b'\xff\xd8\xff'))['ok']
print('PASS provider isolation, test without switching, image requests, saved key reuse')
