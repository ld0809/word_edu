# J-Space Workspace Ledger

## Goal
词卡优化：释义上移；词形例句区（Tatoeba 逐词形捕获，过滤噪音）；同根词区（家族+例句）；UI 自检

## Core
- 需求 1（释义上移）：WordStudyCard 渲染顺序改为 释义 → 构词拆解 → 助记 → 例句 → 词形变化 → 同根词
- 需求 2（词形例句）：scripts/capture_form_examples.py 全量捕获 3281 词形 → 1293 行 word_form_examples（905 词条），过滤 addicteder/advancedest 等噪音；服务端 getVocabularyDetails 查询 formExamples 容错旧库
- 需求 3（同根词）：服务端从 morphology segments 推根（最长非词缀段），word_morphology 共享根推导家族（288 根/120 家族>1），上限 8 个带释义+例句
- 前端：types.ts 加 LearningFormExample/LearningRelatedWord；WordStudyCard 词形例句 + 同根词区；styles.css 新样式
- 测试：前端 38（+词形例句/同根词渲染）、server 33（+e2e fixture 空/正向断言）、db 55（+is_noise_form/collect_forms/check_form_examples）；db:check 加 form_examples 段（1293 rows auditable）
- 文档：api-contract/vocabulary-pipeline（基线+1293 词形例句）/learning-word-card/local-development 同步

## Verified
- API：appreciate→relatedWords=[precious]（带例句）；formExamples addict/adult/advance/adventure/attract 全带 owner+license
- 浏览器（bsk）：destroy 词卡词形例句（destroyed/destroying 例句）；addict 词卡同根词区（predict/prediction/contradictory 各带释义+例句）；释义在构词拆解上方确认
- 全量测试：lint/typecheck/前端 38/server 33/db 55/db:check failures=[] 全过
- 知识库文档链接检查 0 缺失

## Open
- 根变体未映射（destroy 根 stroy vs structure 根 struct 不合并）
- form_enrichments 无词形例句数据、confidences 等词形 Tatoeba 无合规例句（数据现实，占位不显示）

## Next
（本轮目标完成）
