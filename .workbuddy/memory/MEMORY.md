# 项目知识记忆 (gaozhong_english)

## 技术栈
- 前端：React 19 + Vite 8 + Ant Design 6 + TypeScript（目录 frontend/）
- 后端：NestJS 11 + better-sqlite3（目录 server/）
- 双 SQLite：词库只读（db/pep_senior_high_english.sqlite）+ 学习库可写（db/learning_app.sqlite）
- 品牌色 #237a57，Inter/Georgia 字体

## 关键架构约束
- **双 SQLite 不可跨库 JOIN** — 必须在 JS 层过滤（wordTextbookIndex 方法预加载映射）
- 学习调度：1/3/7/14/30 天间隔重复，SESSION_WORD_LIMIT=35/REVIEW=30/NEW=10
- 7 册教材：b1/b2/b3/x1/x2/x3/x4，共 2,612 词
- 埋点：events 表 + 8 类事件，track() try/catch 吞错不阻塞主流程
- 管理接口鉴权：x-admin-token header vs ADMIN_TOKEN 环境变量
- SEO：构建期预渲染静态词条页（scripts/generate-seo-pages.mjs）+ sitemap.xml + robots.txt

## Month 1 开发完成（2026-08-22）
- §3.1 七册教材开放：后端选册 API + 前端学习首页 7 册进度卡
- §3.2 埋点看板：events 表 + 8 类事件 + 管理看板页
- §3.3 SEO 着陆页：LandingPage + WordsIndexPage + WordDetailPage + 静态预渲染
- §3.5 新用户 Onboarding：StageSelection → BookOnboarding 三步引导
- 知识库 7 份文档 + CLAUDE.md + .env.example 全部同步更新
- 全量验证通过：lint/typecheck/typecheck:server/test(38)/test:server(33)/db:check

## 验证命令
- `npm run lint` / `npm run typecheck` / `npm run typecheck:server`
- `npm test` / `npm run test:server` / `npm run db:check`
- `npm run build` / `npm run build:seo` / `npm run build:all`
