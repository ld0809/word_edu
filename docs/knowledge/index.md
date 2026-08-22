# 项目知识库索引
本索引汇总 `gaozhong_english` 的稳定架构、业务、组件、API、数据和运维事实，并指向各领域的唯一权威条目。

## Architecture

知识库覆盖当前 MVP 的运行边界和维护方式；入口规则见根目录 [`CLAUDE.md`](../../CLAUDE.md)。条目按事实归属维护，跨域内容通过链接引用，不在索引中复制实现细节。

| 领域 | 权威条目 | 维护触发 |
| --- | --- | --- |
| 系统架构 | [`architecture/system-overview.md`](architecture/system-overview.md) | 模块、数据流、数据库或配置变化 |
| 认证与学习业务 | [`business/authentication-and-learning.md`](business/authentication-and-learning.md) | 会话、阶段、教材选择、调度、埋点或记录规则变化 |
| 学习卡 UI | [`components/learning-word-card.md`](components/learning-word-card.md) | 字段、交互、响应式或可访问性变化 |
| HTTP API | [`public/api-contract.md`](public/api-contract.md) | 路由、DTO、响应或错误码变化 |
| 词库数据管线 | [`data/vocabulary-pipeline.md`](data/vocabulary-pipeline.md) | 来源、schema、导入或审核变化 |
| 本地开发与运维 | [`operations/local-development.md`](operations/local-development.md) | 命令、环境变量、检查或测试变化 |

## API

对外接口的完整基线在 [`public/api-contract.md`](public/api-contract.md)；认证和学习行为的原因与状态机在 [`business/authentication-and-learning.md`](business/authentication-and-learning.md)。埋点分析（8 类事件、dau/wau/mau/漏斗/留存）和 SEO 公开接口（`/api/landing`、`/api/words`）的架构归属见 [`architecture/system-overview.md`](architecture/system-overview.md)。

## Usage

首次阅读建议依次查看架构、业务/API、组件和数据管线，之后按 [`operations/local-development.md`](operations/local-development.md) 启动或验证项目。学习阶段支持小学（`elementary`，14 册：`pep-primary-*` 8 册 + `pep-2024-*` 6 册）与高中（`high`，7 册 `pep-2019-*`），新用户默认 `pep-2019-b1`，通过 `PATCH /api/learning/textbooks/current` 在本阶段内切换。

## Constraints

- 每个领域条目必须保留标题后的单句摘要、四个稳定章节、源码引用和返回索引的链接；本索引自身是入口例外。
- 事实只在一个条目中权威维护；数字、错误码和外部来源状态变化时必须同步更新引用它的条目。
- 仓库没有 `docs/robots.txt`（公开文档导出规则未配置）；但 `dist/robots.txt` 由 `npm run build:seo` 生成，服务于线上 SEO。

## Sources

- 应用模块和全局 API 前缀：[`server/src/app.module.ts`](../../server/src/app.module.ts)、[`server/src/configure-app.ts`](../../server/src/configure-app.ts)
- 前端 API 类型：[`frontend/src/api/types.ts`](../../frontend/src/api/types.ts)
- 根级持续维护规则：[`CLAUDE.md`](../../CLAUDE.md)
