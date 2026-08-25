# Overview: 3 个月商业运营计划

## 任务
对 gaozhong_english 高中英语单词学习项目进行全面 Review，制定可落地的未来 3 个月商业运营计划。

## 完成内容
1. **全面 Review 项目现状**：读取了 CLAUDE.md、架构文档、业务规则、数据管线、API 契约、部署文档、组件文档、stories、数据库报告，覆盖技术底座、内容资产、功能现状、关键差距
2. **制定 3 个月运营计划**：从产品、内容、增长、商业化、运维 5 个维度，分月制定可落地方案
3. **生成可视化路线图**：三个月里程碑总览
4. **微信生态切入分析**：确认切入（补提醒通道错配 + 投放落地断裂两处硬伤），优先级 = 公众号 → 小程序 → 朋友圈
5. **微信生态方案落地**：修订运营计划文档（附录 C 微信生态专章 + 3 处正文修订 + 风险/预算更新）；生成公众号冷启动内容日历（8 周 16 篇）与小程序 MVP 功能清单（5 页面 + 订阅消息 + 排期）

## 关键发现
- **内容资产丰富但利用率低**：7 册 2,612 词已入库，但仅必修一（366 词）对用户开放
- **构词拆解覆盖率仅 19.3%**：505/2612 词有构词拆解，其中仅 32 词人工 reviewed
- **零埋点零数据**：无事件追踪、无管理看板，运营盲飞
- **零 SEO 入口**：纯 SPA，搜索引擎无法索引
- **生产已上线**：word.vipke888.com 运行中，部署/回滚/同步脚本完整
- **提醒通道错配**：高中生不查邮件，M2 提醒计划（邮件/PWA）需切换为微信订阅消息
- **投放落地断裂**：M3 朋友圈广告需落地小程序（微信内闭环），而非 Web

## 3 个月核心策略
- **M1**：开放 7 册 + 埋点看板 + SEO 着陆页 + 构词覆盖率达 40% + 公众号注册 → 500 注册
- **M2**：留存机制（打卡/成就/订阅消息提醒）+ 内容营销 + 公众号运营 + 小程序立项开发 → 3,000 注册 / WAU 800
- **M3**：会员体系上线（¥19/月，小程序内微信支付）+ 小程序上线 + 增长投放（落地小程序）+ 教师入口 → 10,000 注册 / 200 付费 / ¥6,000 月收入

## Month 1 开发完成（2026-08-22）

### 实现内容（运营计划 §3.1/§3.2/§3.3/§3.5）
1. **七册教材开放**（§3.1）：后端选册 API + 前端学习首页 7 册进度卡 + 切册功能
2. **埋点看板**（§3.2）：events 表 + 8 类事件（register/login/session_start/word_recorded/feedback_submitted/stage_selected/self_test_toggled）+ 管理看板页（KPI/漏斗/留存/教材分布）
3. **SEO 着陆页**（§3.3）：LandingPage + 词库索引页 + 词条详情页 + 构建期预渲染 2,612 静态页 + sitemap.xml + robots.txt
4. **新用户 Onboarding**（§3.5）：阶段选择 → 选册引导 → 首次完成庆祝三步流程

### 代码变更
- 30 个修改文件 + 13 个新增文件
- 新增前端页面 7 个、后端模块 2 个（analytics/public）、SEO 构建脚本 1 个
- 知识库 7 份文档 + CLAUDE.md + .env.example 全部同步更新

### 验证结果
- lint / typecheck / typecheck:server — 全部通过
- 前端测试 38 个 / 服务端测试 33 个 — 全部通过
- db:check — 通过
- SEO 构建 — 2,612 静态页生成成功

