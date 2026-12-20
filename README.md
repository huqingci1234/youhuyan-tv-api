# 尤湖沿 4K 精选影视接口库

## 固定入口

- 4K 专用配置：`https://huqingci1234.github.io/youhuyan-tv-api/4k.json`
- 旧版兼容配置（保留原内容）：`https://huqingci1234.github.io/youhuyan-tv-api/tvbox.json`
- 原始 4K 文件：`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/4k.json`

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
