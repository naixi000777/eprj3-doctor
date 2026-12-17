# Probe 6 · 嘉立创 EDA 扩展广场上架规则研究（EPRJ3 Doctor）

- 研究日期：2026-12-17（Asia/Shanghai）
- 研究员：market-research（lead 委派的公开网页资料研究子任务）
- 用途：「EPRJ3 Doctor · 工程体检与验收」原生扩展参加「嘉立创 AI 驱动硬件开发工具生态热身赛 · 工具生态赛道」的上架准备
- 范围声明：本次**只做公开资料研究**，未登录任何账户、未提交任何审核、未发帖。所有结论来自公开文档/站点/社区帖子。
- 证据快照：关键页面全文 markdown 存于本目录 `_sources/`（文件名在各节引用），便于复核。
- 置信度标注：`【官方明确】`＝官方文档/协议/官网原文；`【社区/推断】`＝第三方帖子或由官方规则推导；`【未知】`＝公开渠道未能确认。

## 结论速览

| # | 研究问题 | 一句话结论 | 置信度 |
|---|---|---|---|
| 1 | 开发者身份 | 需嘉立创账号（passport.jlc.com，手机号实名）；未发现企业认证要求；免费开源扩展可发布，license 为必填项 | 高（协议级）|
| 2 | 发布流程 | jlc-ext.com 右上角「扩展管理」→「扩展上传」→ 传 `.eext`；客户端内只有安装/导入，无发布入口 | 高 |
| 3 | 审核 | 上传后进入审核流程，通过即上架，驳回走站内通知；官方未公布时长；社区反映慢（可以周计） | 中（时长为未知+社区）|
| 4 | 本地伴随应用通信 | **明确允许**：官方 API 示例就是 `http://localhost:49620/health` 与 `ws://127.0.0.1:49620`；需用户开启「外部交互」权限 + 目标服务配 CORS；文件交换走 SYS_FileSystem（多为 BETA） | 高 |
| 5 | 图标/数据 | 图标 1:1 PNG/JPEG ≤5MiB（建议 ≥500×500，禁默认 logo）；banner 64:27 JPEG；安装量/五星评分/评论全部公开 | 高 |
| 6 | 版本兼容 | `engines.eda` 语义化版本范围（默认 `^3.2.0`），详情页显示「适用EDA版本」；安装时是否强校验未公开 | 高（机制）/未知（强校验）|
| 7 | 比赛 | 报名+提交窗口 2026-12-03 ～ 2027-02-12；工具生态赛道含 EDA 插件；交付＝GitHub 公开仓库（中文 README+验收表+≥3 测试案例）+演示视频+统一话题；未强制要求上架广场 | 高 |

---

## 1. 开发者身份要求（注册/实名/企业认证；免费开源能否发布）

### 结论
1. **必须注册/登录嘉立创账号**才能进入「扩展管理」上传扩展。jlc-ext.com 的登录/注册按钮直接指向嘉立创统一通行证 `passport.jlc.com`（`appId=JLC_EXTENSIONS`）。【官方明确】
2. **实名＝手机号绑定**。《嘉立创EDA用户协议》（2026-08-18 版）第八节「信息发布和实名认证」：依《网络安全法》，使用信息发布服务须「将您的账号绑定个人手机号完成实名认证」。发布扩展属于信息发布。《嘉立创EDA隐私政策》亦说明注册登录基于手机号+短信验证码，「这是为了满足网络实名制要求所必须」。未发现发布扩展需要身份证/人脸或**企业认证**的额外要求。【官方明确（协议层面）；企业免认证为推断】
3. **个人开发者可发布**：广场现存大量个人命名空间（jarkwang、Quincy、austin999、xiand、fangs233 等），无企业主体标识。【官网实测+推断】
4. **免费开源扩展可以发布，且开源是平台默认框架**：
   - `extension.json` 的 `license` 是上传必填项；官方文档建议去 choosealicense.com 选开源协议。【官方明确】
   - 《嘉立创EDA项目授权许可协议》明确覆盖「嘉立创EDA扩展包项目」，支持 16 类许可：OpenAtom OHL 1.0、SHL-2.1、CERN-OHL-P/W/S-2.0、TAPR OHL、**Apache-2.0、MIT、BSD-2、LGPL-2.1、GPL-2.0/3.0**、CC 系列、CC0、Public Domain，以及「**其他自定义许可证协议**（创作者可自行拟定）」。【官方明确】
   - 创作者保留知识产权，授予平台**非独占、非排他**展示/分发授权，「创作者仍可自行或通过其他平台进行分发」（与比赛要求的 GitHub 开源交付完全兼容）。【官方明确】
   - 未发现任何付费上架/收费分发机制；广场浏览、下载、安装均免费（官方公众号文章亦以「免费插件」推介广场扩展）。【官网实测+推断】
   - ⚠️ 协议 §3.4a：「**禁止未经嘉立创书面授权，利用扩展广场进行任何形式的商业活动或推广行为**」——限制的是借广场做商业推广，不是禁止开源扩展本身；README 里放 GitHub 链接是官方扩展的通行做法（Run API Gateway 即如此）。【官方明确】

### 证据摘录
> 「如果您需要使用我们提供的信息发布服务，请您将您的账号绑定个人手机号完成实名认证。」——《嘉立创EDA用户协议》八、信息发布和实名认证（lceda.cn/page/legal，2026-08-18 版，搜索快照）

> 「p. 其他自定义许可证协议：创作者可自行拟定其他许可证协议用于嘉立创EDA扩展项目的发布……」——《嘉立创EDA项目授权许可协议》1.4（快照 `_sources/oshwhub-license-agreement.md` L43）

