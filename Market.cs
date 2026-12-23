using System;
using System.IO;
using System.Windows.Forms;
using System.Text.RegularExpressions;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

partial class Yuzuha {
 readonly Form[] market=new Form[4];
 readonly int[] epochs=new int[5];
 readonly WebView2[] keepAlive=new WebView2[5];
 static readonly string[] homes={"https://www.1688.com/","https://www.taobao.com/","https://www.tmall.com/","https://mobile.yangkeduo.com/","https://sooxie.com/"};
 void Notify(string message){
  if(!IsDisposed&&!view.IsDisposed&&view.CoreWebView2!=null)view.CoreWebView2.PostWebMessageAsString(message);
 }
 void State(int site,string state){Notify("state:"+site+":"+state);}
 async System.Threading.Tasks.Task<string> Inspect(CoreWebView2 b){
  return (await b.ExecuteScriptAsync(@"(()=>{
   const t=(document.body?.innerText||'').slice(0,12000);
   if(/滑块|请完成验证|安全验证|安全校验|访问受限|请完成认证/.test(t))return 'verify';
   if(/扫码登录|密码登录|登录注册|立即登录|请登录|请先登录|亲，请登录|短信登录/.test(t)||location.hostname.startsWith('login.'))return 'out';
   if(/退出登录|安全退出|退出账号|退出帐号|注销登录|切换账号|切换帐号/.test(t)||document.querySelector('.site-nav-user,[class*=userNick],[class*=user-nick]'))return 'in';
   return 'unknown';
  })()")).Trim('"');
 }
 async System.Threading.Tasks.Task Probe(int i){
  if(test||IsDisposed||(i==4?supplier!=null:market[i]!=null))return;
  int epoch=++epochs[i];
  State(i,"checking");
  var c=new WebView2();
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
   var loaded=new System.Threading.Tasks.TaskCompletionSource<bool>();
   b.NavigationCompleted+=(o,e)=>loaded.TrySetResult(e.IsSuccess);
   b.Navigate(homes[i]);
   await System.Threading.Tasks.Task.WhenAny(loaded.Task,System.Threading.Tasks.Task.Delay(9000));
   if(loaded.Task.IsCompleted)await System.Threading.Tasks.Task.Delay(1700);
   if(IsDisposed||epochs[i]!=epoch)return;
   string state=loaded.Task.IsCompleted&&loaded.Task.Result?await Inspect(b):"unknown";
   if(epochs[i]!=epoch||IsDisposed)return;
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
  try{for(int i=0;i<5&&!IsDisposed;i+=2){
   var a=Probe(i);if(i+1<5)await Probe(i+1);await a;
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
  var w=new Form{Text="Yuzuha · "+names[site],Width=1190,Height=850,StartPosition=FormStartPosition.CenterScreen,Icon=Icon};
  market[site]=w;++epochs[site];State(site,"unknown");
  var web=new WebView2{Dock=DockStyle.Fill};
  var bar=new FlowLayoutPanel{Dock=DockStyle.Top,Height=54,Padding=new Padding(3)};
  var grab=new Button{Width=134,Height=36,Text=login?"登录完成，关闭":"读取当前商品"};
  var back=new Button{Width=110,Height=36,Text="返回商品页",Visible=!login};
  var skip=new Button{Width=80,Height=36,Text="跳过",Visible=!login};
  var tip=new Label{AutoSize=true,Padding=new Padding(6,10,0,0),Text=login?"请在官网完成登录。登录有效期由平台决定。":"商品页加载后自动读取。需要登录或验证时，请在本窗口完成。"};
  bar.Controls.AddRange(new Control[]{grab,back,skip,tip});w.Controls.Add(web);w.Controls.Add(bar);
  bool done=false,reading=false,waiting=false,returned=false,expanded=false;
  var timer=new Timer{Interval=1800};
  int ticks=0;
  w.FormClosed+=delegate{timer.Dispose();market[site]=null;if(login&&!IsDisposed)BeginInvoke(new Action(async delegate{await Probe(site);}));if(!done&&!login)MarketResult("cancel");};
  w.Show(this);
  try{
   var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FloraShoes","Market"+site));
   if(w.IsDisposed)return;
   await web.EnsureCoreWebView2Async(env);
   if(w.IsDisposed)return;
   var b=web.CoreWebView2;b.Settings.IsWebMessageEnabled=false;b.Settings.AreHostObjectsAllowed=false;
   b.NavigationStarting+=(o,e)=>{Uri u;if(!Uri.TryCreate(e.Uri,UriKind.Absolute,out u)||!AllowedPage(u,site))e.Cancel=true;};
   b.NewWindowRequested+=(o,e)=>{e.Handled=true;Uri u;if(Uri.TryCreate(e.Uri,UriKind.Absolute,out u)&&AllowedPage(u,site))b.Navigate(e.Uri);};
   b.DownloadStarting+=(o,e)=>{e.Cancel=true;};
   b.PermissionRequested+=(o,e)=>{e.State=CoreWebView2PermissionState.Deny;};
   string script=File.ReadAllText("app/market.js");
   Func<bool,System.Threading.Tasks.Task> collect=async manual=>{
    if(done||reading||login||w.IsDisposed)return;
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
      if(changed=="true")return;
     }
     string code="("+script+")("+site+",'"+Regex.Match(link,@"\d+(?=\.html$|$)").Value+"',"+(manual?"true":"false")+")";
     string data=await b.ExecuteScriptAsync(code);
     if(w.IsDisposed)return;
     if(data.StartsWith("{")&&data.Length<150000){
      timer.Stop();done=true;
      string status="unknown";
      try{status=await Inspect(b);}catch{}
      if(w.IsDisposed){MarketResult("cancel");return;}
      State(site,status=="unknown"?"read":status);w.Close();MarketResult(data);return;
     }
     if(data=="\"login\""){
      if(!waiting)Notify("defer:"+site);
      waiting=true;
      string state=await Inspect(b);
      if(w.IsDisposed)return;
      State(site,state=="out"?"out":"verify");
      tip.Text="请完成登录或验证，之后会自动重读。若没有跳转，请点「返回商品页」。";
      if(state=="in"&&!returned&&b.Source!=link){returned=true;b.Navigate(link);}
     }else if(manual||ticks>=8){
      if(!waiting)Notify("defer:"+site);
      waiting=true;tip.Text="请展开规格或滚动加载详情，再点「读取当前商品」，也可跳过。";
     }
     if(waiting)timer.Interval=3500;
    }catch{if(!w.IsDisposed)tip.Text="页面正在切换，请加载完成后点击读取。";}
    finally{reading=false;}
   };
   grab.Click+=async delegate{if(login)w.Close();else await collect(true);};
   back.Click+=delegate{b.Navigate(link);};
   skip.Click+=delegate{w.Close();};
   timer.Tick+=async delegate{ticks++;await collect(false);};
   b.NavigationCompleted+=delegate{if(!login&&!done&&!w.IsDisposed){ticks=0;expanded=false;timer.Interval=1800;timer.Start();}};
   b.Navigate(link);
  }catch{if(!w.IsDisposed){done=true;w.Close();if(!login)MarketResult("network");else MessageBox.Show("无法打开平台窗口，请检查 WebView2。");}}
 }
}
