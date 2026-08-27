# 项目协作与知识库规则

本文件是 `gaozhong_english` 的协作入口，规定实现约束、知识库位置和后续迭代的同步方式。

## 项目概览

- 这是一个位于 `frontend/` 的 React/Vite 前端 + `server/` 的 NestJS 后端组成的高中英语单词学习 MVP；学习卡**不展示图片**，改为聚焦词头、音标、构词拆解与中文助记（`word_morphology`/`word_mnemonics` 表，人工种子 `reviewed`、自动拆分 `pending`，见 `scripts/enrich_memory_aids.py`）。图片数据管线仍保留：按词条缓存的网络实拍图按 Wikimedia Commons、Bing 图片搜索多候选择优，LoremFlickr 仅作低优先级兜底，全部失败时回退到按词条 ID 生成的 SVG；图片来源、作者、许可和审核状态由 `data/word-image-manifest.json` 记录，其中全部七册 1875 个代表词（见 `data/semantic-image-samples.json`）使用人工维护的语义检索短语；学习服务会按清单 mtime 热更新图片映射。
- 后端统一使用 `/api` 前缀；学习数据写入 `db/learning_app.sqlite`，词库以只读方式读取 `db/pep_senior_high_english.sqlite`；**两个库不可跨库 SQL JOIN**，取词逻辑在 JS 层过滤。
- 学习阶段支持小学（`elementary`）、初中（`middle`）与高中（`high`）：小学含两套教材——旧版 PEP 三年级起点 8 册（`pep-primary-3a`…`pep-primary-6b`，源自 kajweb/dict 有道词书，846 词条、单一"全册单词"单元，见 `scripts/import_pep_primary_vocabulary.py`）与 2024 修订版（2022 课标）6 册（`pep-2024-3a`…`pep-2024-6a`，源自 21cnjy 词表，697 词条、按真实 Unit 划分，见 `scripts/import_pep_2024_vocabulary.py`；五下/六下尚未出版）；初中为 2024 修订版 6 册（`pep-2024-7a`…`pep-2024-9b`，源自 21cnjy 词表，2198 词条，见 `scripts/import_pep_2024_middle_vocabulary.py`）；高中为 7 册（必修一至三 b1/b2/b3、选必一至四 x1/x2/x3/x4）。`SUPPORTED_STAGES` 见 `server/src/learning/textbooks.ts`（`['elementary', 'middle', 'high']`），服务端按用户阶段过滤教材（`textbookStage()`，`pep-primary-*` 与 `pep-2024-3a`..`pep-2024-6a` 属 elementary，`pep-2024-7a`..`pep-2024-9b` 属 middle，`pep-2019-*` 属 high）。新用户默认 `pep-2019-b1`（`VOCABULARY_TEXTBOOK_ID`），可在学习首页或 Onboarding 选册页切换。
- 词条富化分四类：例句（Tatoeba，`word_examples`/`word_form_examples`，全库快照 `data/raw/pep-tatoeba-examples.json`）、构词/助记（`word_morphology`/`word_mnemonics`，`scripts/enrich_memory_aids.py`）、词形（`form_enrichments`，lemminflect 复用 + 2024 规则引擎 `scripts/enrich_pep_2024.py`（小学）与 `scripts/enrich_pep_2024_middle.py`（初中，扩展不规则动词/名词/形容词表），规则生成行 `generated_pending`）、近义词辨析（`word_synonyms` 表，小学 48 对 + 初中 97 对，`pending` 待教师复核）；服务端词条 payload 含 `synonyms` 字段，前端学习卡有"近义词辨析"区块。初中富化 source id：`source-form-rules-2024-middle` / `source-synonyms-curated-2024-middle`。
- 当前产品流程：注册/登录 → Onboarding（阶段选择 → 按阶段选册）→ 学习首页（本阶段教材进度/streak）→ 学习会话（按用户当前教材取词，最多 35 词/会话）→ 记录学习结果。
- 埋点分析：`events` 表记录 8 类事件（register/login/stage_selected/session_start/word_recorded/self_test_toggled/feedback_submitted/textbook_selected），`track()` 吞错不阻塞主流程；管理看板 `GET /api/admin/stats` 通过 `x-admin-token` header 校验（`ADMIN_TOKEN` 环境变量）。
- SEO：公开接口 `/api/landing`、`/api/words`、`/api/words/:id` 供 SPA 渲染；`npm run build:seo`（`scripts/generate-seo-pages.mjs`）构建期生成词条静态页 + `sitemap.xml` + `robots.txt` 到 `dist/`。
- 学习卡默认直接展示构词拆解、助记、释义、例句和词形变化；可选的"自测模式"先隐藏释义/例句、以构词分割为线索，揭示后恢复全部内容；上一个/下一个导航固定在页面底部。权威组件说明见 [`docs/knowledge/components/learning-word-card.md`](docs/knowledge/components/learning-word-card.md)。