> 「创作者授权嘉立创/平台在扩展广场中展示、分发、信息网络传播其上传的扩展，该授权为非独占、非排他性质，创作者仍可自行或通过其他平台进行分发」——同上 §2.5b（L54）

### 来源
- https://jlc-ext.com/ （登录/注册链接 → passport.jlc.com，appId=JLC_EXTENSIONS；实测快照见 `_sources/item-run-api-gateway.md` L67）
- https://lceda.cn/page/legal （用户协议，2026-08-18 版；第八节经搜索快照确认）
- https://lceda.cn/page/privacy （隐私政策，2025-09-16 版；手机号注册＝网络实名制要求）
- https://oshwhub.com/page/license-agreement （项目授权许可协议；快照 `_sources/oshwhub-license-agreement.md`）
- https://prodocs.lceda.cn/cn/api/guide/extension-json.html （license 字段）
- 佐证（个人开发者/免费）：https://jlc-ext.com/ 首页列表；https://mp.weixin.qq.com/s?__biz=MzE5OTI3MDk5Nw==&mid=2247677289&idx=1&sn=80350c60876acf63524dfac089fd64eb （官方公众号「这些免费插件，终于被我发现了……」）

置信度：**高**（账号/手机号实名/开源框架为协议与官网原文；「无需企业认证」为未见要求的推断）。

---

## 2. 发布流程（入口、提交材料清单）

### 结论
1. **入口在扩展广场网站，不在 EDA 客户端内**：访问 https://jlc-ext.com/ → 登录后点右上角「**扩展管理**」→「**扩展上传**」→ 弹窗中选择编译好的 **`.eext`** 文件上传。客户端（V3：高级→扩展管理器；V2：设置→扩展→扩展管理器）只负责搜索安装、导入 `.eext`、启用/禁用与权限设置，官方文档未记载任何客户端内发布功能。【官方明确】
2. **命名空间机制**：首次上传自动创建命名空间；同一 `uuid` 的后续版本归入同一命名空间。命名空间封面展示名称、描述、版本、**安装量**、更新时间；详情页渲染包内 `README.md` 与 `CHANGELOG.md`；「历史版本」列出所有已发布版本；可随时**下架命名空间**或**单独取消发布某个版本**。【官方明确】
3. **上传硬性要求（官方 8 条，即材料清单）**：
   1. `extension.json` 必含：`name`、`uuid`、`displayName`、`description`、`version`、`license`；
   2. `categories` 至少选填 1 个（可选值：Schematic / Symbol / PCB / Footprint / Panel / Library / Project / Other）；
   3. **自定义图标**，不得用 SDK 默认 `logo`；推荐 1:1，PNG 或 JPEG，内容清晰、无侵权风险，**≤5 MiB**；
   4. 入口文件 `entry` 存在且有效；
   5. 不同 `uuid` 的扩展之间 `name` 不得重复（全局唯一）；
   6. `README.md` 详细说明功能与使用方法；
   7. 如有必要在 `CHANGELOG.md` 记录更新日志；
   8. **禁止包含个人隐私信息**（现行文档举例电话号码；2025 旧版文档还举例邮箱地址——建议两者都避免）。【官方明确】
4. **包体来源**：官方 SDK `easyeda-api-sdk`（GitHub easyeda / Gitee jlceda），`npm run build` 产出 `build/dist/<name>_v<version>.eext`；首次 build 自动生成并回填 32 位 `uuid`；`.edaignore` 控制打包排除项。【官方明确】
5. **流程细节的新旧差异**：现行文档（2026-11-17 更新）称「上传扩展后会自动进入审核流程」；2025-04-27 旧版《如何发布》页则写「首次上传的扩展需**切换为发布状态**后才会进入审核流程」，并在「版本管理」中查看审核状态与发布状态。以登录后实际界面为准，两处都留意。【官方明确（两版并存，需注意）】
6. **域名沿革**（查旧资料时别迷路）：`ext.lceda.cn`（2025 初）→ `extensions.oshwhub.com`（2025-04 文档）→ **`jlc-ext.com`**（现行中文站）；英文文档与 JLCPCB 官方博客用 **`jlcext.com`**（国际站，item 路径命名空间为 `oshwhub-official`，中文站为 `oshwhub`）。【官方明确】
7. 「扩展管理」的实际路由未公开：实测 `https://jlc-ext.com/manage` 返回 404（SPA 登录墙后路由），入口只能从首页按钮进。【实测+未知】

### 证据摘录
> 「请访问嘉立创 EDA 扩展广场，然后点击右上角的 扩展管理 按钮……点击 扩展上传 按钮即可上传您的第一个扩展……在上传弹窗中选择你编译完成的 .eext 文件并上传，首次上传的扩展将会自动创建一个命名空间」——prodocs《扩展广场》（2026-11-17 更新）

> 「上传扩展后点击“版本管理”，在此处可查看已发布版本的审核状态和发布状态。首次上传的扩展需切换为发布状态后才会进入审核流程。」——prodocs 旧版《如何发布》how-to-publish.html（2025-04-27）

> 「Build: npm run build -- verify exit code 0 and that build/dist/<name>_v<version>.eext exists.」——prodocs《For AI: Getting Started》§4（快照 `_sources/how-to-start-for-ai.md` L257）

### 来源
- https://prodocs.lceda.cn/cn/api/guide/extensions-marketplace.html （上传指南，jlc-ext.com 导航「使用指南→上传指南」即指向此页）
- https://prodocs.lceda.cn/cn/api/user-guide/using-extension.html （安装指南；V2/V3 入口与权限）
- https://prodocs.lceda.cn/cn/api/guide/how-to-start.html （SDK/构建，2026-12-04 更新）
- https://prodocs.lceda.cn/docs/how-to-start-for-ai.md （AI 初始化文档；快照 `_sources/how-to-start-for-ai.md`）
- https://prodocs.lceda.cn/cn/api/guide/how-to-publish.html （旧版发布页，含「切换发布状态」细节）
- https://github.com/easyeda/easyeda-api-sdk （SDK README；快照 `_sources/sdk-readme.md`）
- https://jlc-ext.com/ （导航实测：使用指南/API文档/扩展管理/登录注册；快照 `_sources/jlc-manage.md` 记录 /manage 404）

