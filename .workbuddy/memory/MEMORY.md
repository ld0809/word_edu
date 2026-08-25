# 项目知识记忆 (gaozhong_english)

## 技术栈
- 前端：React 19 + Vite 8 + Ant Design 6 + TypeScript（目录 frontend/）
- 后端：NestJS 11 + better-sqlite3（目录 server/）
- 双 SQLite：词库只读（db/pep_senior_high_english.sqlite）+ 学习库可写（db/learning_app.sqlite）
- 品牌色 #237a57，Inter/Georgia 字体

## 关键架构约束
- **双 SQLite 不可跨库 JOIN** — 必须在 JS 层过滤（wordTextbookIndex 方法预加载映射）
- 学习调度：1/3/7/14/30 天间隔重复，SESSION_WORD_LIMIT=35/REVIEW=30/NEW=10
- 教材：数据库共 21 册（小学 14 册 = 旧版 8 册 pep-primary-3a..6b 含 846 词 + 2024 修订版 6 册 pep-2024-3a..6a 含 697 词；高中 7 册 pep-2019-b1..x4 含 2612 词）。**用户可见 15 册**：旧版 6 册（pep-primary-3a/3b/4a/4b/5a/6a，对应年级已有 2024 修订版）已从学习选册/Onboarding/landing/词库索引统一隐藏，词条数据与静态页完全保留；pep-primary-5b/6b 保留至 2027 春新版五下/六下出版。隐藏清单见 `DEPRECATED_TEXTBOOKS`（textbooks.ts），`replaceDeprecatedTextbook()` 用于已选旧版用户自动迁移。
- 学习阶段：SUPPORTED_STAGES=['elementary','high']（middle 拒绝）；服务端 textbookStage() 按用户阶段过滤教材，跨阶段选册返回 TEXTBOOK_NOT_FOUND
- 埋点：events 表 + 8 类事件，track() try/catch 吞错不阻塞主流程
- 管理接口鉴权：x-admin-token header vs ADMIN_TOKEN 环境变量
- SEO：构建期预渲染静态词条页（scripts/generate-seo-pages.mjs）+ sitemap.xml + robots.txt
- 小学词库：kajweb/dict 有道词书源（source-kajweb-dict-pep-primary，全 pending）；导入脚本 import_pep_primary_vocabulary.py，词性 = curated/syno/短语规则三层解析；live 库 sources 表 INSERT 必须显式列名（列序与 fresh schema 不同）
- 已知遗留：test_pep_enrichment.py 2 个测试失败系 HEAD 既有问题（词形富化保留决策），非新引入
- 近义词辨析：word_synonyms 表（UNIQUE(entry_id, synonym, source_id)），服务端 payload synonyms（try/catch 容错同 formExamples）；2024 册 103 行/96 词条（source-synonyms-curated-2024）
- Tatoeba 管线坑：capture 脚本 previous_snapshot=None 的 genexp 崩溃已修（守卫先于迭代器求值）；重抓用 --resume-errors 增量模式；快照 sha 变更须同步 SOURCE-MANIFEST.json
- 文本词表（Python 字符串）内层引号用中文 “ ”，避免 SyntaxError

## 小学词库扩充完成（2026-08-22）
- 8 册 846 词条入库 + Edge TTS 全覆盖（managed venv ~/.workbuddy/binaries/python/envs/default，edge-tts 7.2.8）
- db:check 全库通过；lint/typecheck/前端 38/服务端 34 测试全过
- 未做图片采集（用户明确要求）
- 小学词 Tatoeba 例句已于 2024 词库会话顺带补齐（import 3450 例句全库覆盖 83.03%）