## 交付文件
- `artifacts/3-month-business-operations-plan.md` — 完整运营计划文档（含附录 C 微信生态专章）
- `artifacts/wechat-ecosystem/official-account-content-calendar.md` — 公众号冷启动内容日历（8 周）
- `artifacts/wechat-ecosystem/miniprogram-mvp-spec.md` — 小程序 MVP 功能清单（5 页面 + 订阅消息模板）
- `artifacts/ui-design/gaozhong-english-ui-kit.html` — 9 大功能模块 UI 设计稿
- 预算更新：总预算 ¥11,850 → ¥12,450（新增公众号+小程序认证 ¥600）

## 2024 新版词库导入与全面富化（2026-08-22）

### 任务
导入 2024 新版人教小学英语词库（8 册课本 6 个册别），并为每个单词提供构词拆解、例句、词形变化、同义词/近义词区别用法。

### 数据导入
- 6 册 pep-2024-3a/3b/4a/4b/5a/5b（+6a/6b 并档）共 **697 词条**入库，Edge TTS 音频全覆盖
- 全库基线：**21 册 / 4,155 词条**（高中 7 册 2,612 + 旧小学 8 册 846 + 2024 新版 697）

### 富化结果（697 词条）
| 富化项 | 覆盖 | 说明 |
|---|---|---|
| Tatoeba 例句 | **669/697（96%）** | 全库导入 3,450 例句（覆盖 83.03%），顺带补齐旧小学词 |
| 词形变化 | 1,170 行 | 76 行复用旧库 + 1,094 行规则生成 |
| 同近义词辨析 | 103 行 / 96 词条 | 中文辨析，pending 标"待复核" |
| 构词拆解 | 28 条 | 三年级多单词素词，自动拆分器有意挡掉垃圾拆解（预期） |
| 助记 | 111 条 | enrich_memory_aids 全库跑 |

### 关键修复
- `enrich_pep_2024.py` 3 个 bug：copy_rows_by_lemma 漏 entry_id + 防重恒真；form_enrichments 复用条件反了；JOIN 列名歧义
- `capture_tatoeba_examples.py` 存量崩溃 bug（previous_snapshot=None 时 genexp 守卫后求值）+ 新增回归测试
- 全量抓取 2h18m 崩溃后改用 `--resume-errors` 增量模式（51 分钟补抓 1,543 词条）

### 服务端/前端接入
- `textbooks.ts`：21 册排序、badge 显示"新X"、textbookStage 判 elementary
- `learning.service.ts`：词条 payload 新增 `synonyms`（word_synonyms 容错查询）
- 前端：LearningSynonym 类型、WordStudyCard"近义词辨析"区块、样式与测试
- 8 份知识库文档同步更新

### 验证
- lint / typecheck / typecheck:server / 前端 38 测试 / 服务端 34 测试 / db:check — **全部通过**（db:test 仅 2 个 HEAD 既有失败）
- 备份保留：`db/pep_senior_high_english.sqlite.bak-2024enrich`（9.5MB）、`data/raw/pep-tatoeba-examples.json.bak-20260822`（1.7MB）

### 生产上线（2026-08-23）
- 提交 6d74ad0（742 文件）→ sync-local-data.sh（DB sha256 一致 + 697 音频）→ deploy-release.sh（release 20260822T223022Z，增量部署）
- build:seo 生成 **4,155 词条静态页** + sitemap（4,157 URL）+ robots.txt
- 线上验证全部通过：landing 4,155 词/21 册；2024 词条静态页 200（og:title/canonical 正确）；音频接口鉴权正常（未登录 401，登录态可用）；远端 2024 音频 697 个就位

## 隐藏已有 2024 新版对应年级的旧版教材入口（2026-08-23）

### 需求
新版教材已出版的年级（三上至六上），对应旧版教材从用户入口移除；**词条数据完全保留**。旧版五下/六下保留可见（2024 版尚未出版，预计 2027 春）。

