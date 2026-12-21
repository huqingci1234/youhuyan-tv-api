# 尤湖沿 4K 精选影视接口库

## 固定入口

- 4K 专用配置：`https://huqingci1234.github.io/youhuyan-tv-api/4k.json`
- 旧版兼容配置（保留原内容）：`https://huqingci1234.github.io/youhuyan-tv-api/tvbox.json`
- 原始 4K 文件：`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/4k.json`

## 统一测试主接口（摸鱼儿 + 原有资源）

- 统一配置：`https://huqingci1234.github.io/youhuyan-tv-api/youhuyan.json`
- Raw 地址：`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/youhuyan.json`

该配置将摸鱼儿 101 个站点按原名称、分类顺序放在前面，并保留原 `tvbox.json` 的 163 个站点，合计 264 项。为避免破坏旧入口，原 `tvbox.json` 未覆盖。此统一测试配置引用摸鱼儿公开配置所指定的上游 Spider JAR，以加载其 `csp_*` 专用类；第三方 JAR 与各站点可用性仍需在目标播放器实测，不能视为尤湖沿已完成逐类重写。若上游 JAR 无法访问或与播放器版本不兼容，应回退原 `tvbox.json`。

## 摸鱼儿完整上游镜像

- 完整原始配置（101 个站点，保留原始分类、排序、ext、直播与播放器参数）：`https://huqingci1234.github.io/youhuyan-tv-api/moyu.json`
- GitHub 原始文件：`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/moyu.json`
- 来源与数量清单：`sources/moyu-manifest.json`

该文件是摸鱼儿公开配置的原样镜像，独立于现有 `tvbox.json`，不会覆盖旧入口。原配置引用上游 Spider JAR 及其专有 `csp_*` 类；镜像完成不等于这些类已移植进尤湖沿自研 JAR，后续需逐类适配并做播放器测试。

## 4K 收录标准

只接受实际播放流达到以下分辨率的来源：3840×2160（4K UHD）或 3840×1610（宽银幕 4K）。必须经过搜索、详情、播放和实际视频流分辨率检查。仅能打开 JSON、HTTP 返回 200、名称含“4K”均不算通过。

## 自动更新策略

- 已关闭从陌生仓库自动发现并批量导入 TVBox 配置的功能。
- 已关闭自动灌入普通 CMS 采集站点的功能。
- 自动任务只更新状态，不会把未验证的来源标为 4K。
- 旧版 `tvbox.json` 保留原数据，避免误删；它不是 4K 专用清单。
- `4k.json` 只收录通过实际播放和分辨率验证的项目，没有通过验证的来源时保持空列表，不凑数。

## 联系方式

- QQ交流群：**571111598**
- 个人联系 QQ：**295958494**

维护：尤湖沿科技


## 尤湖沿专用 Spider（首个测试构建）

- JAR：https://huqingci1234.github.io/youhuyan-tv-api/jar/youhuyan-spider.jar
- SHA-256：https://huqingci1234.github.io/youhuyan-tv-api/jar/youhuyan-spider.jar.sha256
- 源码与兼容说明：`spider/README.md`

当前 0.1.0 已完成自动编译和基础结构检查；尚未完成各播放器真机加载、搜索、详情和播放测试。不要将“构建成功”理解为“所有播放器已兼容”。现有 `tvbox.json` 未自动切换到新 JAR，避免影响旧播放器和原有站点。