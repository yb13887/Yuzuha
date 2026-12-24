using System;
using System.IO;
using System.Windows.Forms;
using System.Diagnostics;
using System.Text;
using Microsoft.Web.WebView2.WinForms;
using Microsoft.Web.WebView2.Core;
[assembly: System.Reflection.AssemblyTitle("Yuzuha")]
[assembly: System.Reflection.AssemblyProduct("Yuzuha")]
partial class Yuzuha:Form {
 WebView2 view=new WebView2();
 Process engine;
 bool test;
 [System.Runtime.InteropServices.DllImport("user32.dll")]static extern bool SetProcessDPIAware();
 [STAThread] static int Main(string[] args){
  Directory.SetCurrentDirectory(AppDomain.CurrentDomain.BaseDirectory);
  SetProcessDPIAware();Application.EnableVisualStyles();
  Application.Run(new Yuzuha(args.Length>0 && args[0]=="--test"));return Environment.ExitCode;
 }
 Yuzuha(bool testing){
  test=testing;Text="Yuzuha";Icon=new System.Drawing.Icon("app/flower.ico");
  Width=1350;Height=900;StartPosition=FormStartPosition.CenterScreen;
  if(test){Opacity=0;ShowInTaskbar=false;Environment.ExitCode=2;}else WindowState=FormWindowState.Maximized;
  Controls.Add(view);view.Dock=DockStyle.Fill;
  Shown+=async delegate{
   try{
    var start=new ProcessStartInfo(Path.GetFullPath("app/python.exe"),"-B -X utf8 app/service.py"+(test?" --test":""));
    start.CreateNoWindow=true;start.UseShellExecute=false;start.RedirectStandardInput=true;start.RedirectStandardOutput=true;
    engine=Process.Start(start);
    var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FloraShoes","View"));
    await view.EnsureCoreWebView2Async(env);
    var core=view.CoreWebView2;
    string page=new Uri(Path.GetFullPath("app/studio.html")).AbsoluteUri;
    core.Settings.AreDevToolsEnabled=false;core.Settings.AreDefaultContextMenusEnabled=false;
    core.NewWindowRequested+=(s,e)=>e.Handled=true;
    core.NavigationStarting+=(s,e)=>e.Cancel=e.Uri!=page;
    var mutex=new System.Threading.SemaphoreSlim(1);
    core.WebMessageReceived+=async(s,e)=>{
     if(e.Source!=page)return;
     string json=e.WebMessageAsJson;
     if(!test && json.StartsWith("\"market:")){
      string command=e.TryGetWebMessageAsString().Substring(7);
      if(command=="check")CheckSites();
      else if(command=="stop"){foreach(var win in market)if(win!=null)win.Close();if(supplier!=null)supplier.Close();}
      else OpenMarket(command);
      return;
     }
     if(!test && json.StartsWith("\"packs:")){
      string request=e.TryGetWebMessageAsString().Substring(6);
      if(request=="open")Process.Start("explorer.exe",Directory.CreateDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"图包")).FullName);
      else SupplierPage(request);
      return;
     }
     if(test && json=="\"passed\""){Environment.ExitCode=0;Close();return;}
     if(test && json=="\"failed\""){Close();return;}
     await mutex.WaitAsync();
     try{
      byte[] bytes=Encoding.UTF8.GetBytes(json+"\n");
      await engine.StandardInput.BaseStream.WriteAsync(bytes,0,bytes.Length);
      await engine.StandardInput.BaseStream.FlushAsync();
      var result=await engine.StandardOutput.ReadLineAsync();
      if(result==null)throw new Exception();
      core.PostWebMessageAsJson(result);
     }catch{if(!IsDisposed)core.PostWebMessageAsJson("{\"error\":\"本地服务中断，请重新打开软件\"}");}
     finally{mutex.Release();}
    };
    if(!test)core.DOMContentLoaded+=(o,a)=>CheckSites();
    core.Navigate(page);
    if(test){await System.Threading.Tasks.Task.Delay(1100);if(!IsDisposed)await core.ExecuteScriptAsync("smoke()");}
   }catch(Exception ex){if(!test)MessageBox.Show(ex.Message,Text);Close();}
  };
 }
 Form supplier;
 void PackResult(string r){
  if(!IsDisposed && view.CoreWebView2!=null)view.CoreWebView2.PostWebMessageAsString("pack:"+r);
 }
 async void SupplierPage(string link){
  bool login=link=="login";
  if(supplier!=null&&!supplier.IsDisposed){supplier.Activate();if(!login)PackResult("busy");return;}
  if(!login&&!System.Text.RegularExpressions.Regex.IsMatch(link,@"^https://[a-zA-Z0-9-]+\.sooxie\.com/detail/[0-9]+$")){PackResult("invalid");return;}
  string id=login?"":new Uri(link).Segments[2];
  var w=new Form {Text="Yuzuha · 幸福街",Width=1180,Height=820,StartPosition=FormStartPosition.CenterParent,Icon=this.Icon};
  supplier=w;++epochs[4];
  var browser=new WebView2 {Dock=DockStyle.Fill};
  var line=new FlowLayoutPanel{Dock=DockStyle.Top,Height=50};
  var back=new Button{Text=login?"登录完成，关闭":"已登录，继续下载",Width=165,Height=38};
  var signIn=new Button{Text="前往登录",Width=110,Height=38,Visible=login,Enabled=false};
  var msg=new Label{Text=login?"正在检查幸福街登录状态…":"正在读取商品…",AutoSize=true,Padding=new Padding(5,10,0,0)};
  line.Controls.Add(back);line.Controls.Add(signIn);line.Controls.Add(msg);w.Controls.Add(browser);w.Controls.Add(line);
  bool done=false,downloading=false,clicked=false,waiting=false;
  var timer=new Timer{Interval=28000};
  Action<string> finish=result=>{
   if(done)return;
   done=true;timer.Stop();timer.Dispose();
   if(!w.IsDisposed)w.Close();
   if(!login){if(result.StartsWith(id+"_"))State(4,"in");PackResult(result);}
  };
  w.FormClosed+=delegate{supplier=null;if((login||!done)&&!IsDisposed&&!Disposing)BeginInvoke(new Action(async delegate{await Probe(4);}));if(!done){done=true;timer.Dispose();if(!login)PackResult("cancel");}};
  Action<string> show=message=>{
   if(done)return;timer.Stop();waiting=true;msg.Text=message;State(4,"verify");Notify("defer:4");
   if(!w.Visible)w.Show(this);
   w.Activate();
  };
  timer.Tick+=delegate{if(downloading)finish("timeout");else show("未能自动下载，请核对登录状态或点网页的「数据下载」。");};
  try{
   var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Environment.GetEnvironmentVariable("LOCALAPPDATA"),"FloraShoes","SupplierView"),new CoreWebView2EnvironmentOptions("--no-proxy-server"));
   IntPtr windowHandle=w.Handle,viewHandle=browser.Handle;
   await browser.EnsureCoreWebView2Async(env);
   var b=browser.CoreWebView2;b.Settings.IsWebMessageEnabled=false;
   signIn.Click+=delegate{b.Navigate("https://sooxie.com/user/login");};
   b.NavigationStarting+=(sender,e)=>{
    Uri uri;
    if(!Uri.TryCreate(e.Uri,UriKind.Absolute,out uri)||uri.Scheme!="https"||!(uri.Host=="sooxie.com"||uri.Host.EndsWith(".sooxie.com")||(!login&&clicked&&uri.Host=="file.xiecdn.com")))e.Cancel=true;
    else if(!login&&uri.AbsolutePath.ToLowerInvariant().Contains("/login"))show("幸福街未登录或已过期，请登录后点「已登录，继续下载」。");
   };
   b.NewWindowRequested+=(sender,e)=>{e.Handled=true;if(e.Uri.StartsWith("https://"))b.Navigate(e.Uri);};
   b.NavigationCompleted+=async(sender,e)=>{
    if(done||downloading)return;
    if(!login&&waiting&&e.IsSuccess&&b.Source.TrimEnd('/')==link){waiting=false;clicked=false;timer.Start();}
    if(login){
     signIn.Enabled=true;
     if(!e.IsSuccess){msg.Text="幸福街连接中断，请检查网络后刷新。";return;}
     try{
      string status=await Inspect(b);
      if(w.IsDisposed||done)return;
      if(status!="unknown")State(4,status);
      signIn.Visible=status!="in"&&!new Uri(b.Source).AbsolutePath.StartsWith("/user/login");
      msg.Text=status=="in"?"幸福街已登录，可直接关闭。":status=="out"?"请在官网完成登录，如有保持登录选项请勾选。":"请查看官网显示的登录状态。";
     }catch{}
     return;
    }
    if(waiting){if(!e.IsSuccess)msg.Text="幸福街连接中断，请检查网络后刷新。";return;}
    if(!e.IsSuccess){if(!clicked)finish("network");return;}
    if(b.Source.TrimEnd('/')!=link){
     show("请完成幸福街登录或网站验证，再点击继续下载。");return;
    }
    if(clicked)return;
    clicked=true;
    try{
     string r=await b.ExecuteScriptAsync("(()=>{const el=Array.from(document.querySelectorAll('a,button')).find(n=>['已下载','数据下载','重新下载'].includes(n.textContent.trim()));if(!el)return false;el.click();return true})()");
     if(!done&&!waiting&&!downloading&&r=="false")show("未找到下载按钮，请在网页里点「已下载」或「数据下载」。");
    }catch{if(!done&&!waiting&&!downloading)finish("network");}
   };
   b.DownloadStarting+=(sender,e)=>{
    e.Handled=true;
    if(login||done||downloading||!clicked){e.Cancel=true;return;}
    string ext=Path.GetExtension(e.ResultFilePath).ToLowerInvariant();
    if(ext!=".zip"&&ext!=".rar"&&ext!=".7z"){e.Cancel=true;finish("unsupported");return;}
    try{
     string folder=Directory.CreateDirectory(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"图包")).FullName;
     string file=id+"_幸福街原包_"+DateTime.Now.ToString("yyyyMMdd_HHmmss_fff")+ext;
     e.ResultFilePath=Path.Combine(folder,file);
     var op=e.DownloadOperation;downloading=true;back.Enabled=false;msg.Text="正在下载 "+file;
     timer.Stop();timer.Interval=180000;timer.Start();
     op.BytesReceivedChanged+=(o,a)=>{if(!done){timer.Stop();timer.Start();}};
     op.StateChanged+=(o,a)=>{
      if(done)return;
      if(op.State==CoreWebView2DownloadState.Completed)BeginInvoke(new Action(()=>finish(file)));
      if(op.State==CoreWebView2DownloadState.Interrupted)BeginInvoke(new Action(()=>finish("interrupted")));
     };
    }catch{e.Cancel=true;finish("write");}
   };
   back.Click+=delegate{
    if(login){finish("");return;}
    waiting=false;clicked=false;timer.Start();msg.Text="正在返回商品并下载…";b.Navigate(link);
   };
   if(login){w.Show(this);b.Navigate(homes[4]);}
   else{timer.Start();b.Navigate(link);}
  }catch{if(login)MessageBox.Show("无法打开幸福街，请检查 WebView2。");finish("network");}
 }
 protected override void OnFormClosed(FormClosedEventArgs e){
  if(mallWindow!=null&&!mallWindow.IsDisposed)mallWindow.Dispose();
  foreach(var c in keepAlive)if(c!=null)c.Dispose();
  if(engine!=null){try{if(!engine.HasExited)engine.Kill();}catch(InvalidOperationException){}engine.Dispose();}
  base.OnFormClosed(e);
 }
}
