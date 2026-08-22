# 词库与数据管线
词库管线把可追溯的教材词条导入 SQLite，再补充官方附录、IPA、候选词形、例句和本地音频，同时保留 pending 审核状态。

## Architecture

- 主词库是 [`db/pep_senior_high_english.sqlite`](../../../db/pep_senior_high_english.sqlite)，学习 API 以只读连接消费它；学习状态另存于 [`db/learning_app.sqlite`](../../../db/learning_app.sqlite)。
- 初始导入由 [`scripts/import_pep_vocabulary.py`](../../../scripts/import_pep_vocabulary.py) 完成，官方附录和 IPA/候选词形由 [`scripts/enrich_pep_official.py`](../../../scripts/enrich_pep_official.py) 补充。
- 构词拆解与中文助记由 [`scripts/enrich_memory_aids.py`](../../../scripts/enrich_memory_aids.py) 生成并写入 `word_morphology`/`word_mnemonics` 表：`CURATED_SEEDS` 人工种子标记 `reviewed`，内置词根词缀词库（`PREFIXES`/`SUFFIXES`/`ROOTS`/`ROOT_VARIANTS`）自动拆分标记 `pending`；自动行只在无既有行时写入，绝不覆盖人工行。拆分器先试整词作词根、再遍历全部后缀候选并按“整词词根 > 前缀剥离、词根更长、段数更多”择优，因此 `coverage → cover+age`、`version → vers+ion`、`recover → re+cover` 而不是 `co+ver+age`/`ver+sion`/`re+co+ver`；`NO_SPLIT_LEMMAS` 把 `average`/`former` 等无透明词根拆解的词挡在 auto 层之外（由 curated 种子覆盖）。质量门槛是“词根被识别且至少一个词缀被识别”，把 `happy`/`slowly` 这类噪音拆解挡在 pending 层之外。
- 例句由 [`scripts/capture_tatoeba_examples.py`](../../../scripts/capture_tatoeba_examples.py) 捕获和导入；变形词（词形）例句由 [`scripts/capture_form_examples.py`](../../../scripts/capture_form_examples.py) 按词形从 Tatoeba 捕获写入 `word_form_examples`（复用同一 source 与归属字段，过滤 `addictedest`/双音节以上 `er/est` 等生成噪音），无匹配词形不落库；音频生成由 [`scripts/generate_edge_tts_audio.py`](../../../scripts/generate_edge_tts_audio.py) 完成。
- 小学词库由 [`scripts/import_pep_primary_vocabulary.py`](../../../scripts/import_pep_primary_vocabulary.py) 导入：PEP 三年级起点 8 册（`pep-primary-3a`…`pep-primary-6b`，配置见 [`scripts/pep_primary_book_config.py`](../../../scripts/pep_primary_book_config.py)），来源为 kajweb/dict 有道词书镜像（`data/raw/pep-primary-wordbooks/PEPXiaoXue*.json`，JSONL）。源数据无单元划分，每册单一 unit（`wordlist`/全册单词），`display_order` 按字母序；词性来自源 syno 映射 + 空格判短语规则 + 132 词人工校订表（`CURATED_POS`）；全部行保持 `pending`，来源记录于 `source-kajweb-dict-pep-primary`。导入报告见 [`reports/pep-primary-import-report.json`](../../../reports/pep-primary-import-report.json)。
- 2024 修订版（2022 课标）小学 6 册（`pep-2024-3a`…`pep-2024-6a`，五下/六下 2027 春出版前不可得）由 [`scripts/import_pep_2024_vocabulary.py`](../../../scripts/import_pep_2024_vocabulary.py) 导入：来源为 21cnjy 词表页（`data/raw/pep-2024-wordbooks/pep-2024-{3a..6a}.json`，来源 `source-21cnjy-pep-2024`），697 词条按真实 Unit 划分；词性优先级为册级覆盖表 → 合并人工 `CURATED_POS` → 专有名词短语表 → 复用同名 lemma 已有词性 → 规则推断，IPA 按 normalized_lemma 复用现有 `pronunciations` 行。导入报告见 [`reports/pep-2024-import-report.json`](../../../reports/pep-2024-import-report.json)。
- [`scripts/enrich_pep_2024.py`](../../../scripts/enrich_pep_2024.py) 为 2024 册词条做四类富化（幂等、全部 `pending`）：按 lemma 复用例句/构词/助记/词形（sense_id 重映射到目标词条，避免悬挂引用）；无既有词形时用显式规则引擎（不规则动词/复数/形容词表 + 规则屈折，lemminflect 因 numpy 依赖无法安装）生成并标 `generated_pending`（来源 `source-form-rules-2024`）；创建 `word_synonyms` 表并写入 48 对人工近义词辨析（来源 `source-synonyms-curated-2024`，UNIQUE(entry_id, synonym, source_id)）。富化报告见 [`reports/pep-2024-enrichment-report.json`](../../../reports/pep-2024-enrichment-report.json)。
- 逐词图片由 [`scripts/capture_word_images.mjs`](../../../scripts/capture_word_images.mjs) 通过 Wikimedia Commons、Bing 图片搜索和 Flickr/LoremFlickr 检索并缓存到 `frontend/public/images/network/`：优先多候选打分（标题/标签重合、许可元数据、来源可信度），LoremFlickr 仅作低优先级兜底；词条到本地 URL 的映射和来源信息位于 [`data/word-image-manifest.json`](../../../data/word-image-manifest.json)。API 只返回本地缓存 URL，不在学习时向第三方图片站发请求。
- [`scripts/generate_word_illustrations.mjs`](../../../scripts/generate_word_illustrations.mjs) 仍生成全量按词条 ID 命名的 SVG，作为清单缺失、缓存文件无效或图片加载失败时的稳定回退。`npm run db:images:check` 检查 SVG 覆盖率，`npm run db:images:network:check` 严格检查每个词条的网络缓存、路径、位图签名、来源字段和词条 ID。
- 人工语义样本的唯一来源是 [`data/semantic-image-samples.json`](../../../data/semantic-image-samples.json)：当前覆盖全部七册 1875 个代表词（必修一 30、必修二 266、必修三 321、选必一 334、选必二 327、选必三 311、选必四 286），除场景和图标定义外还维护精确的 `searchQuery`，供网络检索优先使用。生成器继续检查词条 ID、图标名和重复映射；网络采集器只把带可追溯来源页的位图结果写入清单，并把尚未回读的作者和许可明确标为待审核。
- 当前数据库基线（见 [`reports/pep-db-check.json`](../../../reports/pep-db-check.json)）：高中七册 2612 个词条、2950 个释义、2613 个基础词形、2214 条官方发音、2636 条音频富化、1984 条 Tatoeba 例句，例句覆盖率 75.96%；另有 1293 条词形（变形词）例句覆盖 905 个词条（`word_form_examples`，捕获报告见 [`reports/pep-b1-form-examples-report.json`](../../../reports/pep-b1-form-examples-report.json)，匹配 1676/3281 词形）；仍有 628 个词未匹配例句。小学八册追加 846 个词条（846 释义/词形、1448 条 UK/US IPA、174 条源数据助记，3 条带尾句点重复项记入 `import_rejections`）。单册基线见各册 `reports/pep-b{1..3}-db-check.json`、`reports/pep-x{1..4}-db-check.json`。