### 实现
- `textbooks.ts`：新增 `DEPRECATED_TEXTBOOKS`（pep-primary-3a/3b/4a/4b/5a/6a → 对应 2024 册映射）+ 过滤辅助函数；TEXTBOOK_ORDER 调整为 2024 册优先
- `learning.service.ts`：选册列表过滤隐藏册（学习首页/选册/Onboarding 统一生效）；已选旧册的用户自动迁移到对应 2024 册；默认首册改为 pep-2024-3a
- `public.service.ts`：landing 教材列表与词库索引筛选器过滤隐藏册；totalWords 改为可见册之和

### 数据保留验证
- 旧版词条静态页 200（如 /words/pep-primary-3a-wordlist-arm/）、`GET /api/words?textbookId=pep-primary-3a` 查询正常（64 词完整）
- 线上 landing 现显示 **15 册 / 3,572 词**（2024 六册 + 旧版 5b/6b + 高中七册）
- 提交 24d4b24，部署 release 20260822T225555Z；lint/typecheck/前端 38/服务端 34 测试全部通过
- 二次优化（2026-08-23 早）：textbookGradeGroup() 收敛为 stage 桶（primary/high），landing 按册学习改为 2 个分组：小学 8 册（3A-6B）+ 高中 7 册（B1-X4）；提交 2658cad，部署 release 20260822T231903Z

## SEO 首页品牌定位调整（2026-08-23）

### 任务
用户截图红框两处——hero 标题去掉"高中"两字、按册学习按年级分组。

### 实现
- `textbooks.ts`：新增 `textbookGradeGroup()`（primary-3/4/5/6/high）+ `GRADE_GROUP_ORDER`/`GRADE_GROUPS`
- `public.service.ts`：landing API textbooks 项增加 `gradeGroupId`/`gradeGroupLabel`
- `LandingPage.tsx`：useMemo 按年级顺序分组渲染 5 个年级块；去"高中"+ features/footer 文案调整
- `styles.css`：新增 `.landing-book-group` / `.landing-book-group-title`（左侧品牌色边线 + 16px 标题）
- `index.html` / `WordsIndexPage` / `WordDetailPage` / `generate-seo-pages.mjs`：brand-tag 去"高中"，保留"小学与高中"作为学习阶段名词；keywords meta 也去掉"高中英语"
- `AppLogo.tsx`：副标题 "高中英语学习" → "英语单词学习"

### 验证与上线
- lint / typecheck / typecheck:server / 前端 38 / 服务端 34 / db:check — 全过
- build / build:seo 重新生成 4,155 个静态页
- 提交 `63e68b5`（15 文件 +166/-47），部署 release `20260822T231120Z`
- puppeteer 线上抽查：hero 标题"把英语单词 / 学进长期记忆"、5 个年级分组（三年级/四年级/五年级/六年级/高中）全部正确渲染

### 设计权衡
用户原话"把高中 2 个字去掉"按字面严格执行——删除 brand-tag 用法（如"高中英语单词学习"），但保留"小学与高中"作为学习阶段并列名词（语义上是阶段名而非品牌限定词）；keywords meta 也同步删除"高中英语"关键词以保一致。

## 高中词库例句双通道 + 同义词全量富化（2026-08-23 下午）

### 任务
为高中 7 册（pep-2019-b1..x4，2612 词条）全部补充例句（LLM 仿写 + 高考真题）和同义词辨析，并部署生产。

### 数据生产
| 通道 | 数据源 | 产出 |
|---|---|---|
| A · LLM 仿写 | 8 个并行 Agent | 2606/2606 lemma 全覆盖，含中文翻译 |
| B · 高考真题 | RainPPR/gaokao-dataset（2010-2024，78 jsonl） | 1865 句 / 973 词条（每 lemma ≤3），1168 去重句全部人工翻译回填 |
| 同义词辨析 | 128 组高中易混词对筛选 | part1+part2 各 64 组，双向入库 |

