# 系统架构总览
系统由 React/Vite 浏览器客户端、NestJS HTTP API、一个可写学习 SQLite 和一个只读词库 SQLite 组成；包含认证、学习、埋点分析、SEO 公开接口和音频五大服务能力。

## Architecture

```text
浏览器 (frontend/src) -> /api NestJS (server/src) -> learning_app.sqlite
                                      \-> pep_senior_high_english.sqlite (只读，含 word_morphology/word_mnemonics 记忆辅助表)
                                      \-> data/audio (受路径校验的音频文件)
                                      \-> data/word-image-manifest.json -> frontend/public/images/network
                   SEO 构建 (scripts/generate-seo-pages.mjs) -> dist/words/<id>/index.html + sitemap.xml + robots.txt
```

- 前端独立目录是 `frontend/`；入口是 [`frontend/src/main.tsx`](../../../frontend/src/main.tsx)，页面路由和认证上下文位于 [`frontend/src/App.tsx`](../../../frontend/src/App.tsx) 与 [`frontend/src/auth/AuthContext.tsx`](../../../frontend/src/auth/AuthContext.tsx)。
- 前端路由包含：公开着陆页 `/`（LandingPage）、词条索引 `/words`（WordsIndexPage）、词条详情 `/words/:wordId`（WordDetailPage）、登录/注册、Onboarding 引导 `/onboarding/stage`+`/onboarding/book`、学习首页 `/learn`（LearnHomePage）、学习会话 `/learn/session`（LearningPage）、管理看板 `/admin/stats`（AdminStatsPage）。
- NestJS 在 [`server/src/app.module.ts`](../../../server/src/app.module.ts) 注册 `auth`、`users`、`learning`、`analytics`、`public`、`audio` 和 `database` 能力；[`server/src/configure-app.ts`](../../../server/src/configure-app.ts) 设置 `/api` 前缀、Cookie 解析、CORS、校验管道和可信代理。
- [`server/src/database/database.service.ts`](../../../server/src/database/database.service.ts) 为学习库启用 WAL、忙等待和外键，为词库启用只读/查询模式；学习库启动时执行幂等迁移（含 `users.current_textbook_id` 列、`learning_sessions.textbook_id` 列、`events` 表及索引的 `addColumnIfMissing` 迁移辅助方法）。
- 21 册教材全部在词库中：小学 14 册（旧版 8 册 `pep-primary-3a`…`pep-primary-6b` + 2024 修订版 6 册 `pep-2024-3a`…`pep-2024-6a`）+ 高中 7 册（b1/b2/b3/x1/x2/x3/x4）。学习阶段支持 `elementary`（小学）与 `high`（高中），服务端按用户阶段过滤教材（`textbookStage()`，`pep-primary-*` 与 `pep-2024-*` 均属 elementary，见 [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)）；用户通过 `PATCH /api/learning/textbooks/current` 在本阶段内选册，`getOrCreateSession` 按用户当前教材从词库取词，先在 vocabulary 库预加载 word→textbook 映射（`wordTextbookIndex`），在 JS 层过滤学习库的 history，**不使用跨库 SQL JOIN**。已有 2024 修订版对应年级的旧版册（`pep-primary-3a/3b/4a/4b/5a/6a`）通过 `DEPRECATED_TEXTBOOKS` 从选册入口与 landing/词库索引筛选器隐藏（词条数据、SEO 静态页、`GET /api/words` 查询全部保留），已选旧册的用户在 `resolveCurrentTextbookId` 中自动映射到对应 2024 册；`pep-primary-5b/6b` 保留可见（2024 版尚未出版，预计 2027 春）。
- 埋点分析由 [`server/src/analytics/analytics.service.ts`](../../../server/src/analytics/analytics.service.ts) 提供：`events` 表记录 8 类事件（`register`、`login`、`stage_selected`、`session_start`、`word_recorded`、`self_test_toggled`、`feedback_submitted`、`textbook_selected`），`track()` 方法 try/catch 吞错不阻塞主流程；`stats()` 返回 dau/wau/mau/漏斗/留存/教材分布/反馈聚合。管理接口 `GET /api/admin/stats` 通过 `x-admin-token` header 与 `ADMIN_TOKEN` 环境变量校验。
- SEO 公开接口由 [`server/src/public/public.service.ts`](../../../server/src/public/public.service.ts) 提供：`GET /api/landing`（着陆页数据）、`GET /api/words`（词条列表分页）、`GET /api/words/:id`（词条详情含释义/senses），供 SPA 侧 `/words/:id` 页面动态渲染。
- SEO 构建脚本 [`scripts/generate-seo-pages.mjs`](../../../scripts/generate-seo-pages.mjs) 以 `dist/index.html` 为模板，从词库读取全部词条，为每个词生成 `dist/words/<id>/index.html`（含 title/description/og/JSON-LD），并生成 `dist/sitemap.xml` 和 `dist/robots.txt`；运行命令 `npm run build:seo`，前置 `npm run build`。
- 学习卡当前**不展示图片**；图片数据管线仍保留——学习服务通过 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts) 按清单 mtime 验证并读取网络图片清单，优先解析 `images/network` 中的缓存实拍图，无有效记录时回退按词条 ID 生成的 SVG，`imageUrl/imageAlt` 随会话返回。图片采集和来源追溯的权威说明见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)。
- 构词拆解（`word_morphology`）与中文助记（`word_mnemonics`）由 [`scripts/enrich_memory_aids.py`](../../../scripts/enrich_memory_aids.py) 写入词库，学习服务随会话返回 `morphology`/`mnemonic`（缺失或旧库返回 `null`），词卡在释义前展示，自测模式下以构词分割作为回忆线索。
- 近义词辨析（`word_synonyms`）由 [`scripts/enrich_pep_2024.py`](../../../scripts/enrich_pep_2024.py) 创建并填充（人工 curated 48 对、中文辨析、`pending` 待复核），学习服务随会话返回 `synonyms`（旧库无表返回空数组），词卡在词形变化后展示"近义词辨析"区块；该脚本同时为 2024 册词条复用/生成例句、构词、助记与词形（规则引擎生成行标 `generated_pending`）。
- API 默认监听 `3001`，Vite 默认监听 `5173`；前端通过 `credentials: include` 携带会话 Cookie。

