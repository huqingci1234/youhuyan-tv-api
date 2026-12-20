# 尤湖沿影视在线接口总仓

本仓库用于长期整理、维护**新编写或已获授权使用**的影视应用配置。旧仓库中的接口不自动搬运，也不重复收录。

## 固定入口

启用 GitHub Pages 后，网页地址：

`https://huqingci1234.github.io/youhuyan-tv-api/`

TVBox / OK影视兼容配置（当前为待填充模板）：

`https://huqingci1234.github.io/youhuyan-tv-api/tvbox.json`

原始文件备用地址：

`https://raw.githubusercontent.com/huqingci1234/youhuyan-tv-api/main/tvbox.json`

## 目录约定

- `tvbox.json`：统一导入入口。当前已写入首批 29 个去重后的 HTTPS CMS 站点条目；站点可用性仍需客户端逐一播放验证。
- `sources/`：按项目或来源拆分的配置片段与维护记录。
- `CHANGELOG.md`：记录每次新增、移除和修复。
- `index.html`：公开状态页，展示入口和维护说明。

## 当前状态

这是初始化骨架，`tvbox.json` 暂无影视站点条目，因此现在导入不会出现可播放片源。不会为了填满列表而放入未经验证、重复或未经授权的第三方接口。

## 更新原则

1. 新增前先检查是否与本仓库已有条目重复。
2. 记录来源、用途、最后检查日期及可用性。
3. 只收录公开且获准使用的来源；不托管盗版影视内容。
4. 新增配置后验证 JSON 格式，并更新变更记录。
5. GitHub Pages 不承诺永久可用；建议保留仓库备份与原始文件备用地址。

## 联系方式

- QQ交流群：**571111598**
- 个人联系 QQ：**295958494**
- [点击通过 QQ 联系我](https://wpa.qq.com/msgrd?v=3&uin=295958494&site=qq&menu=yes)

如需反馈接口失效、提交可授权的配置或咨询合作，可通过以上方式联系。

第三方配置来源：`cluntop/tvbox`（MIT License，保留原作者许可声明）；各上游站点的内容授权与服务条款独立于该仓库代码许可，使用前请自行确认。

维护：尤湖沿科技
