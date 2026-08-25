# HTTP API 契约
前端和后端通过带 `/api` 前缀的 JSON 接口通信，并使用 HTTP-only Cookie 维持登录会话。

## Architecture

- 全局前缀、CORS、Cookie 解析和请求校验见 [`server/src/configure-app.ts`](../../../server/src/configure-app.ts)。
- 路由控制器分布在 [`server/src/auth/auth.controller.ts`](../../../server/src/auth/auth.controller.ts)、[`server/src/users/users.controller.ts`](../../../server/src/users/users.controller.ts)、[`server/src/learning/learning.controller.ts`](../../../server/src/learning/learning.controller.ts)、[`server/src/analytics/analytics.controller.ts`](../../../server/src/analytics/analytics.controller.ts)、[`server/src/public/public.controller.ts`](../../../server/src/public/public.controller.ts) 和 [`server/src/audio/audio.controller.ts`](../../../server/src/audio/audio.controller.ts)。
- 浏览器客户端统一通过 [`frontend/src/api/client.ts`](../../../frontend/src/api/client.ts) 发起 `credentials: include` 请求，并把 401 通知认证上下文。

## API

| 方法 | 路径 | 认证 | 作用 |
| --- | --- | --- | --- |
| `GET` | `/api/auth/me` | 是 | 返回 `{ user }`（含 `currentTextbookId`） |
| `POST` | `/api/auth/verification-codes` | 否 | 请求注册验证码，返回过期/重发秒数，开发环境额外返回验证码 |
| `POST` | `/api/auth/register` | 否 | 邮箱、密码、验证码注册并设置会话 Cookie，触发 `register` 埋点 |
| `POST` | `/api/auth/login` | 否 | 邮箱密码登录并设置会话 Cookie，触发 `login` 埋点 |
| `POST` | `/api/auth/logout` | 否 | 失效服务端会话并清理 Cookie，HTTP 204 |
| `PATCH` | `/api/users/me/stage` | 是 | 支持 `{ stage: "elementary" | "high" }`（`middle` 暂未开放），触发 `stage_selected` 埋点 |
| `GET` | `/api/learning/textbooks` | 是 | 返回用户本阶段教材概览（小学可见 8 册或高中 7 册，含各册进度、今日学习、streak） |
| `PATCH` | `/api/learning/textbooks/current` | 是 | 设置当前教材 `{ textbookId }`，关闭活动会话，触发 `textbook_selected` 埋点 |
| `GET` | `/api/learning/session` | 是 | 获取/创建会话及完整词卡数据（按用户当前教材取词），触发 `session_start` 埋点 |
| `POST` | `/api/learning/records` | 是 | 记录 `{ sessionId, wordId, score?, processData? }`，触发 `word_recorded` 埋点 |
| `POST` | `/api/learning/feedback` | 是 | 提交词条问题反馈 `{ wordId, sessionId?, items: [{ issueType, note? }] }`，支持一次多选多种问题，触发 `feedback_submitted` 埋点 |
| `GET` | `/api/learning/feedback` | 是 | 按 `issueType/status/wordId` 筛选反馈，返回 `items` 与按词聚合的 `summary` |
| `POST` | `/api/events` | 否 | 前端埋点上报，当前仅接受 `{ type: "self_test_toggled", payload: {...} }` |
| `GET` | `/api/admin/stats` | Token | 管理看板数据（dau/wau/mau/漏斗/留存/教材分布/反馈），需 `x-admin-token` header |
| `GET` | `/api/landing` | 否 | 公开着陆页数据（总词数、各册概况、品牌信息） |
| `GET` | `/api/words` | 否 | 公开词条列表分页（支持 `textbook`、`letter`、`search`、`page`、`pageSize` 查询参数） |
| `GET` | `/api/words/:id` | 否 | 公开词条详情（含 `lemma`、`ipa`、`definitions`、`senses`、`textbookTitle`） |
| `GET` | `/api/audio/:wordId` | 是 | 流式返回已下载且待审核的词条音频 |

学习会话响应的核心结构：

