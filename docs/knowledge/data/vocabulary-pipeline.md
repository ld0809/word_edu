# 词库与数据管线
词库管线把可追溯的教材词条导入 SQLite，再补充官方附录、IPA、候选词形、例句和本地音频，同时保留 pending 审核状态。

## Architecture

- 主词库是 [`db/pep_senior_high_english_book1.sqlite`](../../../db/pep_senior_high_english_book1.sqlite)，学习 API 以只读连接消费它；学习状态另存于 [`db/learning_app.sqlite`](../../../db/learning_app.sqlite)。
- 初始导入由 [`scripts/import_pep_vocabulary.py`](../../../scripts/import_pep_vocabulary.py) 完成，官方附录和 IPA/候选词形由 [`scripts/enrich_pep_official.py`](../../../scripts/enrich_pep_official.py) 补充。
- 例句由 [`scripts/capture_tatoeba_examples.py`](../../../scripts/capture_tatoeba_examples.py) 捕获和导入；音频生成由 [`scripts/generate_edge_tts_audio.py`](../../../scripts/generate_edge_tts_audio.py) 完成。
- 逐词图片由 [`scripts/capture_word_images.mjs`](../../../scripts/capture_word_images.mjs) 通过 Wikimedia Commons、Bing 图片搜索和 Flickr/LoremFlickr 检索并缓存到 `frontend/public/images/network/`：优先多候选打分（标题/标签重合、许可元数据、来源可信度），LoremFlickr 仅作低优先级兜底；词条到本地 URL 的映射和来源信息位于 [`data/word-image-manifest.json`](../../../data/word-image-manifest.json)。API 只返回本地缓存 URL，不在学习时向第三方图片站发请求。
- [`scripts/generate_word_illustrations.mjs`](../../../scripts/generate_word_illustrations.mjs) 仍生成全量按词条 ID 命名的 SVG，作为清单缺失、缓存文件无效或图片加载失败时的稳定回退。`npm run db:images:check` 检查 SVG 覆盖率，`npm run db:images:network:check` 严格检查每个词条的网络缓存、路径、位图签名、来源字段和词条 ID。
- 人工语义样本的唯一来源是 [`data/semantic-image-samples.json`](../../../data/semantic-image-samples.json)：当前覆盖 30 个代表词，除场景和图标定义外还维护精确的 `searchQuery`，供网络检索优先使用。生成器继续检查词条 ID、图标名和重复映射；网络采集器只把带可追溯来源页的位图结果写入清单，并把尚未回读的作者和许可明确标为待审核。
- 当前数据库基线（见 [`reports/pep-b1-db-check.json`](../../../reports/pep-b1-db-check.json)）：366 个词条、449 个释义、367 个基础词形、647 个候选词形、397 条音频富化、315 条 Tatoeba 例句，例句覆盖率 86.07%；仍有 51 个词未匹配例句。

## API

学习 API 从 `word_entries` 关联 `word_senses`、`word_examples`、`word_forms`/`form_enrichments` 和 `pronunciation_enrichments`，只返回 Tatoeba 例句、支持的七类词形及 `downloaded_pending` 音频。图片 URL 按网络图片清单的 mtime 懒加载/热更新读取，无有效条目时回退 SVG；组装逻辑见 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts) 和 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts)。

## Usage

按以下顺序重建或检查数据：

```bash
npm run db:import
npm run db:enrich
npm run db:examples:capture
npm run db:examples:import
npm run db:audio-edge
npm run db:images
npm run db:images:check
npm run db:images:network
npm run db:images:network:check
npm run db:check
npm run db:test
```

Tatoeba 快照位于 [`data/raw/pep-b1-tatoeba-examples.json`](../../../data/raw/pep-b1-tatoeba-examples.json)，清单位于 [`data/raw/SOURCE-MANIFEST.json`](../../../data/raw/SOURCE-MANIFEST.json)。导入会校验快照路径和 SHA-256；匹配要求英文整词/规范化短语、直接中文翻译、句子及译文拥有者/许可证、英文句子不超过 160 字符。例句初始 `sense_id = NULL`，需人工语义审核后再绑定。

## Constraints

- 互联网收集词表没有可用开源许可证，官方平台和 Edge TTS 的再分发许可也未确认；相关 source 和行必须保持 `pending`/`unknown`，不能宣传为已授权官方数据。
- 网络图片清单的每一项必须有本地路径、检索短语、来源页、作者、原图 URL 和许可状态，且状态保持 `pending_review`，直至人工确认词义匹配度和发布适用性。采集阶段无法回读的作者或许可要明确标为 `Unknown - pending review`；不可用、默认占位、无来源页、明显水印商用站或不具备 JPG/PNG/WebP 文件签名的网络结果不得进入清单。`npm run db:images:network:check` 包含 `--require-complete`，用于保证每个词条都有网络缓存；使用 `npm run db:images:network -- --replace` 才会明确替换现有有效图片，替换失败保留旧缓存。可用 `--word=marathon` 或 `--word=pep-2019-b1-unit-3-marathon` 只重抓指定词。每段采集完成后会删除 `frontend/public/images/network/` 下无清单引用的中断残留文件。
- 不得用猜测填充缺失释义、例句、IPA 或词形；导入拒绝项必须保留在 `import_rejections` 或报告中。
- 语义样本必须由人工确认场景与目标释义匹配；抽象词、短语和功能词应优先使用可理解的使用情境，不能仅凭字面或单个关键词推断图片含义。
- SQLite 每次连接都要执行 `PRAGMA foreign_keys = ON`；API 词库连接必须 `readonly/query_only`。
- 生成的词形是 `lemminflect` 候选，音频是 `en-US-AvaNeural` 本地输出；两者在人工复核前都不是教材确认事实。
- 更新快照或来源时必须同时更新 `SOURCE-MANIFEST.json`、报告、知识库中的覆盖率/许可证说明和相关测试。

## Sources

- [`data/raw/README.md`](../../../data/raw/README.md)
- [`scripts/import_pep_vocabulary.py`](../../../scripts/import_pep_vocabulary.py)
- [`scripts/enrich_pep_official.py`](../../../scripts/enrich_pep_official.py)
- [`scripts/capture_tatoeba_examples.py`](../../../scripts/capture_tatoeba_examples.py)
- [`scripts/capture_word_images.mjs`](../../../scripts/capture_word_images.mjs)
- [`data/word-image-manifest.json`](../../../data/word-image-manifest.json)
- 返回索引：[`../index.md`](../index.md)