## API

HTTP 路由按模块暴露：认证 `/api/auth/*`、用户阶段 `/api/users/me/stage`、学习 `/api/learning/*`（含教材概览 `/api/learning/textbooks` 和选册 `/api/learning/textbooks/current`）、埋点 `/api/events`（仅 `self_test_toggled`）、管理看板 `/api/admin/stats`（`x-admin-token` 校验）、公开接口 `/api/landing`+`/api/words`+`/api/words/:id`、音频 `/api/audio/:wordId`。字段和错误码以 [`../public/api-contract.md`](../public/api-contract.md) 为准。

## Usage

- 本地联合启动：`npm run dev:all`。
- 分别启动：`npm run dev:server` 和 `npm run dev`。
- 全量构建：`npm run build:all`。
- SEO 静态页生成：`npm run build:seo`（前置 `npm run build`）。
- 修改默认数据库路径、词库教材范围或音频根目录时使用 [`server/src/app-options.ts`](../../../server/src/app-options.ts) 支持的 `LEARNING_DB_PATH`、`VOCABULARY_DB_PATH`、`VOCABULARY_TEXTBOOK_ID`、`AUDIO_ROOT`、`ADMIN_TOKEN`；前端来源由 `FRONTEND_ORIGIN` 控制。

## Constraints

- 词库连接必须存在且保持只读；导入脚本负责写入，API 不得修改词库。
- 学习阶段支持小学（`elementary`，14 册：`pep-primary-*` 8 册 + `pep-2024-*` 6 册）与高中（`high`，7 册 `pep-2019-*`）；`VOCABULARY_TEXTBOOK_ID` 仅作为新用户默认教材，用户可在本阶段内通过 `PATCH /api/learning/textbooks/current` 切换。学习会话按用户当前教材取词，不跨册、不跨阶段混合。
- 学习库与词库是两个独立的 SQLite 连接，**不可跨库 SQL JOIN**；取词逻辑在 JS 层过滤，先从词库预加载映射再在学习库查询历史。
- 埋点 `track()` 必须 try/catch 吞错，不得阻塞主业务流程；管理看板 `/api/admin/stats` 必须校验 `x-admin-token` header。
- SEO 构建脚本依赖 `npm run build` 产出的 `dist/index.html` 作为模板；词库不存在或为空时脚本退出码 1。
- 所有跨源浏览器请求都必须保持 CORS credentials 配置和 HTTP-only 会话契约。
- 音频服务只允许解析到配置的 `audioRoot` 下、支持 `.mp3/.ogg/.wav` 的文件；路径越界、缺失或格式不支持必须失败。
- 网络图片清单只能引用 `frontend/public/images/network` 内已存在的 `.jpg/.png/.webp` 文件；服务端忽略任何无效路径、空文件或损坏的清单，继续返回 SVG 回退。
- 新增模块、数据库表或配置项时，必须同时更新本条目和索引，并补充对应测试。

## Sources

- [`server/src/app.module.ts`](../../../server/src/app.module.ts)
- [`server/src/configure-app.ts`](../../../server/src/configure-app.ts)
- [`server/src/database/database.service.ts`](../../../server/src/database/database.service.ts)
- [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)
- [`server/src/analytics/analytics.service.ts`](../../../server/src/analytics/analytics.service.ts)
- [`server/src/public/public.service.ts`](../../../server/src/public/public.service.ts)
- [`scripts/generate-seo-pages.mjs`](../../../scripts/generate-seo-pages.mjs)
- [`server/src/audio/audio.service.ts`](../../../server/src/audio/audio.service.ts)
- 返回索引：[`../index.md`](../index.md)