置信度：**高**。

---

## 3. 审核（时长、规则、常见驳回原因、是否人工）

### 结论
1. **流程**：上传后进入审核流程 → 通过后状态变「**已通过**」并上架 → 不通过时「请及时查看**信息通知**中的原因」。可在扩展管理页跟踪每个申请的审核进度。【官方明确】
2. **时长：官方未公布 SLA**。JLCPCB 官方博客 FAQ 专门回答了「如何發佈擴充套件？審核需時多久？」，但答案只给流程与「可在擴充套件管理頁面追蹤個別申請的審核進度」，**未给时长**；同博客日文版明确写「審査にかかる時間の目安は公表されていない」（审核时长目安未公开）。【未知（官方口径＝不公开）】
3. **社区实测：慢，可以周计**。LINUX DO 开发者 yunxi（2026-02-23，立创EDA AI原理图助手帖）：「立创插件广场的审核速度真慢啊。。。。我已经上传v1.2.5版本了，他们刚通过v1.1.0。。。。」——审核落后于上传多个版本，提示排队以周计。**参赛要预留审核提前量，别卡 2027-02-12 截止才传。**【社区/推断】
4. **是否人工审核：未明确**。「自动进入审核流程」指流程自动触发；驳回附具体原因、且规则含内容性判断（隐私/侵权/恶意代码），推断含人工内容审核，但无官方文字确认。【未知/推断】
5. **审核规则＝上传 8 条要求＋平台协议禁令**（官方明文的实体规则）：
   - 必填字段齐全、categories≥1、entry 有效、name 全局唯一；
   - 自定义图标（禁 SDK 默认 logo）、1:1、PNG/JPEG、≤5MiB、清晰、**无侵权风险**；
   - README 详实；CHANGELOG 按需；
   - **禁个人隐私信息**（电话号码；旧版含邮箱地址）；
   - 协议 §2.5a：知识产权合法合规，不得侵犯他人知识产权或含法规禁止内容；
   - 协议 §3.4：禁止上传**恶意代码**（病毒、木马等）；禁止干扰广场运行（黑客攻击、恶意注册、**刷量**）；禁止未经书面授权的商业活动/推广；
   - 协议 §4.5：违规可被禁用/下架、删内容、停号。【官方明确】
6. **常见驳回原因（由上述规则推断，非官方清单）**：缺必填字段/uuid 无效；用了 SDK 默认 logo；name 与已有扩展撞名；entry 指向不存在文件；README 缺失或过简；包内/README 含手机号、邮箱等个人信息；图标侵权或模糊；（推断）功能与描述不符、含恶意行为。官方未发布驳回原因统计。【社区/推断】

### 证据摘录
> 「上传扩展后会自动进入审核流程，审核通过后将上架到扩展广场……等待审核完成后，审核状态将变为 已通过。如果出现审核不通过的情况，请及时查看信息通知中的原因」——prodocs《扩展广场》

> 「問：如何發佈擴充套件？審核需時多久？……提交後會進入審核流程，通過後即可上架。可在擴充套件管理頁面追蹤個別申請的審核進度。」——JLCPCB 官方博客 FAQ（2026-12-04，快照 `_sources/jlcpcb-blog-extension-guide.md` L158-159；未给时长）

> 「另外吐槽一下，立创插件广场的审核速度真慢啊。。。。我已经上传v1.2.5版本了，他们刚通过v1.1.0。。。。」——LINUX DO（2026-02-23）

> 「禁止上传包含恶意代码的扩展，如病毒、木马等，危害其他用户的安全。」——《嘉立创EDA项目授权许可协议》§3.4c（快照 L68）

### 来源
- https://prodocs.lceda.cn/cn/api/guide/extensions-marketplace.html
- https://jlcpcb.com/hk/blog/easyeda-extension-api-guide （官方 FAQ；快照 `_sources/jlcpcb-blog-extension-guide.md`）
- https://jlcpcb.com/jp/blog/easyeda-extension-api-guide （日文版明言时长未公开）
- https://linux.do/t/topic/1637682/5 （社区审核时长吐槽，2026-02-23）
- https://oshwhub.com/page/license-agreement （内容禁令；快照 `_sources/oshwhub-license-agreement.md`）

置信度：流程/规则**高**；时长**未知**（社区佐证慢）；人工与否**未知**。

---

## 4. 与外部本地伴随应用通信（localhost HTTP/WebSocket）、文件交换、权限声明

### 结论（对 EPRJ3 Doctor 架构最关键的一节）
1. **允许，且是官方文档明示的用法**：
   - `SYS_ClientUrl.request()` 官方示例第一行就是本机桥接地址：`eda.sys_ClientUrl.request('http://localhost:49620/health', 'GET')`，注释「本例用本机桥接地址演示，实际使用时换成自己的服务地址」。支持 GET/POST/HEAD/PUT/DELETE/PATCH，body 支持 string/Blob/FormData/URLSearchParams，返回标准 fetch `Response`。【官方明确】
   - `SYS_WebSocket.register()` 官方示例：`eda.sys_WebSocket.register('嘉立创示例_注册', 'ws://127.0.0.1:49620', …)`；配套 `send`/`close`。【官方明确】
   - **官方上架实例背书**：OSHWHub 官方扩展「Run API Gateway」（安装量 7038，Apache-2.0，源码 easyeda/eext-run-api-gateway）就是「AI Agent ↔ 本地 Node.js Bridge Server（端口 49620-49629，HTTP/WS）↔ EDA 内扩展」的伴随应用架构，已在广场公开上架。第三方「EDA Agent Connector」（安装量 1250）同类。**广场接受并鼓励这类扩展。**【官网实测】