### 入库与验证
- 新脚本 `scripts/import_high_school_enrichment.py`（幂等 / --dry-run / 自动备份 / lemma 大小写不敏感匹配）
- source id：`source-{llm-simulated,exam-sentences,synonyms}-high-2026`；sentence_id 段 Exam 950100000+ / LLM 960100000+（避开小学段）
- 结果：**例句覆盖 2612/2612（100%）**——LLM 2612 + Exam 1869 + Tatoeba 1984；同义词 262 行 / 224 词条
- db:check failures: []；lint / typecheck / typecheck:server / 前端 38 / 服务端 34 全过
- 修复关键 bug：`word_examples.license` 为 NOT NULL，真题行传 NULL 时 `INSERT OR IGNORE` 静默吞掉全部 1869 行（首跑 exam=0）；license 改填 'unknown' 并用 `conn.total_changes` 差值报告真实插入数
- 备份：`db/pep_senior_high_english.sqlite.bak-high-enrich-20260823-141555`

### 生产部署
- `sync-local-data.sh`：词库 DB 同步，sha256 校验一致（9509934d…），生产端自动留备份
- `deploy-release.sh`：release `20260823T061749Z`，build:seo 重建 4155 静态页 + sitemap，PM2 重启成功
- 线上冒烟：public words API 例句顺序 LLM → Exam → Tatoeba 正确；同义词走学习接口（pending 一并展示，与小学一致）

## 高中 b1~b3 AI 助记图完成 + WebP 化上线（2026-08-25）

### 任务
完成 2026-08-24 自动化批次产出的 1173 张助记图，转换为 WebP 部署到生产环境，覆盖 1174 个 b1-b3 词条。

### 图片格式选型与 size 优化
- **问题**：原 1024×1024 PNG 平均 1.08MB，1.2GB 总大小，每次首屏请求助记图需 ~1MB 网络传输，移动端体验差；rsync 首次部署也需传输 1.2GB
- **方案**：512×512 WebP @ quality 82（sharp/libwebp）—— 学习卡 CSS max 360×260 显示，2×512=1024 像素完全覆盖 retina 显示需求
- **结果**：1.24GB PNG → 20.9MB WebP，**缩减 98.3%**；平均 17KB/图，比 1.1MB 减小 65 倍
- **浏览器兼容**：所有现代浏览器（iOS Safari 14+ 2020-09 起 / Chrome / Firefox / Edge）原生 WebP，无需 PNG 兜底
- **工具链**：managed node 22 + `~/.workbuddy/binaries/node/workspace/node_modules/sharp`（Pillow OOM、ffmpeg 无 libwebp、sips 不支持 webp 写入 → 选 sharp 最稳）

### 服务端 manifest 适配
- 现有 `loadAiWordImageUrls` 已支持 {png,jpg,webp} 三种扩展 + `sharedWordImageKey` 共享键（`pep-2019-b3-unit-1-make-up` 缺图时回退 b1 同词图）
- 目录只剩 WebP 后，全量命中 .webp；无需代码改动

### 工具与脚本
- `scripts/optimize_ai_word_images.cjs`：非破坏性默认（仅生成 WebP 副本），`--move-originals` 才把 PNG 移到 `data/ai-words-png-original/`（已 gitignore）作为未来再编码的真相源
- 27 秒完成 1173 张转换，0 失败，sanity 检查每张 ≤300KB 警告

### Gitignore 规则新增
- `data/ai-words-png-original/`（1.2GB 本地备份）
- `db/*.bak-*`（enrichment 脚本的全 DB 备份）
- `generated-images/`（手动实验产物）
- `.workbuddy/automations/`（WorkBuddy runtime state）

### 提交与部署
- 三个干净提交：1ce3a1c（manifest + 高中富化补提）→ 55ab9eb（1173 WebP + 优化脚本）→ 3f7b021（MEMORY.md 文档）
- 待部署：release 即将发布，DB 不变（仅前端静态资源 + server 代码变更）
