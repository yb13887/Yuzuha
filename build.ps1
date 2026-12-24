& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /win32icon:app\flower.ico /out:Yuzuha.exe /reference:Microsoft.Web.WebView2.WinForms.dll /reference:Microsoft.Web.WebView2.Core.dll Yuzuha.cs Market.cs
if ($LASTEXITCODE -ne 0) { throw "Build failed" }
$version = (Get-Content VERSION -Raw).Trim().Split(' ')[0]
& .\app\python.exe -B -X utf8 app/maintenance.py release $version
if ($LASTEXITCODE -ne 0) { throw "Version manifest failed" }