2. **权限机制＝用户侧运行时授权，而非上架时声明**：
   - 涉及联网的扩展需用户在扩展管理器启用「**外部交互**」权限（V2：扩展设置里的「外部交互」开关；V3：已安装列表→点扩展→设置启用状态与权限；JLCPCB 博客称「允許外部互動」）。
   - API 文档明文：「本接口需要使用者启用扩展的外部交互权限，如若未启用将始终 `throw Error`」（ClientUrl.request 与 WebSocket.register 均有此注）。
   - `extension.json` 文档中**未见 permissions 之类的开发者权限声明字段**；上架材料也不要求权限清单。→ 合规做法：在 README/首启弹窗里引导用户开启「外部交互」。【官方明确＋未知（声明字段不存在为文档未记载）】
3. **CORS 硬要求**：「需要在被请求的站点上允许跨源资源共享（CORS），否则接口将始终返回错误结果」→ 本地伴随 HTTP 服务必须回 `Access-Control-Allow-Origin`（WebSocket 握手不受 CORS 限制，但 HTTP 探活/文件传输接口要配）。【官方明确】
4. **文件交换：有官方 API，但多数标 BETA**：
   - 稳定：`SYS_FileSystem.saveFile(fileData, fileName)`（保存文件）、`getExtensionFile(uri)`（读扩展包内文件）；
   - BETA：`readFileFromFileSystem` / `saveFileToFileSystem` / `openReadFileDialog` / `openReadFilePathDialog` / `openReadFolderDialog` / `listFilesOfFileSystem` / `createDirectoryInFileSystem` / `deleteFileInFileSystem` / `existsPathInFileSystem`。
   - 主线程限制：「对于 DOM、外部请求、本地文件系统等浏览器 API 的调用会受到限制」，必须走扩展 API。
   - ⚠️ 《接口稳定性》：「开发阶段的 API 是仅当扩展被设置为开发版本时可用的 API」；BETA 标记是否等同「开发阶段」未见明确对应关系 → **若 EPRJ3 Doctor 依赖 BETA 文件 API，需在正式包（非 dev 包）里实测可用性**。SDK 提供 `npm run build:dev` 生成 dev 包。【官方明确＋未知（BETA 与开发版本的对应）】
   - 替代通道：与本地伴随应用之间用 HTTP/WS 传文件内容（Blob/FormData/base64），绕开 BETA 文件 API——Run API Gateway 模式已验证可行。【社区/推断（架构佐证）】
5. **WebSocket 已知坑**（官方备注+官方扩展 changelog 双重印证）：同一 ID 若已有活跃连接，`register` 不会应用新参数（空操作）；reload/热更新后要用**新的唯一 ID**，否则「未找到 Bridge 服务」且重连无效。Run API Gateway v1.0.8/1.0.9 专门修过此问题（ID 前缀加激活级随机量）。【官方明确】
6. **IFrame**：`SYS_IFrame.openIFrame('/iframe/index.html', w, h)` 加载**扩展包内** HTML 做自定义窗口（beta）；文档未记载直接加载外部 `http://localhost` URL 的能力 → 伴随应用 UI 想嵌进 EDA 需另行验证。CLI 独立脚本无法调用 SYS_IFrame 等涉及包/外部交互的 API。【官方明确＋未知（外部 URL）】

### 证据摘录
> 「// 1. 发起 GET 请求（本例用本机桥接地址演示……）const response = await eda.sys_ClientUrl.request('http://localhost:49620/health', 'GET');」——SYS_ClientUrl.request() 示例（快照 `_sources/clienturl-request.md` L228-229）

> 「请注意，需要在被请求的站点上允许跨源资源共享（CORS），否则接口将始终返回错误结果。……注意：本接口需要使用者启用扩展的外部交互权限，如若未启用将始终 throw Error」——同上 L218-222

> 「eda.sys_WebSocket.register('嘉立创示例_注册', 'ws://127.0.0.1:49620', …)」——SYS_WebSocket.register() 示例（快照 `_sources/websocket-register.md` L225）

> 「部分扩展会涉及外部交互（联网）功能，需要启用扩展的 外部交互 权限以确保正常运行」——prodocs《扩展的获取和使用》V2 安装节

> 「自动连接：启动时自动扫描端口范围 49620-49629，发现并连接 Bridge Server；握手验证：通过 HTTP /health 和 WebSocket handshake 验证服务身份 (easyeda-bridge)」——Run API Gateway README（广场详情页快照 `_sources/item-run-api-gateway.md` L123-124）

### 来源
- https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_clienturl.html 与 https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_clienturl.request.html （快照 `_sources/clienturl-request.md`）
- https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_websocket.html 与 https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_websocket.register.html （快照 `_sources/websocket-register.md`）
- https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_filesystem.html （快照 `_sources/sys-filesystem.md`）
- https://prodocs.lceda.cn/cn/api/guide/inline-frame.html （快照 `_sources/inline-frame.md`）
- https://prodocs.lceda.cn/cn/api/guide/stability.html （快照 `_sources/stability.md`）
- https://prodocs.lceda.cn/cn/api/user-guide/using-extension.html （外部交互权限开关）
- https://jlc-ext.com/item/oshwhub/run-api-gateway （官方伴随应用架构实例；快照 `_sources/item-run-api-gateway.md`）
- https://github.com/easyeda/eext-run-api-gateway 、https://github.com/easyeda/easyeda-api-skill
- https://mp.weixin.qq.com/s?__biz=MzE5OTI3MDk5Nw==&mid=2247677914&idx=1&sn=75aaf63d37ed84a6bfdc260e346e6428 （官方公众号 Run API Gateway 架构介绍）