## 知识库

知识库根目录是 [`docs/knowledge`](docs/knowledge)，入口索引是 [`docs/knowledge/index.md`](docs/knowledge/index.md)。按领域拆分的条目如下：

- 架构：[`architecture/system-overview.md`](docs/knowledge/architecture/system-overview.md)
- 业务规则：[`business/authentication-and-learning.md`](docs/knowledge/business/authentication-and-learning.md)
- 学习卡组件：[`components/learning-word-card.md`](docs/knowledge/components/learning-word-card.md)
- 对外 API：[`public/api-contract.md`](docs/knowledge/public/api-contract.md)
- 词库与数据管线：[`data/vocabulary-pipeline.md`](docs/knowledge/data/vocabulary-pipeline.md)
- 本地运维：[`operations/local-development.md`](docs/knowledge/operations/local-development.md)

知识条目必须使用标准相对 Markdown 链接；需要快速跳转时可以使用 `[[entry-name]]` 风格，但不能替代可解析的相对链接。每个条目都必须在标题后立即给出一句话摘要，并保留 `## Architecture`、`## API`、`## Usage`、`## Constraints` 四个稳定章节、源码引用和返回索引的链接。

## 持续更新规则

以下变化必须在同一迭代中更新对应知识条目和索引链接（如条目边界变化）：

- 模块、数据流、数据库表、配置项、部署拓扑、工具类或命令变化：更新架构/运维条目。
- 登录、权限、学习阶段、调度、记录状态或错误语义变化：更新业务条目和 API 条目。
- React 页面、学习卡字段、交互、响应式行为或可访问性约束变化：更新组件条目。
- 路由、请求体、响应体、认证方式或错误码变化：更新 API 条目。
- 外部服务、来源、SDK、脚本集成或许可证状态变化：更新数据/架构条目，并记录新的 provenance；词卡网络图片必须在清单中保留来源页、作者、原图地址、许可和审核状态。
- 词库 schema、外部来源、例句/音频/词形生成、审核状态或导入命令变化：更新数据条目。
- 逐词插图生成脚本、资源覆盖率或图片路径契约变化：更新数据、组件和运维条目。
- 开发命令、环境变量、数据库检查或测试流程变化：更新运维条目。

一条事实只保留一个权威描述，其他条目通过链接引用它；不要在多个文件复制会漂移的规则。源码引用使用仓库内相对路径，涉及外部数据时同时写明来源、许可证状态和审核状态。`docs/robots.txt` 当前不存在，因此本轮不创建或更新公开文档导出规则；将来新增该文件后，公开文档变更必须同步检查它。

## 验证要求

文档改动后至少检查所有相对链接目标存在，并运行与改动风险匹配的检查。代码改动仍应按需要运行：

```bash
npm run lint
npm run typecheck
npm test
npm run test:server
npm run db:test
npm run db:check
```

数据管线和本地启动命令以 [`docs/knowledge/operations/local-development.md`](docs/knowledge/operations/local-development.md) 为准。不要把数据库、浏览器会话、验证码、令牌或未审核外部素材写入知识库。

## 测试账号
```markdown
| 账号 | 密码 | 环境 | 年级 |
| --- | --- | --- | --- |
| yangyang@tifen.com | Yangyang945 | 生产 | 小学 |
| lid@fxiaoke.com | Daxiang0809 | 生产 | 高中 |
| testxx1@tifen.com | My123456 | 测试 | 小学 |
| lid@fxiaoke.com | Daxiang0809 | 测试 | 高中 |  
```