## API

学习 API 从 `word_entries` 关联 `word_senses`、`word_examples`、`word_forms`/`form_enrichments`、`pronunciation_enrichments` 以及 `word_morphology`/`word_mnemonics`，只返回 Tatoeba 例句、支持的七类词形、`downloaded_pending` 音频，以及 `reviewed`/`pending` 的构词拆解与助记（缺失记忆辅助表的旧库返回 `null`）。图片 URL 按网络图片清单的 mtime 懒加载/热更新读取，无有效条目时回退 SVG；组装逻辑见 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts) 和 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts)。

## Usage

单一多册库 `db/pep_senior_high_english.sqlite` 承载全部 21 册（小学 8 册 `pep-primary-*` + 2024 修订版 6 册 `pep-2024-*` + 高中 7 册：必修一至三、选必一至四）。高中数据脚本按 `--textbook-id` 按册操作：

```bash
# 首次重建：fresh 从空库导入一册（目标库已存在任何教材时会被安全阀拒绝）
python3 scripts/import_pep_vocabulary.py --textbook-id pep-2019-b1 --db db/pep_senior_high_english.sqlite --report reports/pep-b1-import-report.json
# 追加其他册：--mode append 幂等追加，已存在条目计 skipped_existing
python3 scripts/import_pep_vocabulary.py --textbook-id pep-2019-b2 --db db/pep_senior_high_english.sqlite --report reports/pep-b2-import-report.json --mode append

python3 scripts/enrich_pep_official.py --textbook-id pep-2019-b1 --db db/pep_senior_high_english.sqlite --snapshot data/raw/pep-b1-official-pages.json --report reports/pep-b1-official-enrichment-report.json --audio
python3 scripts/enrich_pep_official.py --textbook-id pep-2019-b2 --db db/pep_senior_high_english.sqlite --snapshot data/raw/pep-b2-official-pages.json --report reports/pep-b2-official-enrichment-report.json --audio

# 构词拆解与助记：人工种子 reviewed + 自动拆分 pending；--word 限定单词，--replace-auto 重建 pending 行
python3 scripts/enrich_memory_aids.py
python3 scripts/enrich_memory_aids.py --word=confidence
python3 scripts/enrich_memory_aids.py --replace-auto

python3 scripts/capture_tatoeba_examples.py capture --db db/pep_senior_high_english.sqlite
python3 scripts/capture_tatoeba_examples.py import --db db/pep_senior_high_english.sqlite
/tmp/pep-edge-tts-venv/bin/python scripts/generate_edge_tts_audio.py --db db/pep_senior_high_english.sqlite --textbook-id pep-2019-b2 --output-dir data/audio --voice en-US-AvaNeural --rate=-10%

# 小学 8 册导入（kajweb/dict 有道词书，幂等 append）
python3 scripts/import_pep_primary_vocabulary.py --db db/pep_senior_high_english.sqlite --report reports/pep-primary-import-report.json
# 小学 8 册 Edge TTS 音频（同高中音色 en-US-AvaNeural）
python scripts/generate_edge_tts_audio.py --textbook-id pep-primary-3a --output-dir data/audio

# 2024 修订版 6 册导入（21cnjy 词表；重跑前需清 import_rejections 中该 source 的旧行）
python3 scripts/import_pep_2024_vocabulary.py
# 2024 册富化：例句/构词/助记复用 + 规则词形 + 近义词辨析（幂等）
python3 scripts/enrich_pep_2024.py
# 2024 册 Edge TTS 音频
python scripts/generate_edge_tts_audio.py --textbook-id pep-2024-3a --output-dir data/audio

node scripts/generate_word_illustrations.mjs --db db/pep_senior_high_english.sqlite
node scripts/capture_word_images.mjs --db db/pep_senior_high_english.sqlite

python3 scripts/check_pep_database.py --textbook-id pep-2019-b2 --db db/pep_senior_high_english.sqlite --report reports/pep-b2-db-check.json
python3 scripts/check_pep_database.py --textbook-id pep-primary-3a --db db/pep_senior_high_english.sqlite --report reports/pep-primary-3a-db-check.json
python3 scripts/check_pep_database.py --db db/pep_senior_high_english.sqlite --report reports/pep-db-check.json
npm run db:test
```