置信度：**高**（localhost HTTP/WS 允许＋权限开关＋CORS 均为官方原文与上架实例）。

---

## 5. 图标/截图尺寸格式；公开安装量、评分、评论

### 结论
1. **图标（logo）硬性规格**：比例 **1:1**（推荐），格式 **PNG 或 JPEG**，**≤5 MiB**，内容清晰、无侵权风险；**必须自定义**，不得使用 SDK 默认 logo；《扩展配置文件》建议**最少 500×500**。【官方明确】
2. **横幅（banner）**：`images.banner`，比例 **64:27**，**JPEG**，用于扩展商店页面展示（文档标 `feature`，属较新可选字段）。【官方明确】
3. **截图**：官方上传要求与 extension.json 文档**均未记载独立截图上传项或尺寸规格**；详情页展示的是包内 README 渲染的图文（可含截图）。→ 把演示截图放进 README 即可；是否有隐藏截图字段需登录后确认。【未知/未记载】
4. **公开运营数据（详情页实测，Run API Gateway 为例）**：
   - **安装量**公开：7038（首页卡片与详情页均显示）；
   - **评分**公开：五星制，(61) 条评分；
   - **评论**公开：全部评论 61 条、分页展示，「在 登录 或 注册 后才可以进行评论操作」；
   - 侧栏「扩展信息」：版本 v1.0.9、发布者 EasyEDA、发布时间 2026-11-27 03:56:40、名称 run-api-gateway、**UUID bded3619ce6a4e60a35c7f4a84739702**、**适用EDA版本:~3.2.0**、「报告/报告滥用」入口；
   - 侧栏「类型」（categories）与「关键词」（keywords）、「相关链接」（主页/反馈，来自 homepage/bugs 字段）；
   - Tab：**详情（README）/ 更改日志（CHANGELOG）/ 历史版本 / 评论**；头部有「下载」「分享」按钮；license 徽标（Apache-2.0）。【官网实测】
5. 首页卡片信息：图标、显示名、发布者命名空间、安装量、五星、版本号。列表按某种排序展示（未见排序参数文档）。【官网实测】

### 证据摘录
> 「推荐图标尺寸比例为 1:1，格式须为 PNG 或 JPEG，内容需清晰且无侵权风险，文件大小不得超过 5 MiB」——prodocs《扩展广场》上传要求第 3 条

> 「images.logo……尺寸 1:1，PNG/JPEG 格式……建议最少 500×500 大小。」「images.banner……尺寸 64:27，用于扩展商店页面的展示，JPEG 格式。」——prodocs《扩展配置文件》

> 「OSHWHub 7038 v1.0.9 … (61) Apache-2.0 … 详情 更改日志 历史版本 评论」「全部评论(61)」「在 登录 或 注册 后才可以进行评论操作」「适用EDA版本:~3.2.0」——jlc-ext.com 详情页（快照 `_sources/item-run-api-gateway.md` L73-92、L376-380、L682）

### 来源
- https://prodocs.lceda.cn/cn/api/guide/extensions-marketplace.html
- https://prodocs.lceda.cn/cn/api/guide/extension-json.html
- https://jlc-ext.com/item/oshwhub/run-api-gateway （快照 `_sources/item-run-api-gateway.md`）
- https://jlc-ext.com/ （首页卡片）

置信度：图标/banner/公开数据**高**；截图规格**未知（未记载）**。

---

## 6. 版本兼容性声明（engines / 客户端最低版本）

### 结论
1. **机制＝`extension.json` 的 `engines.eda`**，语义化版本范围，SDK 默认 `"^3.2.0"`；文档释义「扩展适配嘉立创 EDA 专业版（线上）版本」。JLCPCB 官方博客 FAQ：「各套件透過 extension.json 中的 engines.eda 宣告相容版本。安裝 Run API Gateway 前，請以該套件發佈版本的設定檔為準，核對你的用戶端版本。」【官方明确】
2. **广场展示**：详情页「扩展信息」栏显示「**适用EDA版本:~3.2.0**」（Run API Gateway 实例，其包内声明为 `^3.2.0`，页面渲染为 `~3.2.0`——展示口径与包内声明可能有符号差异，以实际上传后显示为准）。【官网实测】
3. **安装时是否强制校验 engines、不匹配时的行为（拒装/警告）：文档未记载**。【未知】
4. **扩展 API 版本独立于 EDA 客户端版本**（《接口稳定性》）：API 按 major.minor.patch 演进；major 变更不自动升级扩展、弃用方法尽量延寿；minor 新 API 在最新 EDA 中自动可用；「开发阶段的 API 仅当扩展被设置为开发版本时可用」，文档中有显著标识（如 BETA/feature）。→ 声明 engines 时要覆盖你实际用到的 API 所属版本；用 BETA API 要留意开发版本限制。【官方明确】
5. 扩展自身 `version` 必须 semver（major.minor.patch），每次上传新版本前递增；历史版本在广场保留。【官方明确】

### 证据摘录
> 「engines Object feature / engines.eda string feature：扩展适配嘉立创 EDA 专业版（线上）版本。」——prodocs《扩展配置文件》（默认模板 `"engines": {"eda": "^3.2.0"}`）

> 「嘉立创 EDA 专业版扩展 API 有自己的发布版本号，它并不等同于嘉立创 EDA 的版本号……扩展不会自动升级到这些版本」——prodocs《接口稳定性》（快照 `_sources/stability.md` L186-192）