## 2024 新版词库导入与富化完成（2026-08-22）
- 6 册 pep-2024-3a…6a 共 697 词条 + Edge TTS 全覆盖；enrich_pep_2024.py 五类富化
- 最终覆盖：例句 669/697（96%）、词形 1170 行、同义词 103 行/96 词条、构词 28、助记 111（多单词素词属预期）
- 备份：db/pep_senior_high_english.sqlite.bak-2024enrich、data/raw/pep-tatoeba-examples.json.bak-20260822
- 全库基线：21 册 / 4155 词条；db:check failures: []
- 隐藏旧版映射 `DEPRECATED_TEXTBOOKS`（textbooks.ts）：旧版有 2024 替换则从入口过滤、`replaceDeprecatedTextbook()` 自动迁移用户；5b/6b 保留至 2027 春新版出版
- `textbookGradeGroup()` 返回三年级/四年级/五年级/六年级/高中，landing 与后续 UI 分组的事实来源；前端 PublicTextbookSummary 同步含 gradeGroupId/gradeGroupLabel
- **2024 新版仅 6 册的原因**：新教材按教育部计划逐年替换（2024 秋三上起 → 2026 秋五六年级全面启用），五下、六下尚未出版，预计 2027 年春季学期上市；届时补齐流程 = 采集词表 → pep_2024_book_config.py 加两册 → import_pep_2024_vocabulary.py → Edge TTS → enrich_pep_2024.py（管线现成）。过渡期五下/六下学生仍用旧版 pep-primary-5b/6b（库中已有）

## 小学例句双通道 + 同义词扩充（2026-08-23）
- 小学 8 册例句升级为 A（LLM仿写）/B（考试真题）双通道，复用 sources.provider 字段（'Tatoeba'|'LLM'|'Exam'），未加列
- sentence_id 偏移段：真题 950000000+、LLM 960000000+，避开 Tatoeba 7 位数 ID；source id：source-exam-sentences-primary-2026 / source-llm-simulated-primary-2026 / source-synonyms-primary-2026
- 真题源：hf-mirror.com 下载 dry-melon/Chinese-middle-school-English-exam-questions（CC BY 4.0），huggingface.co 直连被墙
- 例句展示顺序（学习接口与 SEO 静态页一致）：LLM → Exam → Tatoeba；前端 WordStudyCard 按 provider 分组渲染，LLM 来源无外链
- 脚本：extract_exam_sentences.py（断句+回填+词形匹配）→ exam-sentences.json；import_primary_enrichment.py（幂等，--dry-run 可预览，自动备份）
- 坑：executemany 元组比 SQL 占位符多一个值会报 ProgrammingError；既有同义词复制须按 (entry_id, synonym) 跨 source 去重，否则学习接口重复展示

## 高中例句双通道 + 同义词全量富化（2026-08-23）
- 高中 7 册 2612 词条例句覆盖 100%：LLM 2612 行（2606 lemma 全量）+ Exam 1869 行（973 词条，每 lemma≤3）+ Tatoeba 1984 行；同义词 262 行/224 词条（128 组新词对双向 + 6 既有复制）
- 真题源：RainPPR/gaokao-dataset（2010-2024，无 LICENSE 文件 → sources 记 unknown/pending）；extract_gaokao_sentences.py；翻译 1168 去重句全回填
- source id：source-{llm-simulated,exam-sentences,synonyms}-high-2026；sentence_id 段 Exam 950100000+ / LLM 960100000+（避开小学段）
- 导入脚本：import_high_school_enrichment.py（幂等/自动备份/lemma 大小写不敏感匹配）
- **坑：word_examples.license NOT NULL + INSERT OR IGNORE = 静默吞行**（首跑 Exam 1869 行全被忽略、脚本却报成功）；license 传非空值，并用 conn.total_changes 差值报告真实插入数
- 同义词仅学习接口返回（pending 一并展示），public words API 按设计不含——与小学一致；public API 例句顺序 LLM→Exam→Tatoeba
- 部署：release 20260823T061749Z，DB sha256 校验一致；备份 db/…sqlite.bak-high-enrich-20260823-141555

