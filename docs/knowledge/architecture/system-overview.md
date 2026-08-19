# 系统架构总览
系统由 React/Vite 浏览器客户端、NestJS HTTP API、一个可写学习 SQLite 和一个只读词库 SQLite 组成。

## Architecture

```text
浏览器 (frontend/src) -> /api NestJS (server/src) -> learning_app.sqlite
                                      \-> pep_senior_high_english.sqlite (只读，含 word_morphology/word_mnemonics 记忆辅助表)
                                      \-> data/audio (受路径校验的音频文件)
                                      \-> data/word-image-manifest.json -> frontend/public/images/network
```

- 前端独立目录是 `frontend/`；入口是 [`frontend/src/main.tsx`](../../../frontend/src/main.tsx)，页面路由和认证上下文位于 [`frontend/src/App.tsx`](../../../frontend/src/App.tsx) 与 [`frontend/src/auth/AuthContext.tsx`](../../../frontend/src/auth/AuthContext.tsx)。
- 学习卡当前**不展示图片**；图片数据管线仍保留——学习服务通过 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts) 按清单 mtime 验证并读取网络图片清单，优先解析 `images/network` 中的缓存实拍图，无有效记录时回退按词条 ID 生成的 SVG，`imageUrl/imageAlt` 随会话返回。图片采集和来源追溯的权威说明见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)。
- 构词拆解（`word_morphology`）与中文助记（`word_mnemonics`）由 [`scripts/enrich_memory_aids.py`](../../../scripts/enrich_memory_aids.py) 写入词库，学习服务随会话返回 `morphology`/`mnemonic`（缺失或旧库返回 `null`），词卡在释义前展示，自测模式下以构词分割作为回忆线索。
- NestJS 在 [`server/src/app.module.ts`](../../../server/src/app.module.ts) 注册 `auth`、`users`、`learning`、`audio` 和 `database` 能力；[`server/src/configure-app.ts`](../../../server/src/configure-app.ts) 设置 `/api` 前缀、Cookie 解析、CORS、校验管道和可信代理。
- [`server/src/database/database.service.ts`](../../../server/src/database/database.service.ts) 为学习库启用 WAL、忙等待和外键，为词库启用只读/查询模式；学习库启动时执行幂等迁移。
- API 默认监听 `3001`，Vite 默认监听 `5173`；前端通过 `credentials: include` 携带会话 Cookie。

## API

HTTP 路由按模块暴露：认证 `/api/auth/*`、用户阶段 `/api/users/me/stage`、学习 `/api/learning/*`、音频 `/api/audio/:wordId`。字段和错误码以 [`../public/api-contract.md`](../public/api-contract.md) 为准。

## Usage

- 本地联合启动：`npm run dev:all`。
- 分别启动：`npm run dev:server` 和 `npm run dev`。
- 全量构建：`npm run build:all`。
- 修改默认数据库路径、词库教材范围或音频根目录时使用 [`server/src/app-options.ts`](../../../server/src/app-options.ts) 支持的 `LEARNING_DB_PATH`、`VOCABULARY_DB_PATH`、`VOCABULARY_TEXTBOOK_ID`、`AUDIO_ROOT`；前端来源由 `FRONTEND_ORIGIN` 控制。

## Constraints

- 词库连接必须存在且保持只读；导入脚本负责写入，API 不得修改词库。
- 学习会话只从 `VOCABULARY_TEXTBOOK_ID`（默认 `pep-2019-b1`）对应教材取词，多册库中其余教材的词不进入会话；这是保持现状的兼容护栏，选册功能由后续版本放开。
- 所有跨源浏览器请求都必须保持 CORS credentials 配置和 HTTP-only 会话契约。
- 音频服务只允许解析到配置的 `audioRoot` 下、支持 `.mp3/.ogg/.wav` 的文件；路径越界、缺失或格式不支持必须失败。
- 网络图片清单只能引用 `frontend/public/images/network` 内已存在的 `.jpg/.png/.webp` 文件；服务端忽略任何无效路径、空文件或损坏的清单，继续返回 SVG 回退。
- 新增模块、数据库表或配置项时，必须同时更新本条目和索引，并补充对应测试。

## Sources

- [`server/src/app.module.ts`](../../../server/src/app.module.ts)
- [`server/src/configure-app.ts`](../../../server/src/configure-app.ts)
- [`server/src/database/database.service.ts`](../../../server/src/database/database.service.ts)
- [`server/src/audio/audio.service.ts`](../../../server/src/audio/audio.service.ts)
- 返回索引：[`../index.md`](../index.md)