> 「版本 v1.0.9 / 发布者 EasyEDA / …… / 适用EDA版本:~3.2.0」——jlc-ext.com 详情页侧栏（快照 L677-682）

### 来源
- https://prodocs.lceda.cn/cn/api/guide/extension-json.html
- https://prodocs.lceda.cn/cn/api/guide/stability.html （快照 `_sources/stability.md`）
- https://jlcpcb.com/hk/blog/easyeda-extension-api-guide （FAQ；快照 `_sources/jlcpcb-blog-extension-guide.md` L153）
- https://jlc-ext.com/item/oshwhub/run-api-gateway

置信度：机制**高**；强校验行为**未知**。

---

## 7. 比赛页面：工具生态赛道要求、截止时间、提交材料

页面 https://oshwhub.com/activities/ai-hardware-tool-ecosystem 于 2026-12-17 直接抓取成功（正文完整）。

### 结论
1. **时间线**：
   - **报名立项与作品提交：2026-12-03 ～ 2027-02-12**（同一窗口）；
   - 评审结果公示：**2027-03-01 ～ 2027-03-08**；
   - 颁奖：2027 年星火会（预计 2027 年 5-6 月），特等/金/银须**本人现场领奖**（主办方承担差旅，次日参观珠海基地）；奖金税后 30 个工作日内发放；
   - 嘉立创专用 Agent 预计 **2026-12-20 前**开放；选用嘉立创 Agent 与第三方平台**一视同仁**。【官方明确】
2. **工具生态赛道范围**：「EDA 插件 / CLI / SDK / MCP / AI 脚本 / 转换器」——EPRJ3 Doctor 原生扩展正中赛道。选题示例含「AI 辅助 DFM 检查」「AI 辅助工程改版」等，欢迎自选题。【官方明确】
3. **提交材料（作品提交要求）**：
   - **GitHub 公开仓库**（赛事期间**新建**，保留从启动起**真实、连续的 Commit/PR 记录**，不得临近截止一次性上传成品；评审期间保持可访问）；
   - **中文 README + 目标验收表**；
   - **≥3 个可运行测试案例**，README 写明安装步骤、运行命令、各案例预期结果；
   - **项目演示视频**（评审期间可正常查看；不要求露脸/专业剪辑；内容含使用场景、真实操作与可核验结果、异常处理、对照立项目标的完成情况与限制）；
   - **统一参赛话题 `#嘉立创EDA AI生态热身赛`**：README.md 与视频发布话题/简介均须完整保留。【官方明确】
4. **模型接入**：AI Agent 赛道必须接入模型；**工具生态赛道可按需接入**（非强制）。使用模型的作品须提供可复现运行记录，**至少验证一家厂商**，注明模型名称/版本+测试样例/预期结果/运行命令；同一作品版本同一组样例验证不同厂商，**实测通过厂商越多兼容性加分越多**。【官方明确】
5. **评审**：AI 评审（统一核验模板、支持人工复核）+ 社区影响力 + 大众评审 + 专家评审；评分权重/难度分段/专项加分规则评审前公布。主办方有权功能测试、材料核验、真实性审查。【官方明确】
6. **参赛规则要点**：每人仅报名一次、仅一个项目、仅一个赛道；须用**本人嘉立创账号**报名；项目须赛事期间新立项（已有项目不接受）；原创、不得抄袭/虚构功能；**嘉立创集团员工禁止参赛或挂名**；知识产权归创作者，但须授权主办方免费宣传使用；获奖作品若被删除/下架，主办方有权以官方名义重新上架存档并注明原作者。【官方明确】
7. **名额（工具生态赛道相关）**：特等奖 1 名（不限赛道，¥100,000+Offer）；金奖 2 名/银奖 4 名两赛道均分（即工具赛道约金 1 银 2）；**铜奖工具赛道 3 名**（¥5,000）；**优胜奖工具赛道 6 名**（¥2,500）；里程碑奖（合格完赛且综合得分前 60%）¥150/¥300 京东E卡或SMT券二选一、不限名额；完赛奖 ¥100 彩色 PCB 券、可叠加。【官方明确】
8. **报名前必做**：手动安装并打开最新版嘉立创 EDA 专业版，用官方练习提示词（安装 easyeda-cli-skill，做「锂电池供电 555 呼吸灯板、Type-C 充电」）跑通 CLI。【官方明确】
9. **是否必须上架扩展广场才能参赛：页面未提及**。提交基线是 GitHub 开源交付+视频；上架广场更像是「社区影响力」维度的加分动作而非硬门槛。【未知/推断】

### 证据摘录
> 「报名立项与作品提交时间 2026年12月3日–2027年2月12日」

> 「工具生态赛道：EDA 插件 / CLI / SDK / MCP / AI 脚本 / 转换器」

> 「开源材料：提供中文 README 和目标验收表。……复现说明：仓库须包含至少 3 个可运行的测试案例。README 中写明安装步骤、运行命令和各案例的预期结果。」

> 「GitHub 仓库的 README.md 以及项目演示视频的发布话题或简介，均须完整保留以下参赛话题。#嘉立创EDA AI生态热身赛」

> 「AI Agent 赛道须接入模型，工具生态赛道可按需接入。……只统计实测通过的厂商，同一家厂商只计一次。……实测通过的厂商越多，获得的兼容性加分越多。」

### 来源
- https://oshwhub.com/activities/ai-hardware-tool-ecosystem （2026-12-17 抓取，正文完整）
- https://github.com/easyeda/easyeda-cli-skill （报名练习用官方 CLI Skill）
- 配套活动（传播有礼）：https://oshwhub.com/activities/ai-hardware-tool-ecosystem/share

置信度：**高**（页面原文）；「上架非强制」为**推断**。

---

