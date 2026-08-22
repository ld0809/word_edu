# 项目知识记忆 (gaozhong_english)

## 技术栈
- 前端：React 19 + Vite 8 + Ant Design 6 + TypeScript（目录 frontend/）
- 后端：NestJS 11 + better-sqlite3（目录 server/）
- 双 SQLite：词库只读（db/pep_senior_high_english.sqlite）+ 学习库可写（db/learning_app.sqlite）
- 品牌色 #237a57，Inter/Georgia 字体

## 关键架构约束
- **双 SQLite 不可跨库 JOIN** — 必须在 JS 层过滤（wordTextbookIndex 方法预加载映射）
- 学习调度：1/3/7/14/30 天间隔重复，SESSION_WORD_LIMIT=35/REVIEW=30/NEW=10
- 15 册教材：小学 8 册 pep-primary-3a…6b（846 词，单一"全册单词"单元）+ 高中 7 册 b1/b2/b3/x1/x2/x3/x4（2,612 词）
- 学习阶段：SUPPORTED_STAGES=['elementary','high']（middle 拒绝）；服务端 textbookStage() 按用户阶段过滤教材，跨阶段选册返回 TEXTBOOK_NOT_FOUND
- 埋点：events 表 + 8 类事件，track() try/catch 吞错不阻塞主流程
- 管理接口鉴权：x-admin-token header vs ADMIN_TOKEN 环境变量
- SEO：构建期预渲染静态词条页（scripts/generate-seo-pages.mjs）+ sitemap.xml + robots.txt
- 小学词库：kajweb/dict 有道词书源（source-kajweb-dict-pep-primary，全 pending）；导入脚本 import_pep_primary_vocabulary.py，词性 = curated/syno/短语规则三层解析；live 库 sources 表 INSERT 必须显式列名（列序与 fresh schema 不同）
- 已知遗留：test_pep_enrichment.py 2 个测试失败系 HEAD 既有问题（词形富化保留决策），非新引入

## 小学词库扩充完成（2026-08-22）
- 8 册 846 词条入库 + Edge TTS 全覆盖（managed venv ~/.workbuddy/binaries/python/envs/default，edge-tts 7.2.8）
- db:check 全库通过（15 册/3458 词条/3482 音频）；lint/typecheck/前端 38/服务端 33 测试全过
- 未做图片采集（用户明确要求）；小学词未跑 Tatoeba 例句与 memory aids 富化（如需，enrich 脚本会顺带覆盖小学词）

## Month 1 开发完成（2026-08-22）
- §3.1 七册教材开放：后端选册 API + 前端学习首页 7 册进度卡
- §3.2 埋点看板：events 表 + 8 类事件 + 管理看板页
- §3.3 SEO 着陆页：LandingPage + WordsIndexPage + WordDetailPage + 静态预渲染
- §3.5 新用户 Onboarding：StageSelection → BookOnboarding 三步引导
- 知识库 7 份文档 + CLAUDE.md + .env.example 全部同步更新
- 全量验证通过：lint/typecheck/typecheck:server/test(38)/test:server(33)/db:check

## 生产部署（118.89.115.242，word.vipke888.com）
- 部署：`./scripts/deploy-release.sh`（rsync --link-dest 上一版 release 增量传输，日常部署约 1 分钟；首次/无上一版时全量约 22 分钟）
- 生产 .env 在 /opt/word_edu/configs_backup/.env，已含 ADMIN_TOKEN（管理看板令牌）
- nginx sites-available/word_edu 的 try_files 为 `$uri $uri/ /index.html`（支持 /words/<id>/ 目录索引静态页）
- 服务端 build:seo 从 .env 解析 VOCABULARY_DB_PATH（词库在 /opt/word_edu/db/）
- 词条静态页无斜杠 URL 会 301 到带斜杠（nginx 目录重定向），canonical 指向无斜杠版本
- release 构建后视为只读，跨 release 硬链接共享 inode 是安全的（link-dest 增量依赖此约定）

## 验证命令
- `npm run lint` / `npm run typecheck` / `npm run typecheck:server`
- `npm test` / `npm run test:server` / `npm run db:check`
- `npm run build` / `npm run build:seo` / `npm run build:all`
