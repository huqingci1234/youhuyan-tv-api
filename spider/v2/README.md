# 尤湖沿 Spider V2

V2 与现有 Spider 保持并行，不覆盖现有 JAR、JS 或 `tvbox.json`。它是新一代可配置适配层，先支持公开 CMS/JSON 点播接口。

## 目录约定

- `src/main/java/com/github/catvod/spider/Youhuyan.java`：现有 Java JAR 兼容入口（保留）。
- `js/youhuyan.js`：现有 QuickJS 兼容入口（保留）。
- `v2/js/youhuyan-v2.js`：新版可配置 QuickJS Spider。
- `v2/README.md`：V2 接入规范。

## V2 能力

- 顶层与 `data` 嵌套 JSON 结构识别。
- 分类字段别名：`class / classes / category`。
- 列表字段别名：`list / vod / videos`。
- 可配置分类、首页、搜索、详情接口模板。
- 可配置字段映射、请求头和超时。
- 统一输出播放器常见 VOD 字段。
- 对来源错误、空数据和非法播放地址进行显式处理。

## ext 配置示例

```json
{
  "api": "https://example.org/api.php/provide/vod/",
  "name": "示例公开 CMS",
  "timeout": 12000,
  "fields": {
    "id": "vod_id",
    "name": "vod_name",
    "pic": "vod_pic",
    "remarks": "vod_remarks",
    "year": "vod_year",
    "type_id": "type_id",
    "type_name": "type_name",
    "play_from": "vod_play_from",
    "play_url": "vod_play_url"
  },
  "endpoints": {
    "home": "ac=list",
    "homeVod": "ac=videolist&pg=1",
    "category": "ac=videolist&t={tid}&pg={page}",
    "search": "ac=videolist&wd={wd}&pg={page}",
    "detail": "ac=detail&ids={id}"
  }
}
```

字段映射和 endpoint 模板按来源单独配置。默认模板适用于常见 CMS，不代表所有站点都采用同一协议。

## 验证门槛

单纯能加载 JS 不等于站点适配完成。每个来源需要分别通过首页分类、分类分页、搜索、详情、播放五项测试，并在目标播放器上记录版本和结果。未完成的来源保持 disabled，不自动发布。
