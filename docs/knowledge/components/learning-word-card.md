# 学习词卡组件
`WordStudyCard` 在一个学习项中直接呈现单词、音标、构词拆解、助记、释义、例句、词形变化和近义词辨析；词卡仅展示 AI 生成的助记图（揭示答案后），网络搜索图与 SVG 插图已下线，学习导航由页面底部固定栏承载。

## Architecture

- 组件实现位于 [`frontend/src/components/WordStudyCard.tsx`](../../../frontend/src/components/WordStudyCard.tsx)，页面状态和记录动作位于 [`frontend/src/pages/LearningPage.tsx`](../../../frontend/src/pages/LearningPage.tsx)（路由 `/learn/session`）；学习首页位于 [`frontend/src/pages/LearnHomePage.tsx`](../../../frontend/src/pages/LearnHomePage.tsx)（路由 `/learn`），展示本阶段教材（小学 14 册：旧版 8 册 + 2024 修订版 6 册；高中 7 册）进度卡和教材切换。
- `LearningWord` 类型由 [`frontend/src/api/types.ts`](../../../frontend/src/api/types.ts) 定义，后端在 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts) 组装 `senses/examples/forms/morphology/mnemonic/formExamples/synonyms/relatedWords/audioUrl/imageUrl/imageAlt`。
- 词卡在揭示答案后的释义区顶部渲染 AI 助记图（`.word-image-frame`，`imageUrl` 为 `null` 时整块跳过；自测模式下不显示，防剧透）。`imageUrl` 仅来自 `frontend/public/images/ai-words/<word-id>.{png,jpg,webp}`（loader 见 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts)，目录按 mtime 热更新）；网络搜索图（`/images/network/`）与 SVG 插图（`/images/words/`）已停止返回、不再展示。
- 构词拆解来自 `word_morphology` 表、中文助记来自 `word_mnemonics` 表，由 [`scripts/enrich_memory_aids.py`](../../../scripts/enrich_memory_aids.py) 生成：人工种子为 `reviewed`，词根词缀词库自动拆分标记 `pending`；两者都可能缺失，组件必须显示稳定空状态。服务端对缺失记忆辅助表的旧库做了容错（不返回这两个字段）。
- 释义区域使用 `definition-area revealed`，不会先隐藏再点击展开；**自测模式**开启后整块详情区替换为“查看释义”揭示面板，默认关闭。
- 例句中目标词以 `<mark>` 高亮（大小写不敏感子串匹配），强化“词→句→义”联结。
- 词形按复数、第三人称单数、过去式、过去分词、现在分词、比较级、最高级排序；`pending` 词形显示“词形参考，待复核”。
- `.study-navigation` 使用 `position: fixed; bottom: 0`，桌面和移动端都固定在视口底部；主内容预留底部空间避免被遮挡。

## API

词卡消费 `GET /api/learning/session` 的 `items[].word`：

- `lemma`、`unit`、`ipa`、`audioUrl`、`imageUrl`、`imageAlt`
- `senses[] = { id, partOfSpeech, definitionZh }`
- `examples[] = { senseId, sentence, translationZh, source }`
- `forms[] = { type, value, status }`
- `morphology = { segments: [{ part, glossZh }], glossZh, status } | null`（构词拆解，自动生成部分为 `pending`）
- `mnemonic = { textZh, status } | null`（中文助记）
- `formExamples[] = { form, formType, partOfSpeech, sentence, translationZh, source }`（变形词例句，来自 `word_form_examples`，可为空数组）
- `synonyms[] = { synonym, distinctionZh, status }`（近义词辨析，来自 `word_synonyms`，可为空数组；2024 册词条为主要覆盖对象）
- `relatedWords[] = { lemma, definitionZh, sentence, translationZh }`（同根词家族及首条例句，可为空数组）

