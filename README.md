# AiCode 插件索引

## 概述

本仓库是 AiCode 的插件索引仓库，仅维护一个 `index.json`，用于描述可用插件及其发布信息。

插件源码与安装包不存放在本仓库。每个插件由作者在自己的 GitHub 仓库中维护，并通过该仓库的 Release 发布安装包。

## 仓库结构

```text
.
├── index.json
├── schema/
│   └── index.schema.json
├── scripts/
│   └── validate_index.py
└── .github/
    └── workflows/
        └── validate-index.yml
```

- `index.json`：插件索引的唯一数据文件。
- `schema/index.schema.json`：索引的 JSON Schema，用于编辑器和校验工具检查格式。
- `scripts/validate_index.py`：本地与 CI 共用的校验脚本。
- `.github/workflows/validate-index.yml`：推送到 `main` 或提交 PR 时自动校验。

## 索引格式

### 顶层字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `schema_version` | integer | 是 | 索引格式版本，当前固定为 `1` |
| `plugins` | array | 是 | 插件条目列表 |

### `plugins[]` 字段

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `id` | string | 是 | 插件唯一标识，必须与包内 `plugin.json` 的 `id` 一致；格式为 `发布者.插件名`，恰好一个点分隔两段，每段 1–32 个字符。首字符为 ASCII 小写字母（`a-z`）或汉字（U+3400–U+4DBF、U+4E00–U+9FFF）；后续字符另允许 ASCII 数字（`0-9`）与连字符（`-`）。不支持大写字母、下划线、空格或其它 Unicode 范围（如 CJK 扩展 B 及以后） |
| `name` | string \| object | 是 | 插件展示名称，可写成字符串或语言映射 |
| `description` | string \| object | 是 | 插件简介，可写成字符串或语言映射 |
| `author` | string | 是 | 发布者标识，必须与包内 `plugin.json` 的 `publisher` 一致，并与 `id` 第一段完全一致；字符规则与 `id` 单段相同（1–32 字符，首字符 ASCII 小写或汉字，后续另允许数字与连字符） |
| `repository` | string | 是 | 插件源码仓库，必须为 GitHub 仓库地址 |
| `logo` | string | 否 | 插件图标地址，必须为 https URL |
| `homepage` | string | 否 | 项目主页地址，必须为 https URL |
| `license` | string | 否 | 许可证标识，例如 `MIT` |
| `tags` | array | 否 | 分类标签；填写时 1–4 个且不可重复 |
| `version` | string | 否 | 当前版本，SemVer，不能以 `v` 开头；未填写时默认最新版 |
| `min_app_version` | string | 否 | 最低兼容的 App 版本，SemVer 格式 |

`tags` 可选值：

`provider`、`tool`、`skill`、`agent`、`mcp`、`ui`、`integration`、`other`。

### 本地化文本

`name` 与 `description` 可以写成两种形式：

- 单一字符串：对所有语言生效；
- 语言标签到文本的映射，可含 `default` 键：`{"default": "Demo Kit", "zh-CN": "演示套件"}`。

取值顺序：完整标签（`zh-CN`）→ 语言部分（`zh`）→ `default` → `en` → 第一项。标签统一为小写、`-` 分隔，`zh_CN` 与 `zh-cn` 视为同一个；标签必须是 `zh`、`zh-cn` 这类语言标签，最多 16 种。`name` 最多 120 字符且不允许换行，`description` 最多 2000 字符且允许换行。

## 示例

```json
{
  "schema_version": 1,
  "plugins": [
    {
      "id": "author-name.aicode-sample-plugin",
      "name": { "default": "AiCode Sample Plugin", "zh-CN": "AiCode 示例插件" },
      "description": { "default": "An AiCode sample plugin.", "zh-CN": "一个 AiCode 示例插件。" },
      "author": "author-name",
      "repository": "https://github.com/author-name/aicode-sample-plugin",
      "logo": "https://raw.githubusercontent.com/author-name/aicode-sample-plugin/main/logo.png",
      "homepage": "https://github.com/author-name/aicode-sample-plugin",
      "license": "MIT",
      "tags": ["tool"],
      "version": "1.0.0",
      "min_app_version": "1.14.0"
    }
  ]
}
```

## Release 规范

- 纯 ASCII 插件 ID 的资产文件名仍为 `{id}_{version}.zip`。
- 含汉字的插件 ID 使用 `cn-{sha256(id UTF-8)}_{version}.zip`，SHA-256 输出 64 位小写十六进制；例如 `中文.示例插件` 的资产名为 `cn-5d53b86adde587401f28cc5c58687d8d5f5a7a03d9835f49333dff9f3eadebc9_1.0.0.zip`。
- 中文 ID 与 `publisher` 必须原样写进 ZIP 内的 `plugin.json`；`publisher` 与 `id` 第一段相同。
- 发布顺序：作者先在自己的 GitHub 仓库创建 Release 并上传资产，再向本仓库提交 `index.json` 条目并合并；宿主读取合并后的整个 `index.json` 发现插件，因此索引条目合并时 Release 资产必须已存在。

## 维护约定

- 一个插件对应 `plugins` 数组中的一个对象。
- 插件作者更新时修改自己的对象并提交 PR。
- 推送到 `main` 和 PR 会触发 GitHub Actions，校验索引格式、GitHub 仓库、Release 资产，以及包内 `plugin.json` 的 `id`、`version`、`publisher`、`repository` 与 `name` / `description`。
- 索引中出现的每种语言文本必须与包内清单一致；索引未覆盖的语言只给出警告。
- 提交前可在本地运行 `python3 scripts/validate_index.py`，需要先安装依赖：`python3 -m pip install jsonschema`。