## 高中 b1~b3 AI 助记图生成 + WebP 优化（2026-08-25）
- 2026-08-24 automation 接力 8 批共 ~1000 张 + 手动补 ~7 张特殊 slug，全部 1173 张入库（pn-2019-b1 366 + b2 364 + b3 443 + b1-welcome 53…实际为 b1 全部 + b2 + b3）；1 张缺失 b3 make-up 通过 `sharedWordImageKey` 共享 b1 同词图，覆盖 1174/1174
- 流水线：ImageGen 单张 → generated-images/ → `manage_ai_word_images.py rename` 按 prompt slug 落盘 <wordId>.png；命中失败手动兜底（如 at-first-hand 括号、Inner Mongolia Autonomous Region 截断、the-phantom-of-the-opera 改 prompt 第三次成功）
- 坑：腾讯云 ImageGen 队列上限 250，每批 10 张并行的 100 张任务随机失败 5-7 张，立即重试可恢复无需等待；Python print 100 项输出若未指定 head 可能被显示截断，下次要核对 count 对账
- **线上格式优化（重要）**：原 1024×1024 PNG 平均 1.08MB，1.2GB 总大小 → 改用 512×512 WebP q=82 (sharp/libwebp) 平均 17KB，总 20.9MB，**缩减 98.3%**；学习卡 CSS max 360×260 显示，2×512=1024 retina 充分覆盖
- 工具链：managed node 22 + `~/.workbuddy/binaries/node/workspace/node_modules/sharp`；Pillow/ffmpeg libwebp 不可用时 fallback；转换脚本 `scripts/optimize_ai_word_images.cjs`（默认非破坏性，仅当 `--move-originals` 才把 PNG 移到 `data/ai-words-png-original/`，该目录已 gitignore）
- 兼容性：所有现代浏览器（iOS Safari 14+ / Chrome / Firefox / Edge）原生支持 WebP；display 路径上无旧浏览器兼容诉求，无需 PNG 兜底
- 服务端 `loadAiWordImageUrls` 已支持 {png,jpg,webp} 三种扩展 + sharedWordImageKey 共享键；目录只剩 WebP 时全量命中 .webp
- 部署：commit 1ce3a1c（manifest + 高中富化）+ 55ab9eb（WebP 资产 + 优化脚本）

## 小学 8 册 AI 助记图生成 + WebP 优化（2026-08-25）
- 复用高中管线：ImageGen → generated-images/ → `manage_ai_word_images.py rename` → `optimize_ai_word_images.cjs --move-originals`
- 范围：可见 8 册（2024 版 6 册 pep-2024-3a..6a + 旧版 5b/6b）= 861 unique slug；隐藏旧版 6 册独有 224 词不生成（用户不可见）
- WORD_UNIT_PREFIX_PATTERN 两处（`manage_ai_word_images.py:30` + `word-image-manifest.ts:81`）扩展加 `wordlist`，否则旧版小学 `pep-primary-5b-wordlist-xxx` 跨册无法去重共享
- 关键坑：**generated-images/ 78 个高中遗留文件污染**，rename 的截断兜底逻辑把 `Cantonese→can`/`Atlantic→at`/`Mexico→me` 等错误匹配到小学词，15 个小学词被错图覆盖。修复：清空 generated-images 旧文件 + 删 15 个错图 + 删 plan 重建 + 重跑 rename
- 关键坑：**"the Red Army" 政治敏感词被 ImageGen 内容过滤**（5xx），改用中性 "historical journey" prompt 生成后手动 cp 为 `pep-2024-6a-unit-1-the-red-army.png` 并改 plan.done=true
- 加速：automation `automation-1787646364734` FREQ=HOURLY 10张/批×10轮/小时，创建后立即运行 ~1 小时完成 780+ 张，效率远超手动逐批
- 最终：825 张新图入库，WebP 512×512 q=82 转换 1082.9MB → 28.4MB（缩减 97.4%），1998 WebP 全在 ai-words/（1173 高中 + 825 小学）
- 验证：lint OK / typecheck OK / typecheck:server OK / test 38+38 全过 / slug 覆盖率 861/861 100%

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