`npm run db:import`/`db:enrich` 保留 b1 默认（fresh/append 到同一库时用显式参数）。高中官方快照每册一个：`data/raw/pep-b{1..3}-official-pages.json` 与 `data/raw/pep-x{1..4}-official-pages.json`；小学词书位于 `data/raw/pep-primary-wordbooks/`，2024 修订版词表位于 `data/raw/pep-2024-wordbooks/`。来源清单位于 [`data/raw/SOURCE-MANIFEST.json`](../../../data/raw/SOURCE-MANIFEST.json)，顶层 `scope` 覆盖高中七册、小学八册与 2024 修订版六册。Tatoeba 快照为全库通用 `data/raw/pep-tatoeba-examples.json`（capture 后须把新 SHA-256 写回清单再 import）。

## Constraints

- 互联网收集词表没有可用开源许可证，官方平台和 Edge TTS 的再分发许可也未确认；相关 source 和行必须保持 `pending`/`unknown`，不能宣传为已授权官方数据。
- 网络图片清单的每一项必须有本地路径、检索短语、来源页、作者、原图 URL 和许可状态，且状态保持 `pending_review`，直至人工确认词义匹配度和发布适用性。采集阶段无法回读的作者或许可要明确标为 `Unknown - pending review`；不可用、默认占位、无来源页、明显水印商用站或不具备 JPG/PNG/WebP 文件签名的网络结果不得进入清单。`npm run db:images:network:check` 包含 `--require-complete`，用于保证每个词条都有网络缓存；使用 `npm run db:images:network -- --replace` 才会明确替换现有有效图片，替换失败保留旧缓存。可用 `--word=marathon` 或 `--word=pep-2019-b1-unit-3-marathon` 只重抓指定词。每段采集完成后会删除 `frontend/public/images/network/` 下无清单引用的中断残留文件。
- 不得用猜测填充缺失释义、例句、IPA 或词形；导入拒绝项必须保留在 `import_rejections` 或报告中。
- 语义样本必须由人工确认场景与目标释义匹配；抽象词、短语和功能词应优先使用可理解的使用情境，不能仅凭字面或单个关键词推断图片含义。
- SQLite 每次连接都要执行 `PRAGMA foreign_keys = ON`；API 词库连接必须 `readonly/query_only`。
- 生成的词形是 `lemminflect` 候选，音频是 `en-US-AvaNeural` 本地输出；两者在人工复核前都不是教材确认事实。
- 自动生成的构词拆解与助记是词根词缀词库的启发式结果，必须保持 `pending` 并在界面标注“待复核”；人工种子 `reviewed` 只能来自 `CURATED_SEEDS` 并经人工确认，不得把自动结果批量改标记为已复核。
- 更新快照或来源时必须同时更新 `SOURCE-MANIFEST.json`、报告、知识库中的覆盖率/许可证说明和相关测试。

## Sources

- [`data/raw/README.md`](../../../data/raw/README.md)
- [`scripts/import_pep_vocabulary.py`](../../../scripts/import_pep_vocabulary.py)
- [`scripts/import_pep_2024_vocabulary.py`](../../../scripts/import_pep_2024_vocabulary.py)
- [`scripts/enrich_pep_2024.py`](../../../scripts/enrich_pep_2024.py)
- [`scripts/enrich_pep_official.py`](../../../scripts/enrich_pep_official.py)
- [`scripts/enrich_memory_aids.py`](../../../scripts/enrich_memory_aids.py)
- [`scripts/capture_tatoeba_examples.py`](../../../scripts/capture_tatoeba_examples.py)
- [`scripts/capture_word_images.mjs`](../../../scripts/capture_word_images.mjs)
- [`data/word-image-manifest.json`](../../../data/word-image-manifest.json)
- 返回索引：[`../index.md`](../index.md)
