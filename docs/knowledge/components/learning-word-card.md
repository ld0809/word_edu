# 学习词卡组件
`WordStudyCard` 在一个学习项中直接呈现单词、插图、音标、释义、例句和词形变化，学习导航由页面底部固定栏承载。

## Architecture

- 组件实现位于 [`frontend/src/components/WordStudyCard.tsx`](../../../frontend/src/components/WordStudyCard.tsx)，页面状态和记录动作位于 [`frontend/src/pages/LearningPage.tsx`](../../../frontend/src/pages/LearningPage.tsx)。
- `LearningWord` 类型由 [`frontend/src/api/types.ts`](../../../frontend/src/api/types.ts) 定义，后端在 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts) 组装 `senses/examples/forms/audioUrl/imageUrl/imageAlt`。
- 每个词条都必须有独立可渲染图片：后端优先返回 [`frontend/public/images/network/`](../../../frontend/public/images/network/) 中按词条 ID 缓存的网络图片，来源记录在 [`data/word-image-manifest.json`](../../../data/word-image-manifest.json)。无有效缓存时回退 [`frontend/public/images/words/`](../../../frontend/public/images/words/) 下按词条 ID 生成的 SVG；`WordStudyCard` 还会在网络图 `onError` 时回退到同一词条 SVG。[`frontend/public/images/word-illustration.svg`](../../../frontend/public/images/word-illustration.svg) 仅作为旧响应归一化的兼容兜底。
- [`data/semantic-image-samples.json`](../../../data/semantic-image-samples.json) 中的 30 个代表词维护人工审核的词义场景和精确检索短语。网络搜索命中不等于语义审核，清单中的 `pending_review` 项不得表述为人工确认图片。
- 释义区域使用 `definition-area revealed`，不会先隐藏再点击展开；每个 sense 下展示与 `senseId` 匹配的例句，未分配 sense 的例句单独显示。
- 词形按复数、第三人称单数、过去式、过去分词、现在分词、比较级、最高级排序；`pending` 词形显示“词形参考，待复核”。
- `.study-navigation` 使用 `position: fixed; bottom: 0`，桌面和移动端都固定在视口底部；主内容预留底部空间避免被遮挡。

## API

词卡消费 `GET /api/learning/session` 的 `items[].word`：

- `lemma`、`unit`、`ipa`、`audioUrl`、`imageUrl`、`imageAlt`
- `senses[] = { id, partOfSpeech, definitionZh }`
- `examples[] = { senseId, sentence, translationZh, source }`
- `forms[] = { type, value, status }`

接口字段的权威定义见 [`../public/api-contract.md`](../public/api-contract.md)，后端查询和 pending/reviewed 合并规则见 [`../../../server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)。

## Usage

- 点击“听发音”从 `audioUrl` 播放；播放失败显示可读的警告。
- 词卡图片由 `.word-image-frame` 容器承载，统一 16:10 裁剪、圆角和 hairline 边框；网络图叠加低透明度品牌绿 `soft-light` 叠色并降饱和，弱化多来源照片间的白平衡/风格差异，`onError` 回退 SVG 走同一容器。
- 当前词变化时标题获得焦点并滚动到顶部；尊重 `prefers-reduced-motion`。
- 学习页在底部固定栏提供“上一个单词”和“下一个单词/记录并继续”；主操作按钮使用浅绿色填充样式（`#e7f1eb` 底 + 深绿文字）而非实心主色，降低 CTA 视觉权重；保存失败时固定栏上方显示重试操作。
- 会话概览在进度条下方显示“今天还剩 N 个单词”的进度提示，仅当还有剩余单词时出现。
- 顶栏账号操作收纳进头像下拉菜单：邮箱只读展示、退出账号为危险项，退出失败仍以顶部全局 Alert 提示。
- 学习页词卡上方提供“反馈问题”入口，可多选图片不符、释义不全、词形不全、例句错误四类问题；每项可选填改进说明，提交到 `POST /api/learning/feedback` 并写入学习库。
- 开发构建（Vite `import.meta.env.DEV`）且 API 返回 `lastLearnedAt` 时，词卡元信息区会显示“上次学习”时间，仅用于本地调试。
- 移动端在 `frontend/src/styles.css` 中将词形网格改为单列，并使用 safe-area inset 处理底部安全区。

## Constraints

- 释义必须默认可见；不要恢复“点击后才展示”的交互，也不要为了省空间移除例句或词形。
- 例句 API 必须保留 Tatoeba 句子 ID、拥有者、许可证和译文归属；卡片只显示清晰的“来源：Tatoeba”链接，避免把机器可读的归属串直接堆到学习内容中。
- 图片地址必须是同源静态资源，替代文本应包含当前词条。修改词库后先运行 `npm run db:images` 保证 SVG 回退覆盖，再运行 `npm run db:images:network` 和 `npm run db:images:network:check` 更新并校验网络缓存。
- 新增或修改语义样本时，先在清单中写明场景和 `searchQuery`，再检查样本词条、Lucide 图标、网络搜索结果和 SVG 输出是否有效；抽象词和短语应优先使用可理解的学习/生活情境，不能仅凭字面或单个关键词推断图片含义。
- 后端可能返回空 `examples/forms/senses`；组件必须显示“待补充/暂无词形变化”等稳定空状态并保留 legacy `definitions` 回退。
- 固定导航改变高度时，必须同步调整 `learning-main` 底部 padding 和移动 safe-area，避免遮挡最后一项内容。

## Sources

- [`frontend/src/components/WordStudyCard.tsx`](../../../frontend/src/components/WordStudyCard.tsx)
- [`frontend/src/pages/LearningPage.tsx`](../../../frontend/src/pages/LearningPage.tsx)
- [`frontend/src/styles.css`](../../../frontend/src/styles.css)
- [`frontend/src/api/types.ts`](../../../frontend/src/api/types.ts)
- 返回索引：[`../index.md`](../index.md)