```json
{
  "sessionId": "...",
  "currentIndex": 0,
  "reviewCount": 0,
  "newCount": 5,
  "items": [{
    "position": 0,
    "type": "new",
    "recorded": false,
    "word": {
      "id": "...",
      "lemma": "...",
      "unit": { "id": "...", "code": "unit-1", "title": "Unit 1" },
      "ipa": "...",
      "definitions": ["n. ..."],
      "senses": [],
      "examples": [],
      "forms": [],
      "morphology": {
        "segments": [{ "part": "con", "glossZh": "共同；一起" }, { "part": "fid", "glossZh": "信任" }, { "part": "ence", "glossZh": "名词后缀：性质/状态" }],
        "glossZh": "con(共同)＋fid(信任)＋ence(名词后缀)",
        "status": "reviewed"
      },
      "mnemonic": { "textZh": "心里共同装着信任 → 信心", "status": "reviewed" },
      "formExamples": [{
        "form": "challenged", "formType": "past_tense", "partOfSpeech": "v.",
        "sentence": "Being challenged in life is inevitable.",
        "translationZh": "生活中受到挑战是不可避免的。",
        "source": { "provider": "Tatoeba", "sentenceId": 2001, "translationId": 2002,
                    "owner": "form-owner", "license": "CC BY 2.0 FR",
                    "translationOwner": "trans-owner", "translationLicense": "CC BY 2.0 FR",
                    "url": "https://tatoeba.org/en/sentences/show/2001" }
      }],
      "synonyms": [{
        "synonym": "task",
        "distinctionZh": "challenge 指具有难度的挑战；task 指一般的工作任务。",
        "status": "pending"
      }],
      "relatedWords": [{
        "lemma": "challenger", "definitionZh": "挑战者",
        "sentence": "The challenger stood ready.", "translationZh": "挑战者准备就绪。"
      }],
      "audioUrl": null,
      "imageUrl": "/images/ai-words/<word-id>.png",
      "imageAlt": "学习单词 ... 的助记图"
    }
  }]
}
```

应用定义的业务错误响应包含稳定 `code`；框架生成的校验错误可能没有同一结构。前端只把 [`frontend/src/api/client.ts`](../../../frontend/src/api/client.ts) 中列出的安全文案展示给用户，不能透传服务端异常或路径信息。

## Usage

```bash
curl -i http://localhost:3001/api/auth/me
curl -i -c /tmp/learning.cookies -H 'Content-Type: application/json' \
  -d '{"email":"user@example.com","password":"Password1"}' \
  http://localhost:3001/api/auth/login
curl -i -b /tmp/learning.cookies http://localhost:3001/api/learning/session
```

生产环境前端来源必须与 `FRONTEND_ORIGIN` 一致；跨源请求必须携带 Cookie。字段校验由 `class-validator` DTO 和全局 `ValidationPipe` 执行。

## Constraints