接口字段的权威定义见 [`../public/api-contract.md`](../public/api-contract.md)，后端查询和 pending/reviewed 合并规则见 [`../../../server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)。

## Usage

- 点击“听发音”从 `audioUrl` 播放；播放失败显示可读的警告。
- 自测模式开关位于词卡上方（默认关闭，学习页 `selfTest` 状态按词 ID 派生揭示状态）：开启后释义/例句/词形整块替换为“查看释义”揭示面板，面板内展示构词分割（`con·fid·ence`，不含词根释义）作为回忆线索；换词后自动回到未揭示。开关切换时调用 `POST /api/events` 上报 `self_test_toggled` 埋点。
- 学习页首次完成会话时显示庆祝信息（TrophyOutlined 图标 + 完成统计），仅在用户首次完成会话时出现。
- 当前教材无可用词时（`NO_WORDS_AVAILABLE`），空状态通过 [`frontend/src/utils/no-words.ts`](../../../frontend/src/utils/no-words.ts) 的 `extractNoWordsDetails()` 从 `ApiError.details` 提取下一册信息，展示切册引导。
- 词卡按顺序展示“释义 → 构词拆解 → 助记 → 例句 → 词形变化 → 近义词辨析 → 同根词”；构词拆解/助记缺失时跳过，`pending` 状态显示“自动生成，待复核”。词形变化区每个变形词下方展示其专属例句（来自 `word_form_examples`，无匹配则不显示）；近义词辨析区展示“词头 vs 近义词”对与中文辨析（`synonyms` 为空时整块隐藏，`pending` 显示“人工整理，待复核”）；同根词区展示共享词根的其他词条及各自首条例句（上限 8 个）。
- 例句中目标词（词条 lemma）以 `<mark class="example-word-mark">` 高亮。
- 当前词变化时标题获得焦点并滚动到顶部；尊重 `prefers-reduced-motion`。
- 学习页在底部固定栏提供“上一个单词”和“下一个单词/记录并继续”；主操作按钮使用浅绿色填充样式（`#e7f1eb` 底 + 深绿文字）而非实心主色，降低 CTA 视觉权重；保存失败时固定栏上方显示重试操作。
- 会话概览在进度条下方显示“今天还剩 N 个单词”的进度提示，仅当还有剩余单词时出现。
- 顶栏账号操作收纳进头像下拉菜单：邮箱只读展示、退出账号为危险项，退出失败仍以顶部全局 Alert 提示。
- 学习页词卡上方提供“反馈问题”入口，可多选图片不符、释义不全、词形不全、例句错误四类问题；每项可选填改进说明，提交到 `POST /api/learning/feedback` 并写入学习库。
- 开发构建（Vite `import.meta.env.DEV`）且 API 返回 `lastLearnedAt` 时，词卡元信息区会显示“上次学习”时间，仅用于本地调试。
- 移动端在 `frontend/src/styles.css` 中将词形网格改为单列，并使用 safe-area inset 处理底部安全区。

## Constraints

- 释义必须默认可见；自测模式是可选的“先回忆后验证”增强，默认关闭，不得恢复为强制“点击后才展示”的交互，也不要为了省空间移除例句或词形。
- 例句 API 必须保留 Tatoeba 句子 ID、拥有者、许可证和译文归属；卡片只显示清晰的“来源：Tatoeba”链接，避免把机器可读的归属串直接堆到学习内容中。
- 词卡仅展示 AI 助记图（`imageUrl` 为 `null` 时不渲染图片区，不得回退到网络图 `/images/network/` 或 SVG 插图 `/images/words/`，也不使用 `/images/word-illustration.svg` 兜底图）。AI 图按 `frontend/public/images/ai-words/<word-id>.{png,jpg,webp}` 命名，批量生成后无需重启 API（目录 mtime 热更新）。
- 构词拆解与助记的 `pending` 行必须显示“待复核”，不得表述为人工确认内容；人工种子（`reviewed`）的修改走 `scripts/enrich_memory_aids.py` 的 `CURATED_SEEDS`，并同步更新测试。
- 新增或修改语义样本时，先在清单中写明场景和 `searchQuery`，再检查样本词条、Lucide 图标、网络搜索结果和 SVG 输出是否有效；抽象词和短语应优先使用可理解的学习/生活情境，不能仅凭字面或单个关键词推断图片含义。
- 后端可能返回空 `examples/forms/senses` 且 `morphology/mnemonic` 可为 `null`；组件必须显示“待补充/暂无词形变化”等稳定空状态并保留 legacy `definitions` 回退。
- 固定导航改变高度时，必须同步调整 `learning-main` 底部 padding 和移动 safe-area，避免遮挡最后一项内容。

## Sources

- [`frontend/src/components/WordStudyCard.tsx`](../../../frontend/src/components/WordStudyCard.tsx)
- [`frontend/src/pages/LearningPage.tsx`](../../../frontend/src/pages/LearningPage.tsx)
- [`frontend/src/styles.css`](../../../frontend/src/styles.css)
- [`frontend/src/api/types.ts`](../../../frontend/src/api/types.ts)
- 返回索引：[`../index.md`](../index.md)
