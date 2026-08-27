# PEP 2024 初中词库建设总结

## 完成内容

### 1. 词汇导入（Task #3 + #4）
- 6 册 2024 修订版初中教材全部入库：
  | 册别 | 词条数 |
  |------|--------|
  | pep-2024-7a（七上） | 318 |
  | pep-2024-7b（七下） | 314 |
  | pep-2024-8a（八上） | 537 |
  | pep-2024-8b（八下） | 601 |
  | pep-2024-9a（九上） | 330 |
  | pep-2024-9b（九下） | 98 |
  | **合计** | **2198** |
- 0 条拒绝，393 条 IPA 从现有词库复用
- 词表来源：21cnjy.com 教学资源页，手工转录为 JSONL 格式

### 2. 词条富化（Task #5）
- 新建脚本 `scripts/enrich_pep_2024_middle.py`，四路富化：

| 富化类型 | 复用 | 新生成 | 覆盖词条 |
|----------|------|--------|----------|
| 例句 | 1989 行 | — | 832（38%） |
| 构词拆解 | 130 行 | — | 130（6%） |
| AI 助记 | 194 行 | — | 194（9%） |
| 词形变化 | 1414 行 | 1791 行 | 1405（64%） |
| 同义词辨析 | — | 156 行/97 对 | 145（7%） |

- 扩展不规则动词表（+30 个：blow/break/dig/fight/lead/throw 等）
- 扩展不规则复数表（+oxen/cacti/analyses/criteria 等）
- Source IDs：`source-form-rules-2024-middle` / `source-synonyms-curated-2024-middle`

### 3. AI 助记图（Task #6 — 进行中）
- 2002 个独立 slug，547 已通过共享键复用（高中/小学图片）
- 首批 10 张已生成并转换为 WebP（9.4MB → 0.3MB，缩减 97.3%）
- Automation `automation-1787712924838` 每小时 10 张自动推进剩余 ~1019 张
- 预计 ~102 小时完成，消耗 ~7133 credits

### 4. 代码修改
- `scripts/check_pep_database.py` — 新增 `is_middle_textbook()` 路由，支持初中教材的 db:check
- `server/test/app.e2e.spec.ts` — `middle` 阶段已正式支持，更新测试用例
- `scripts/enrich_pep_2024_middle.py` — 新建初中富化脚本
- `CLAUDE.md` + `docs/knowledge/business/authentication-and-learning.md` — 更新初中阶段文档

### 5. 验证结果
- lint ✓ / typecheck ✓ / typecheck:server ✓
- 前端测试 38/38 ✓ / 服务端测试 38/38 ✓
- db:check ✓（仅初中新词条尚无音频，预期中）
- 全库基线：27 册 / 6353 词条

## 待完成项
1. **AI 助记图**：automation 自动推进中，约 1019 张待生成
2. **Edge TTS 音频**：2198 条初中词条尚未生成音频（可在图片完成后统一处理）
3. **LLM 仿写例句 + 真题例句**：初中词条目前只有从高中/小学复用的例句（38%覆盖），后续可按高中双通道模式补充
