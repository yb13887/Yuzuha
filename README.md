# Yuzuha

Windows x64 桌面端 TikTok Shop 商品上架助手。支持幸福街商品链接、本地图片导入、AI 选图和文案、颜色与尺码映射、美国和墨西哥定价，以及单款和批量店铺草稿。

## 启动

1. 在 Windows 上克隆仓库或下载 ZIP 并完整解压。保留 app 文件夹和同目录的 DLL，系统需有 Microsoft Edge WebView2 Runtime。
2. 双击 Yuzuha.exe，在「接口设置」中配置自己的 AI 服务和 TikTok Shop 授权。
3. 选择店铺后导入商品，核对图片、属性、价格和实际库存。批量处理建议先选「仅生成本机批量草稿」。

AI 生成可能产生费用。单品的「检查并提交」默认会创建真实店铺草稿。每个 SKU 预设 50 件，未查询厂家现货。详见 [中文使用说明](使用说明.txt)。

## 开发

- Yuzuha.cs 为 Windows 窗口和 WebView2 宿主，运行 build.ps1 重新编译。
- app/studio.html 为桌面界面，app/service.py 和 app/packs.py 负责业务逻辑与图包处理。
- 在项目根目录运行以下 PowerShell 命令进行离线回归测试。

```powershell
.\app\python.exe -B -X utf8 .\regression.py
.\app\python.exe -B -X utf8 .\mxcheck.py
```

登录授权、密钥、草稿和提交记录保存在本机用户目录。请勿提交真实密钥、授权回调链接、图包或店铺数据。
