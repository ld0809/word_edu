# 项目知识记忆 (gaozhong_english)

## 技术栈
- 前端：React 19 + Vite 8 + Ant Design 6 + TypeScript（目录 `frontend/`）
- 后端：NestJS 11 + better-sqlite3（目录 `server/`）
- 双 SQLite：词库只读 `db/pep_senior_high_english.sqlite` + 学习库可写 `db/learning_app.sqlite`
- 品牌色 `#237a57`，字体 Inter/Georgia

## 全库基线
- 共 27 册 / 6353 词条（去重后 lemma 约 3616）
  - 小学 14 册：旧版 pep-primary-3a..6b（846 词）+ 2024 修订版 pep-2024-3a..6a（697 词）
  - 初中 6 册：pep-2024-7a..9b（2198 词）
  - 高中 7 册：pep-2019-b1..x4（2612 词）
- 用户可见 21 册：旧版 pep-primary-3a..6a 已隐藏（有 2024 替代），pep-primary-5b/6b 保留至 2027 春新版出版
- 隐藏清单：`DEPRECATED_TEXTBOOKS`（`textbooks.ts`）；`replaceDeprecatedTextbook()` 自动迁移已选旧版用户

## 关键架构约束
- **双 SQLite 不可跨库 JOIN** — 必须在 JS 层过滤（`wordTextbookIndex` 预加载映射）
- 学习阶段：`SUPPORTED_STAGES=['elementary','middle','high']`；`textbookStage()` 按阶段过滤，跨阶段选册返回 `TEXTBOOK_NOT_FOUND`
- 学习调度：1/3/7/14/30 天间隔重复；`SESSION_WORD_LIMIT=35`（复习 30 / 新词 10）
- 埋点：`events` 表 8 类事件，`track()` try/catch 吞错不阻塞主流程
- 管理接口鉴权：`x-admin-token` header vs `ADMIN_TOKEN` 环境变量
- SEO：构建期预渲染静态词条页（`scripts/generate-seo-pages.mjs`）+ `sitemap.xml` + `robots.txt`

## AI 助记图管线
- 目录：`frontend/public/images/ai-words/<wordId>.webp`（512×512 WebP q=82）
- 工具链：ImageGen 1024×1024 PNG → `generated-images/` → `manage_ai_word_images.py rename` → `optimize_ai_word_images.cjs --move-originals`
- 共享键：`sharedWordImageKey` 用于跨册同词复用
- 服务端 `loadAiWordImageUrls` 支持 `{png,jpg,webp}` 三种扩展
- 小学 825 张 + 高中 1173 张已完成；初中自动化推进中（`automation-1787712924838`，每批 10 张，FREQ=HOURLY）

## 富化与例句
- 例句三来源（按展示顺序）：LLM 仿写 → 考试真题 → Tatoeba；`sources.provider` 字段区分
- sentence_id 分段：小学真题 `950000000+`、小学 LLM `960000000+`；高中真题 `950100000+`、高中 LLM `960100000+`
- 同义词：`word_synonyms` 表，`UNIQUE(entry_id, synonym, source_id)`；仅学习接口返回，public API 不含
- 小学/高中例句双通道已上线；初中词库富化完成（例句 38% 覆盖、词形 64%、同义词 97 对）

## 常见坑
- `word_examples.license NOT NULL` + `INSERT OR IGNORE` 会静默吞行，必须传非空值并用 `conn.total_changes` 核对
- `executemany` 元组长度必须严格匹配 SQL 占位符
- Python 文本词表内层引号用中文 “ ” 避免 `SyntaxError`
- 腾讯云 ImageGen 队列上限 250，大批量并行会随机失败，立即重试即可

## 部署与验证
- 生产：`./scripts/deploy-release.sh`（rsync `--link-dest` 增量传输，日常约 1 分钟）
- nginx `try_files`：`$uri $uri/ /index.html`；词条静态页无斜杠 301 到带斜杠
- 验证命令：`npm run lint` / `npm run typecheck` / `npm run typecheck:server` / `npm test` / `npm run test:server` / `npm run db:check` / `npm run build:all`