## 8. 上架材料清单草稿（EPRJ3 Doctor 专用）

> 现状核对：本仓库 `extensions/lceda/extension.json` 目前仍是 **SDK 默认模板**（`name: "your-extension-name"`、`uuid: ""`、`publisher: ""`、默认 logo、默认 headerMenus）。以下为上传前必须完成的清单。

### A. extension.json（必填项按官方 8 条）
- [ ] `name`：`eprj3-doctor`（仅 a-z/0-9/-，5-30 字符；全局唯一，上传前在广场搜一遍撞名）
- [ ] `uuid`：留空，首次 `npm run build` 自动生成回填（32 位小写 hex）；**此后保持不变**（命名空间以 uuid 识别）
- [ ] `displayName`：`EPRJ3 Doctor · 工程体检与验收`（可中文）
- [ ] `description`：一句话功能描述（体检/验收/规则检查定位）
- [ ] `version`：semver，如 `0.1.0`；每次上传递增
- [ ] `publisher`：开发者/团队名（详情页「发布者」展示此字段）
- [ ] `license`：`Apache-2.0` 或 `MIT`（与仓库 LICENSE 一致；比赛要求开源）
- [ ] `engines.eda`：`^3.2.0`（以实测通过的客户端版本为准；详情页会显示「适用EDA版本」）
- [ ] `categories`：≥1 个，建议 `["PCB", "Schematic", "Project"]`（可选值 Schematic/Symbol/PCB/Footprint/Panel/Library/Project/Other）
- [ ] `keywords`：如 `["DFM", "Review", "Acceptance", "eprj3", "AI"]`
- [ ] `images.logo`：**自定义** 1:1 PNG（≥500×500，≤5MiB，清晰、无侵权；**禁 SDK 默认 logo**）
- [ ] `images.banner`（可选）：64:27 JPEG，商店页展示
- [ ] `repository`：`{ "type": "github", "url": "<比赛新建公开仓库 URL>" }`
- [ ] `homepage`：仓库主页；`bugs`：仓库 issues URL（详情页「相关链接」展示）
- [ ] `entry`：保持 SDK 默认 `./dist/index` 且构建产物存在
- [ ] `headerMenus`：菜单 id 唯一；`registerFn` 对应 `export` 的 ES Module 方法；`menuItems` 与 `registerFn` 同级互斥；最多两层嵌套
- [ ] 全包扫描：**无手机号/邮箱等个人隐私信息**（源码注释、README、测试数据都查）

### B. 包内文档
- [ ] `README.md`（中文为主）：功能、安装步骤、运行命令、**≥3 个测试案例+预期结果**、外部交互权限开启指引、本地伴随应用启动方式与端口、CORS 说明、截图演示、**`#嘉立创EDA AI生态热身赛`** 话题、GitHub 仓库链接
- [ ] `CHANGELOG.md`：逐版本更新日志（详情页独立 Tab 渲染）
- [ ] `LICENSE` 与 license 字段一致；第三方依赖许可声明（仓库已有 THIRD_PARTY_NOTICES.md，随包或 README 引用）

### C. 构建与验证
- [ ] Node ≥20.5.0（AI 文档建议 ≥20.17.0）；`npm install`；`npm run build` 退出码 0
- [ ] 产物 `build/dist/eprj3-doctor_v<version>.eext` 存在；`.edaignore` 排除开发资料
- [ ] 客户端导入实测：V3 高级→扩展管理器→导入；V2 设置→扩展→扩展管理器→导入扩展
- [ ] 在扩展管理器开启「**外部交互**」权限后，localhost HTTP/WS 联调通过；伴随服务已配 CORS
- [ ] WebSocket 用唯一 ID（reload 后换新 ID，避免 register 空操作坑）
- [ ] 若用 BETA 文件 API：在**正式包**（非 build:dev）验证可用性；不可用则改走 HTTP/WS 传文件
- [ ] 正式包在目标 EDA 版本（engines 声明范围内）完整跑一遍验收表

### D. 账号与提交（研究结论，执行时由人操作）
- [ ] 嘉立创账号（passport.jlc.com，手机号绑定实名）；**比赛须本人账号报名**
- [ ] jlc-ext.com 登录 → 右上角「扩展管理」→「扩展上传」→ 选 `.eext`
- [ ] 留意旧流程提示：首次上传可能需在「版本管理」**切换为发布状态**才进审核
- [ ] 审核进度在扩展管理页跟踪；驳回看站内信息通知原因
- [ ] **提前量**：社区反映审核可以周计，建议不晚于 2027-01 中旬上传首版，给驳回-修改-复审留时间（提交截止 2027-02-12）

### E. 比赛侧并行材料
- [ ] 赛事期间新建 GitHub 公开仓库，保留连续 commit（勿一次性上传）
- [ ] 中文 README + **目标验收表**（仓库已有 ACCEPTANCE.md 可对接）+ ≥3 可运行测试案例
- [ ] 演示视频（场景/操作/异常处理/完成情况），发布话题含 `#嘉立创EDA AI生态热身赛`
- [ ] 若接入大模型：≥1 家厂商可复现运行记录（模型名/版本+样例+预期+命令）；多厂商实测加分
- [ ] oshwhub 报名立项（本人嘉立创账号，工具生态赛道，单项目单赛道）

---

## 9. 未能确认的问题清单（未知项）

