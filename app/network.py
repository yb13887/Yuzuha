"""Network settings shared by API calls, diagnostics and the update checker."""
import subprocess,urllib.parse,concurrent.futures,os,re,socket,ssl,time,urllib.request as web,urllib.error as err
from pathlib import Path
HOME=Path(os.getenv('LOCALAPPDATA',str(Path.home())))/'FloraShoes'
PREF=HOME/'network.txt'
def validate(value):
 if value in ('auto','system','direct'):return value
 m=re.fullmatch(r'http://([A-Za-z0-9.-]+):([0-9]{1,5})',value)
 if not m or not 0<int(m[2])<65536:raise ValueError('代理格式应为 http://主机:端口，不含密码')
 return value
def setting():
 return validate(PREF.read_text(encoding='utf8').strip()) if PREF.exists() else 'auto'
def save(value):
 value=validate(value)
 HOME.mkdir(exist_ok=True,parents=True)
 tmp=PREF.with_suffix('.tmp')
 tmp.write_text(value,encoding='utf8');tmp.replace(PREF)
 return '已保存，网络请求立即生效。请重启 Yuzuha 使平台窗口也使用新设置。'
def domestic(link):
 host=urllib.parse.urlsplit(link).hostname or ''
 return any(host==d or host.endswith('.'+d) for d in ('sooxie.com','xiecdn.com','huomancang.com','qihangkids.com'))
def proxies(link=''):
 mode=setting()
 if mode=='auto':mode='direct' if domestic(link) else 'system'
 if mode=='system':return web.getproxies()
 return {} if mode=='direct' else {'https':mode,'http':mode}
def curl_args(link):
 mode=setting()
 proxy=proxies(link).get('https','')
 if mode in ('system','auto') and web.proxy_bypass(urllib.parse.urlparse(link).hostname):proxy=''
 if '@' in proxy:return None
 return ['--proxy',proxy,'--noproxy',''] if proxy else ['--noproxy','*']
def message(e):
 cause=getattr(e,'reason',e)
 if isinstance(cause,ssl.SSLCertVerificationError):return '证书校验失败，请检查系统时间、证书和代理'
 if isinstance(cause,ssl.SSLError):return 'HTTPS 握手中断，请检查网络或代理'
 if isinstance(cause,socket.gaierror):return '域名解析失败，请检查 DNS'
 if isinstance(cause,TimeoutError):return '网络连接超时，请检查网络或代理'
 if isinstance(cause,ConnectionResetError):return '连接被重置，请检查网络或代理'
 if '407' in str(cause):return '代理需要身份验证'
 return '网络连接失败，请检查网络和代理设置'
def http(code,detail=''):
 d=detail.lower()
 if 'unsupported_country' in d or 'region not supported' in d or 'country, region' in d:return '服务在当前地区不可用'
 if code==402 or 'insufficient_quota' in d or 'insufficient balance' in d:return '余额或额度不足，请检查账户用量和账单'
 return {401:'认证失败，请核对密钥或授权',403:'访问被拒绝，请检查接口权限和服务可用范围',407:'代理需要认证',429:'请求受限，请稍后再试并检查频率与额度',404:'接口路径或模型不可用'}.get(code,'服务暂时不可用' if code>=500 else '接口拒绝请求')
def ai_error(e):
 try:detail=e.read(8192).decode('utf8','replace')
 except Exception:detail=''
 return 'HTTP '+str(e.code)+' · '+http(e.code,detail)
class NoRedirect(web.HTTPRedirectHandler):
 def redirect_request(self,*args):return None
def request(u,data=None,h=None,limit=12000000,timeout=55,attempts=2):
 opener=web.build_opener(web.ProxyHandler(proxies(u)),NoRedirect())
 req=web.Request(u,data,{'User-Agent':'Yuzuha/Windows',**(h or {})})
 if data is not None or '/token/' in u:attempts=1
 for n in range(attempts):
  try:
   with opener.open(req,timeout=timeout) as r:
    b=r.read(limit+1)
    if len(b)>limit:raise ValueError('文件过大')
    return b
  except err.HTTPError as e:
   if e.code not in (408,502,503,504) or n+1==attempts:raise
   e.close()
  except (err.URLError,ConnectionError,TimeoutError) as e:
   if n+1==attempts or isinstance(getattr(e,'reason',e),ssl.SSLCertVerificationError):raise
  time.sleep(.5)
TARGETS={'GitHub 更新清单':'https://raw.githubusercontent.com/yb13887/Yuzuha/main/VERSION','GitHub 下载':'https://codeload.github.com/','DeepSeek':'https://api.deepseek.com/models','OpenAI':'https://api.openai.com/v1/models','TikTok 授权':'https://auth.tiktok-shops.com/','TikTok Shop':'https://open-api.tiktokglobalshop.com/','幸福街':'https://sooxie.com/','1688':'https://www.1688.com/','淘宝':'https://www.taobao.com/','天猫':'https://www.tmall.com/','拼多多':'https://mobile.yangkeduo.com/','货满仓':'https://www.huomancang.com/','启航':'https://www.qihangkids.com/'}
def diagnose():
 def probe(row):
  name,u=row
  try:
   curl=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32'/'curl.exe'
   if name in ('幸福街','货满仓','启航') and curl.is_file() and curl_args(u) is not None:
    p=subprocess.run([str(curl),'--disable','--silent','--max-time','8','--output','NUL','--write-out','%{http_code}',*curl_args(u),'--url',u],capture_output=True,creationflags=0x08000000,timeout=10)
    if p.returncode:return name,{6:'域名解析失败',7:'连接失败',28:'请求超时',35:'HTTPS 握手中断',60:'证书校验失败'}.get(p.returncode,'下载连接失败 '+str(p.returncode))
    code=int(p.stdout)
   else:
    with web.build_opener(web.ProxyHandler(proxies(u)),NoRedirect()).open(web.Request(u,headers={'User-Agent':'Yuzuha/Windows'}),timeout=7) as r:code=r.status
  except err.HTTPError as e:code=e.code;e.close()
  except Exception as e:return name,message(e)
  tip='可达' if 200<=code<300 else '可达，发生跳转' if 300<=code<400 else '可达，未发送凭据' if code==401 else '可达，根路径无页面' if code==404 and u.endswith('/') else http(code)
  return name,'HTTP '+str(code)+' · '+tip
 with concurrent.futures.ThreadPoolExecutor(7) as pool:return list(pool.map(probe,TARGETS.items()))