- 不得绕过 `/api` 前缀或改变 Cookie 名、属性和 `credentials` 约定而不更新所有客户端。
- DTO 使用白名单并禁止未知字段；新增字段必须同步更新服务端 DTO、前端类型、客户端归一化和本条目。
- 学习会话的 `items[].word.imageUrl` 仅展示 AI 生成的助记图：当 `frontend/public/images/ai-words/<word-id>.{png,jpg,webp}` 存在且二进制签名合法时返回 `/images/ai-words/<word-id>.<ext>`（目录按 mtime 热更新，loader 见 [`server/src/learning/word-image-manifest.ts`](../../../server/src/learning/word-image-manifest.ts)），否则为 `null`；`imageAlt` 相应为「学习单词 ... 的助记图」或 `null`。网络搜索图（`data/word-image-manifest.json` + `/images/network/`）与 SVG 插图（`/images/words/`）已停止返回、不再展示。词卡在揭示答案后的释义区顶部渲染 `imageUrl`（自测模式下不显示，防剧透）。
- `items[].word.morphology`（`{ segments: [{ part, glossZh }], glossZh, status } | null`）与 `items[].word.mnemonic`（`{ textZh, status } | null`）来自词库 `word_morphology`/`word_mnemonics` 表（见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)）；`status` 为 `pending` 时表示自动生成未复核。旧库缺少这两个表时服务端返回 `null`，新增字段不破坏旧客户端。
- `items[].word.formExamples`（变形词例句数组）来自新表 `word_form_examples`（[脚本](../../../scripts/capture_form_examples.py) 按词形从 Tatoeba 捕获，保留完整句/译文归属，噪音词形如 `addictedest` 已过滤）；旧库缺表或词形无匹配时为空数组。
- `items[].word.synonyms`（`{ synonym, distinctionZh, status }` 数组）来自词库 `word_synonyms` 表（[`scripts/enrich_pep_2024.py`](../../../scripts/enrich_pep_2024.py) 创建并填充人工近义词辨析，见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)）；旧库缺表时为空数组，新增字段不破坏旧客户端。
- `items[].word.relatedWords`（同根词数组）由服务端根据 `word_morphology` 的词根 segment 推导同根家族词（含各自释义与首条例句），上限 8 个；缺 morphology 表或当前词无拆解时为空数组。
- 每次会话总数上限 35，不必凑满；其中到期复习最多 30、新词最多 10。调度实现见 [`server/src/learning/scheduler.ts`](../../../server/src/learning/scheduler.ts)。
- 非生产环境会在 `items[].word` 上附加可选字段 `lastLearnedAt`（ISO 时间或 `null`）；生产环境不返回该字段，前端仅在开发构建中展示。
- 词条反馈 `items[].issueType` 仅允许 `image_mismatch`、`definition_incomplete`、`forms_incomplete`、`example_error`；同一请求可多选，服务端按问题类型去重后各写一条记录。`items[].note` 可选，最多 500 字，用于说明改进方向。默认列表筛选 `status=open`。反馈写入学习库 `word_feedback` 表，供后续按问题类型集中优化。
- 认证/学习/音频路由的受保护状态由 `AuthGuard` 决定；错误码是客户端契约，不可随意改名。
- `GET /api/learning/textbooks` 返回 `TextbookOverview`，包含用户本阶段教材（小学可见 8 册：2024 修订版 6 册 `pep-2024-3a…6a` + 旧版 `pep-primary-5b/6b`；高中 7 册）的 `TextbookSummary`（每册 `id`、`title`、`totalWords`、`learnedWords`、`progress`）以及 `currentTextbookId`、`todayLearned`、`streakDays`。旧版 `pep-primary-3a/3b/4a/4b/5a/6a` 被 `DEPRECATED_TEXTBOOKS` 隐藏（数据保留），已选旧册的用户自动映射到对应 2024 册。
- `PATCH /api/learning/textbooks/current` 接受 `{ textbookId }`，教材 ID 必须在用户阶段的可见教材中（隐藏旧册返回 `TEXTBOOK_NOT_FOUND`）；切换时关闭当前活动会话。
- `POST /api/events` 当前仅接受 `type: "self_test_toggled"`，其余事件类型由服务端在对应业务流程中自动埋点（`register`/`login`/`stage_selected`/`session_start`/`word_recorded`/`feedback_submitted`/`textbook_selected`）。
- `GET /api/admin/stats` 需 `x-admin-token` header 匹配 `ADMIN_TOKEN` 环境变量，返回 dau/wau/mau、注册→学习漏斗、次日留存、教材分布和反馈聚合；无 token 或不匹配返回 401。
- `GET /api/landing`、`GET /api/words`、`GET /api/words/:id` 是公开接口，无需认证；供 SEO 着陆页和词条详情页 SPA 渲染，也供构建期预渲染脚本 [`scripts/generate-seo-pages.mjs`](../../../scripts/generate-seo-pages.mjs) 生成静态 HTML。`landing` 的教材列表与 `totalWords`（可见册词条之和）同样过滤隐藏旧册；`GET /api/words` 的词条查询不受过滤影响（隐藏册词条仍可检索、静态页仍可访问）。
- 对外公开文档：`dist/sitemap.xml` 和 `dist/robots.txt` 由 `npm run build:seo` 生成；`robots.txt` 允许 `/` 和 `/words`，禁止 `/api/`、`/admin/`、`/learn`、`/onboarding`。

## Sources

- [`server/src/configure-app.ts`](../../../server/src/configure-app.ts)
- [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)
- [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)
- [`server/src/analytics/analytics.service.ts`](../../../server/src/analytics/analytics.service.ts)
- [`server/src/public/public.service.ts`](../../../server/src/public/public.service.ts)
- [`frontend/src/api/client.ts`](../../../frontend/src/api/client.ts)
- [`frontend/src/api/types.ts`](../../../frontend/src/api/types.ts)
- 返回索引：[`../index.md`](../index.md)
