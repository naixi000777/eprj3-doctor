# Windows 便携版

`EPRJ3 Doctor Studio` 是免安装的 Windows x64 桌面工作台，中文界面，内置三个真实演示案例：采购物料冲突、连接器偏移 1.2 mm、AI 假修复。

## 使用

1. 从 GitHub Releases 下载 [`EPRJ3-Doctor-Studio-Windows-x64.zip`](https://github.com/naixi000777/eprj3-doctor/releases/download/competition-rc1/EPRJ3-Doctor-Studio-Windows-x64.zip)，解压到任意目录；也可从 [Windows 构建说明](BUILD.md) 自行构建。
2. 双击 `EPRJ3 Doctor Studio.exe`。
3. 在首页选择「连接器偏移」等内置案例，运行测试，点击失败项定位 J1，再导出 HTML 报告。
4. 关闭窗口；应用会释放本地端口并退出。

原始工程只读；演示副本写入用户本地应用数据目录。核心功能不需要联网、不需要 EDA 客户端、不需要模型 API Key。

## 版本与哈希

- 候选 `competition-candidate-1`，build_tag 同名；应用版本 `0.1.0 · competition-candidate-1`。
- ZIP SHA256：`833545e4df7a3033d62936c1bdd9970164f106716a5b2f28688b9d33c3c4f260`。
- 本版本已通过独立验收（本机 WebView2 DOM 回归 74 项 0 失败，ZIP 1230 项哈希通过），并随 [`competition-rc1`](https://github.com/naixi000777/eprj3-doctor/releases/tag/competition-rc1) Pre-release 公开；**尚未在干净 Windows 虚拟机上复验**。

## 边界

- 仅支持已验收的嘉立创 EDA 专业版 V3 文件夹工程（`.eprj3`）；不替代官方完整 DRC。
- WebView2 不可用时回退到 Edge 应用窗口或默认浏览器 + 原生控制台。
- 尚未提供与 EDA 扩展的正式完整端到端联动；正式扩展不内置伴随服务，`companion/` 仅为原型。
- 无代码签名证书。

构建方法、回归工具与环境限制见 [BUILD.md](BUILD.md)；可靠性对照见 [RELIABILITY_COMPAT.md](RELIABILITY_COMPAT.md)。
