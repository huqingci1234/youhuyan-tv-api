# 尤湖沿专用 Spider / JAR

本目录是专用采集引擎的独立开发区。现有 `tvbox.json`、`4k.json` 和自动刷新流程不因本目录开发而改变。当前已加入第一版通用 CMS Java Spider 源码与 GitHub Actions JAR 构建流程。首个 JAR 已成功编译并通过 DEX/JAR 基础检查；播放器真机兼容尚未完成，因此暂不把任何播放器标记为已验证。

## 目标

以“我不是摸鱼儿”的站点目录组织方式为参考，使用自有命名、分类、图标与调用标识；只借鉴配置结构和交互思路，不复制第三方 JAR、源码、私有规则或站点凭据。

## 多播放器兼容策略

不能承诺一个 Android JAR 在所有 TVBox 分支上通用：不同播放器可能使用不同 CatVod SDK、类加载器、Android API、QuickJS 运行时和返回字段约定。采用分层适配：

1. **标准 JSON/CMS 层**：普通播放器优先使用 type 0/1，覆盖面最大。
2. **Java Spider JAR 层**：Android 播放器使用标准 `com.github.catvod.spider.*` / CatVod Spider 接口；首个 `Youhuyan` JAR 已完成构建，再逐个验证影视仓、TVBox、EasyBox、OK影视等分支。
3. **JavaScript Spider 层**：已加入 `spider/js/youhuyan.js` 通用 CMS 适配器，对支持 QuickJS Spider 的播放器提供 JS 路径，作为不支持目标 JAR 的兼容补充。
4. **能力探测与降级**：按播放器实际支持能力选择实现；不支持 JAR 的客户端回退 JSON/JS，不把 JAR 宣称为全平台通用。

## JAR 站点配置约定

`type: 3`、`api: csp_Youhuyan`、`jar` 指向本项目发布的 JAR。每个站点通过 `ext` 传入自己的 API 地址、分类映射和请求头；不在 JAR 中硬编码账号、Cookie 或访问令牌。

## 内容准入

- 仅点播；不采集直播、网盘绑定、音乐、听书、体育或成人内容。
- 只接入公开可访问、获准使用的站点/API；不绕过登录、付费、DRM、访问控制或反爬保护。
- 过滤博彩/成人站点名称和元数据；源本身动态返回的内容仍需在结果层二次检查。
- “4K”标签不是证据。只有实际播放流探测到 3840×2160 或约定的 4K 宽银幕分辨率，才允许标记真 4K。
- 播放器返回直链时设置 `parse: 0`；网页地址、需要嗅探或解析的地址不得伪装成免解析。

## 开发顺序

1. 固化 CatVod 标准接口与 Java 17/Android 7 基线。
2. 建立可编译、可验证的最小 JAR。
3. 加入站点适配器、分类和命名清单。
4. 为目标播放器建立逐项兼容测试矩阵；每个版本记录实测结果。
5. 通过 GitHub Actions 自动编译、计算 SHA-256、发布 JAR 和版本清单。

## 参考的公开接口文档

- FongMi CatVodSpider 开发说明：<https://github.com/FongMi/CatVodSpider>
- TVBox Spider 接口说明：<https://github.com/bkhq/tvbox/blob/main/docs/SPIDER.md>

上述项目只作为公开接口规范参考；本项目将维护自己的实现。


## 当前构建产物

- Java JAR：`https://huqingci1234.github.io/youhuyan-tv-api/jar/youhuyan-spider.jar`
- SHA-256：`https://huqingci1234.github.io/youhuyan-tv-api/jar/youhuyan-spider.jar.sha256`
- QuickJS：`https://huqingci1234.github.io/youhuyan-tv-api/spider/js/youhuyan.js`

JAR 已成功编译并完成基础结构检查；JS 适配器已提交。播放器真机加载、搜索、详情和播放仍须逐个验证。

## 摸鱼儿风格迁移目录（101 项）

已从独立镜像 `/moyu.json` 生成 `spider/moyu-adaptation.json`：保留 101 个站点的原始显示名称、顺序、分组和上游类名，按原名称末尾的 `┆分类` 自动归类。此目录是迁移工作台，不是已可播放的成品配置：当前 101 项均为待适配/未验证，不能直接把上游 `csp_*` 名称替换成 `csp_Youhuyan`，否则会造成大量假可用源。

### 适配批次

1. **通用公开 CMS**：仅接入明确提供标准 JSON CMS API 的站点，复用自研 Java/QuickJS CMS 适配器。
2. **公开 JSON 数据源**：单独编写 feed/目录适配器，先验证数据结构，再补齐详情与播放能力。
3. **专有 Spider 类**：逐类重新实现公开网页/API流程；不复制上游 JAR、私有代码或解密专有 ext。
4. **特殊能力**：本地文件、网盘搜索/推送、音乐、有声、体育、直播及壁纸等分开适配，不能混作普通影视 CMS。

只有完成分类、搜索、详情、播放的接口测试，且通过至少一个目标播放器验证后，才会从待适配目录进入正式可导入配置。原有 `tvbox.json` 不受影响。