1. **审核时长官方 SLA**：官方 FAQ 明确回避（日文版称未公开）；仅有社区「慢、落后多个版本」的定性证据。
2. **审核是否纯人工/机审+人工**：无官方文字说明。
3. **官方驳回原因清单/统计**：未发布；第 3 节所列驳回原因为规则推导。
4. **发布是否需手机号之外的实名（身份证/人脸）或企业认证**：协议仅要求手机号绑定；上传表单实际校验项无法登录验证。
5. **engines.eda 安装时是否强校验、版本不匹配的行为**：文档未记载。
6. **BETA API（文件系统读写等）在正式发布包中是否可用**：《接口稳定性》称「开发阶段 API 仅开发版本可用」，但 BETA 标记与「开发阶段」的对应关系未明确；需实测。
7. **「扩展管理」实际路由与上传表单字段**（是否有截图上传、权限声明、分类多选界面等）：登录墙后无法查看；`/manage` 实测 404。
8. **SYS_IFrame 能否直接加载外部 localhost URL**：文档只描述包内 HTML；未确认。
9. **比赛是否强制上架扩展广场**：活动页未提及；推断非硬门槛（GitHub+视频为基线），建议报名后向主办方确认。
10. **jlcext.com（国际站）与 jlc-ext.com（中文站）账号/数据是否互通**：两域名分别见于 EN/CN 文档，未验证互通性。
11. **GitHub easyeda 组织完整仓库列表**：API 限流（403），仅取组织首页第一页（按最近更新排序）；已覆盖 SDK/Skill/官方扩展示例等关键仓库。

---

## 附：来源总表（访问日期均为 2026-12-17）

| 来源 | 性质 | 快照 |
|---|---|---|
| https://prodocs.lceda.cn/cn/api/guide/extensions-marketplace.html | 官方·上传指南（2026-11-17 更新） | r.jina.ai 全文（会话内） |
| https://prodocs.lceda.cn/cn/api/user-guide/using-extension.html | 官方·安装/权限（2026-11-17 更新） | r.jina.ai 全文（会话内） |
| https://prodocs.lceda.cn/cn/api/guide/extension-json.html | 官方·配置字段 | r.jina.ai 全文（会话内） |
| https://prodocs.lceda.cn/cn/api/guide/how-to-start.html | 官方·SDK/构建（2026-12-04 更新） | r.jina.ai 全文（会话内） |
| https://prodocs.lceda.cn/docs/how-to-start-for-ai.md | 官方·AI 初始化 | `_sources/how-to-start-for-ai.md` |
| https://prodocs.lceda.cn/cn/api/guide/how-to-publish.html | 官方·旧版发布页（2025-04-27） | 搜索快照 |
| https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_clienturl.request.html | 官方·API（localhost 示例/CORS/权限） | `_sources/clienturl-request.md` |
| https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_websocket.register.html | 官方·API（ws://127.0.0.1 示例/权限） | `_sources/websocket-register.md` |
| https://prodocs.lceda.cn/cn/api/reference/pro-api.sys_filesystem.html | 官方·文件 API（BETA 标记） | `_sources/sys-filesystem.md` |
| https://prodocs.lceda.cn/cn/api/guide/inline-frame.html | 官方·IFrame | `_sources/inline-frame.md` |
| https://prodocs.lceda.cn/cn/api/guide/stability.html | 官方·接口稳定性 | `_sources/stability.md` |
| https://prodocs.lceda.cn/cn/api/guide/invoke-apis.html | 官方·调用/调试 | `_sources/invoke-apis.md` |
| https://jlc-ext.com/ | 官方·广场首页（导航/卡片/登录注册） | r.jina.ai 全文（会话内） |
| https://jlc-ext.com/item/oshwhub/run-api-gateway | 官方·详情页实例（数据/engines 展示/评论） | `_sources/item-run-api-gateway.md` |
| https://jlc-ext.com/manage | 实测 404 | `_sources/jlc-manage.md` |
| https://jlcpcb.com/hk/blog/easyeda-extension-api-guide | 官方博客·发布 FAQ（2026-12-04） | `_sources/jlcpcb-blog-extension-guide.md` |
| https://jlcpcb.com/jp/blog/easyeda-extension-api-guide | 官方博客·日文版（时长未公开） | 搜索快照 |
| https://oshwhub.com/page/license-agreement | 官方·项目授权许可协议（扩展专条） | `_sources/oshwhub-license-agreement.md` |
| https://lceda.cn/page/legal | 官方·用户协议（2026-08-18，实名条款） | 搜索快照 |
| https://lceda.cn/page/privacy | 官方·隐私政策（手机号注册） | 搜索快照 |
| https://oshwhub.com/activities/ai-hardware-tool-ecosystem | 官方·比赛页（全文抓取） | 会话内 |
| https://github.com/easyeda | 官方·组织仓库列表（第一页） | r.jina.ai（会话内） |
| https://github.com/easyeda/easyeda-api-sdk | 官方·SDK README | `_sources/sdk-readme.md` |
| https://github.com/easyeda/eext-run-api-gateway 、easyeda-api-skill 、easyeda-cli-skill 、easyeda-eprj3-skill 、easyeda-schematic-review-skill | 官方·扩展/Skill 仓库 | 组织页+详情页引用 |
| https://linux.do/t/topic/1637682/5 | 社区·审核时长吐槽（2026-02-23） | 搜索快照 |
| https://mp.weixin.qq.com/s?__biz=MzE5OTI3MDk5Nw==&mid=2247677914&idx=1&sn=75aaf63d37ed84a6bfdc260e346e6428 | 官方公众号·Run API Gateway 架构 | 搜索快照 |
| https://mp.weixin.qq.com/s?__biz=MzE5OTI3MDk5Nw==&mid=2247677289&idx=1&sn=80350c60876acf63524dfac089fd64eb | 官方公众号·免费插件推介 | 搜索快照 |

> 备注：`_sources/` 内为 r.jina.ai 阅读代理抓取的全文 markdown（含站点导航），正文位于文件尾部；本仓库 `docs/evidence/api/SYS_IFrame.json` 等既有探针证据仅作只读参考，未改动。