# 尤湖沿影视在线接口总仓

本仓库用于长期整理、维护**新编写或已获授权使用**的影视应用配置。第三方来源仅在其仓库许可证符合许可白名单时才会被自动导入；上游站点的内容授权与服务条款仍需单独确认。

## 固定入口

GitHub Pages 网页地址：

`https://huqingci1234.github.io/youhuyan-tv-api/`

TVBox / OK影视兼容配置：

`https://huqingci1234.github.io/youhuyan-tv-api/tvbox.json`

原始文件备用地址：

`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/tvbox.json`

## 目录约定

- `tvbox.json`：统一导入入口，当前已写入首批 29 个去重后的 HTTPS CMS 站点条目。
- `sources/auto-sources.json`：来源清单及许可证白名单。
- `sources/refresh-status.json`：最近一次自动刷新、来源导入和接口检测结果。
- `scripts/auto_refresh.py`：自动发现、许可筛选、清理敏感字段、去重和 HTTP/JSON 接口检测。
- `index.html`、`status.html`：公开状态页面。

## 自动更新机制

- 每 6 小时自动检查一次，也可以在 GitHub Actions 中手动运行。
- 自动采集、提交和 GitHub Pages 发布由同一个工作流完成，并使用统一并发组串行执行，避免重复部署和提交冲突。
- 自动导入仅接受许可证白名单中的来源；当前白名单为 MIT。
- 导入前会清理 Cookie、Token、密码、授权头等敏感字段，并拒绝明显的本机、内网和非公网 IP 地址。
- 接口检测会记录 HTTP 状态码和 JSON 响应情况；连续三次检测失败才会从主配置移除，避免一次临时故障导致误删。

## 检测能力边界

接口检测只代表 HTTP/JSON API 响应符合基本预期，**不代表影视播放一定成功**，也不能证明内容授权、播放速度或 4K 画质。真实播放效果仍需在 TVBox / OK影视客户端逐项验证。

## 联系方式

- QQ交流群：**571111598**
- 个人联系 QQ：**295958494**
- [点击通过 QQ 联系我](https://wpa.qq.com/msgrd?v=3&uin=295958494&site=qq&menu=yes)

维护：尤湖沿科技
