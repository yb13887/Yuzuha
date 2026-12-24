using System;
using System.IO;
using System.Windows.Forms;
using System.Text.RegularExpressions;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

partial class Yuzuha {
 Form mallWindow;
 WebView2 mallBrowser;
 readonly Form[] market=new Form[4];
 readonly int[] epochs=new int[5];
 readonly WebView2[] keepAlive=new WebView2[5];
 static readonly string[] homes={"https://www.1688.com/","https://www.taobao.com/","https://www.tmall.com/","https://mobile.yangkeduo.com/personal.html","https://sooxie.com/"};
 void Notify(string message){
  if(!IsDisposed&&!view.IsDisposed&&view.CoreWebView2!=null)view.CoreWebView2.PostWebMessageAsString(message);
 }
 readonly string[] lastKnown=new string[5];
 void State(int site,string state){
  if(state=="in"||state=="out")lastKnown[site]=state;
  if(state=="verify"||state=="itemLogin")lastKnown[site]=null;
  if((state=="unknown"||state=="read"||state=="timeout")&&lastKnown[site]=="in")state="lastIn";
  Notify("state:"+site+":"+state);
 }
 async System.Threading.Tasks.Task<string> Inspect(CoreWebView2 b){
  string value=await b.ExecuteScriptAsync(@"(()=>{
   const t=(document.body?.innerText||'').slice(0,12000)
   const on=domain=>location.hostname===domain||location.hostname.endsWith('.'+domain)
   const shown=el=>el.getBoundingClientRect().width>0&&el.getBoundingClientRect().height>0&&getComputedStyle(el).visibility!=='hidden'
   const visible=selector=>[...document.querySelectorAll(selector)].some(shown)
   if(/请拖动滑块|请完成验证|安全验证|安全校验|访问受限|请完成认证/.test(t))return 'verify'
   if(location.hostname.startsWith('login.'))return 'out'
   if(on('yangkeduo.com')||on('pinduoduo.com')){
    if(location.pathname==='/login.html'||visible('.login-box .phone-login,.login-box .qrcode-login,.login-ui-form'))return 'out'
    if(location.pathname==='/personal.html'&&visible('.nickname-wrapper .nickname')&&visible('.avatar')&&t.includes('我的订单'))return 'in'
    if(/请先登录|点击登录|立即登录/.test(t))return 'out'
    return 'unknown'
   }
   if(on('taobao.com')||on('tmall.com')){
    const signed=document.querySelectorAll('.site-nav.site-nav-status-login,.J_UserMemberWrap.member-bd-login').length>0
    const guest=visible('.site-nav-sign a,.J_UserMemberLogout .btn-login')
    if(signed&&guest)return 'unknown'
    if(signed)return 'in'
    if(guest)return 'out'
    if(on('tmall.com')||location.hostname==='www.taobao.com')return 'unknown'
   }
   if(on('sooxie.com')){
    const action=label=>[...document.querySelectorAll('a,button,span')].some(el=>el.textContent.trim()===label&&shown(el))
    if(action('退出')||action('退出登录')||action('安全退出'))return 'in'
    if(action('请登录')||action('请登陆')||location.pathname.startsWith('/user/login'))return 'out'
   }
   if(on('1688.com')){
    if(visible('[class*=userCardNew] [class*=userRow] [class*=userName],[class*=userRow] [class*=avatarLink]'))return 'in'
    if(visible('[class*=notLoginBtn],[class*=notLoginCard]'))return 'out'
   }
   if(/扫码登录|密码登录|登录注册|立即登录|请登录|请先登录|亲，请登录|短信登录/.test(t))return 'out'
   if(/退出登录|安全退出|退出账号|退出帐号|注销登录|切换账号|切换帐号/.test(t)||visible('.site-nav-user,[class*=userNick],[class*=user-nick]'))return 'in'
   return 'unknown'
  })()");
  return value=="\"in\""?"in":value=="\"out\""?"out":value=="\"verify\""?"verify":"unknown";
 }
 async System.Threading.Tasks.Task<string> WaitStatus(CoreWebView2 b,int i,int epoch){
  string last="unknown";
  for(int pass=0;pass<20;pass++){
   await System.Threading.Tasks.Task.Delay(650);
   if(IsDisposed||epoch!=epochs[i])return "unknown";
   if(string.IsNullOrEmpty(b.Source)||!b.Source.StartsWith("https://"))continue;
   string current;
   try{current=await Inspect(b);}catch{continue;}
   if(current=="in"||current=="verify"||(current=="out"&&last==current&&pass>=(i==2?7:3)))return current;
   last=current;
  }
  return last;
 }
 async System.Threading.Tasks.Task Probe(int i){
  if(test||IsDisposed||(i==4?supplier!=null:market[i]!=null))return;
  int epoch=++epochs[i];
  State(i,"checking");
  var c=new WebView2{Width=1230,Height=850};
  try{
   var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FloraShoes",i==4?"SupplierView":"Market"+i),i==4?new CoreWebView2EnvironmentOptions("--no-proxy-server"):null);
   if(IsDisposed||epochs[i]!=epoch)return;
   IntPtr handle=c.Handle;
   await c.EnsureCoreWebView2Async(env);
   var b=c.CoreWebView2;
   b.Settings.IsWebMessageEnabled=false;b.Settings.AreHostObjectsAllowed=false;
   b.NewWindowRequested+=(o,e)=>e.Handled=true;
   b.DownloadStarting+=(o,e)=>e.Cancel=true;
   b.PermissionRequested+=(o,e)=>e.State=CoreWebView2PermissionState.Deny;
   b.NavigationStarting+=(o,e)=>{Uri u;if(e.Uri!="about:blank"&&(!Uri.TryCreate(e.Uri,UriKind.Absolute,out u)||!AllowedPage(u,i)))e.Cancel=true;};
   bool loaded=false;
   b.NavigationCompleted+=(o,e)=>loaded=e.IsSuccess;
   b.Navigate(homes[i]);
   string state=await WaitStatus(b,i,epoch);
   if(!loaded&&state=="unknown")state="timeout";
   if(epochs[i]!=epoch||IsDisposed)return;
   if(i==2&&state=="out"&&lastKnown[2]=="in")state="mixed";
   State(i,state);b.Navigate("about:blank");
   if(keepAlive[i]!=null)keepAlive[i].Dispose();
   keepAlive[i]=c;c=null;
  }catch{if(epochs[i]==epoch)State(i,"unknown");}
  finally{if(c!=null)c.Dispose();}
 }
 bool probing;
 async void CheckSites(){
  if(probing||test)return;
  probing=true;
  int[] order={4,0,1,2,3};
  try{for(int i=0;i<order.Length&&!IsDisposed;i+=2){
   var a=Probe(order[i]);if(i+1<order.Length)await Probe(order[i+1]);await a;
  }}finally{probing=false;}
 }
 static bool AllowedPage(Uri u,int site){
  if(u==null||u.Scheme!="https"||!u.IsDefaultPort||u.UserInfo.Length!=0)return false;
  var roots=site==4?new[]{"sooxie.com"}:site==3?new[]{"yangkeduo.com","pinduoduo.com"}:
   site==0?new[]{"1688.com","taobao.com","alibaba.com","alipay.com"}:
   new[]{"taobao.com","tmall.com","alipay.com"};
  foreach(string h in roots)if(u.Host==h||u.Host.EndsWith("."+h,StringComparison.OrdinalIgnoreCase))return true;
  return false;
 }
 async void OpenMarket(string request){
  string[] names={"1688","淘宝","天猫","拼多多"};
  var parts=request.Split(new[]{'|'},2);
  int site;
  if(parts.Length!=2||!Int32.TryParse(parts[0],out site)||site<0||site>3){return;}
  Action<string> MarketResult=data=>Notify("market:"+site+":"+data);
  bool login=parts[1]=="login";
  if(market[site]!=null&&!market[site].IsDisposed){market[site].Activate();if(!login)MarketResult("busy");return;}
  string link=login?homes[site]:parts[1];
  Uri address;
  if(!Uri.TryCreate(link,UriKind.Absolute,out address)||!AllowedPage(address,site)){if(!login)MarketResult("invalid");return;}
  bool reuse=site==2&&mallWindow!=null&&!mallWindow.IsDisposed&&mallBrowser!=null&&!mallBrowser.IsDisposed;
  var w=reuse?mallWindow:new Form{Text="Yuzuha · "+names[site],Width=1190,Height=850,StartPosition=FormStartPosition.CenterScreen,Icon=Icon};
  market[site]=w;++epochs[site];
  var web=reuse?mallBrowser:new WebView2{Dock=DockStyle.Fill};
  var bar=new FlowLayoutPanel{Dock=DockStyle.Top,Height=54,Padding=new Padding(3)};
  var grab=new Button{Width=134,Height=36,Text=login?"登录完成，关闭":"读取当前商品"};
  var back=new Button{Width=110,Height=36,Text="返回商品页",Visible=!login};
  var skip=new Button{Width=80,Height=36,Text="跳过",Visible=!login};
  var tip=new Label{AutoSize=true,Padding=new Padding(6,10,0,0),Text=login?"请在官网完成登录。登录有效期由平台决定。":"商品页加载后自动读取。需要登录或验证时，请在本窗口完成。"};
  bar.Controls.AddRange(new Control[]{grab,back,skip,tip});if(!reuse)w.Controls.Add(web);w.Controls.Add(bar);
  bool done=false,reading=false,waiting=false,returned=false,expanded=false;
  var timer=new Timer{Interval=1800};
  int ticks=0;
  bool closed=false,canKeep=false;
  EventHandler<CoreWebView2NavigationCompletedEventArgs> navigated=null;
  FormClosingEventHandler closing=null;
  Action release=delegate{
   if(closed)return;
   closed=true;timer.Stop();timer.Dispose();market[site]=null;
   if(navigated!=null&&web.CoreWebView2!=null)web.CoreWebView2.NavigationCompleted-=navigated;
   if((login||!done)&&!IsDisposed&&!Disposing&&!(site==2&&lastKnown[2]=="in"))
    BeginInvoke(new Action(async delegate{await Probe(site);}));
   if(!done&&!login)MarketResult("cancel");
  };
  closing=(sender,e)=>{
   w.FormClosing-=closing;
   if(site==2&&canKeep&&e.CloseReason==CloseReason.UserClosing&&!IsDisposed&&!Disposing){
    e.Cancel=true;w.Hide();release();bar.Dispose();
    mallWindow=w;mallBrowser=web;
    try{web.CoreWebView2.Navigate("about:blank");}catch{mallWindow=null;mallBrowser=null;w.Dispose();}
   }else release();
  };
  w.FormClosing+=closing;
  w.Show(this);
  try{
   if(!reuse){
    var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FloraShoes","Market"+site));
    if(w.IsDisposed||closed)return;
    await web.EnsureCoreWebView2Async(env);
   }
   if(w.IsDisposed||closed)return;
   var b=web.CoreWebView2;
   if(!reuse){
    b.Settings.IsWebMessageEnabled=false;b.Settings.AreHostObjectsAllowed=false;
    b.NavigationStarting+=(o,e)=>{Uri u;if(e.Uri!="about:blank"&&(!Uri.TryCreate(e.Uri,UriKind.Absolute,out u)||!AllowedPage(u,site)))e.Cancel=true;};
    b.NewWindowRequested+=(o,e)=>{e.Handled=true;Uri u;if(w.Visible&&Uri.TryCreate(e.Uri,UriKind.Absolute,out u)&&AllowedPage(u,site))b.Navigate(e.Uri);};
    b.DownloadStarting+=(o,e)=>{e.Cancel=true;};
    b.PermissionRequested+=(o,e)=>e.State=CoreWebView2PermissionState.Deny;
   }
   string script=File.ReadAllText("app/market.js");
   Func<bool,System.Threading.Tasks.Task> collect=async manual=>{
    if(closed||done||reading||login||w.IsDisposed)return;
    reading=true;
    try{
     if(!expanded&&!manual&&AllowedPage(new Uri(b.Source),site)&&b.Source.Contains(Regex.Match(link,@"\d+(?=\.html$|$)").Value)){
      expanded=true;
      string changed=await b.ExecuteScriptAsync(@"(()=>{
       if(!/^\/(?:offer\/\d+\.html|item\.htm|goods\.html)$/.test(location.pathname)||!document.body||/安全验证|滑块|扫码登录/.test(document.body.innerText))return false;
       let changed=false;
       for(const node of document.querySelectorAll('[class*=sku i] button,[class*=sku i] [role=button]')){
        if(/^(展开全部颜色|查看全部颜色|展开全部尺码|展开全部规格)$/.test(node.innerText.trim())&&node.getBoundingClientRect().height){node.click();changed=true;}
       }
       const target=document.querySelector('#description,#desc,[class*=detailContent],[class*=detail-img]');
       if(target&&target.getBoundingClientRect().top>innerHeight){
        const y=scrollY;target.scrollIntoView();setTimeout(()=>window.scrollTo(0,y),700);changed=true;
       }
       return changed;
      })()");
      if(closed||changed=="true")return;
     }
     string code="("+script+")("+site+",'"+Regex.Match(link,@"\d+(?=\.html$|$)").Value+"',"+(manual?"true":"false")+")";
     string data=await b.ExecuteScriptAsync(code);
     if(closed||w.IsDisposed)return;
     if(data.StartsWith("{")&&data.Length<150000){
      timer.Stop();done=true;
      string status="unknown";
      try{status=await Inspect(b);}catch{}
      if(closed||w.IsDisposed){MarketResult("cancel");return;}
      State(site,status=="unknown"&&lastKnown[site]=="in"?"in":status=="unknown"?"read":status);w.Close();MarketResult(data);return;
     }
     if(data=="\"login\""){
      if(!waiting)Notify("defer:"+site);
      waiting=true;
      string state=await Inspect(b);
      if(closed||w.IsDisposed)return;
      State(site,site==2&&state=="out"?"itemLogin":state=="out"?"out":"verify");
      tip.Text="请完成登录或验证，之后会自动重读。若没有跳转，请点「返回商品页」。";
      if(state=="in"&&!returned&&b.Source!=link){returned=true;b.Navigate(link);}
     }else if(manual||ticks>=8){
      if(site==2&&data=="\"wait\""){
       var current=await Inspect(b);
       if(closed||w.IsDisposed)return;
       if(current=="in")State(site,"in");
      }
      if(!waiting)Notify("defer:"+site);
      waiting=true;tip.Text="请展开规格或滚动加载详情，再点「读取当前商品」，也可跳过。";
     }
     if(waiting)timer.Interval=3500;
    }catch{if(!closed&&!w.IsDisposed)tip.Text="页面正在切换，请加载完成后点击读取。";}
    finally{reading=false;}
   };
   grab.Click+=async delegate{if(login)w.Close();else await collect(true);};
   back.Click+=delegate{b.Navigate(link);};
   skip.Click+=delegate{w.Close();};
   bool checkedPersonal=false;
   Func<System.Threading.Tasks.Task> checkLogin=async delegate{
    if(closed||done||reading||w.IsDisposed)return;
    reading=true;
    try{
     var status=await Inspect(b);
     if(closed||w.IsDisposed)return;
     if(site==3&&status=="unknown"&&!checkedPersonal){
      var current=new Uri(b.Source);
      if(current.Host=="mobile.yangkeduo.com"&&(current.AbsolutePath=="/"||current.AbsolutePath=="/index.html")){
       checkedPersonal=true;tip.Text="正在确认拼多多登录状态…";b.Navigate(homes[site]);return;
      }
     }
     if(status=="unknown")return;
     if(site==2&&status=="out"&&lastKnown[2]=="in"&&new Uri(b.Source).Host=="www.tmall.com"){
      State(site,"mixed");tip.Text="首页显示未登录，商品页可能仍有效。请先试导入商品。";return;
     }
     State(site,status);
     tip.Text=status=="in"?"官网已登录，可直接关闭。":status=="verify"?"请完成官网验证。":"请在官网完成登录。";
    }catch{}finally{reading=false;}
   };
   timer.Tick+=async delegate{
    if(login){await checkLogin();return;}
    ticks++;await collect(false);
   };
   navigated=async delegate{
    if(closed||done||w.IsDisposed||b.Source=="about:blank")return;
    ticks=0;expanded=false;timer.Interval=1800;
    if(!login||site==1||site==2||site==3)timer.Start();
    if(login)await checkLogin();
   };
   b.NavigationCompleted+=navigated;
   b.Navigate(link);canKeep=true;
  }catch{if(!closed&&!w.IsDisposed){done=true;w.Close();if(!login)MarketResult("network");else MessageBox.Show("无法打开平台窗口，请检查 WebView2。");}}
 }
}
