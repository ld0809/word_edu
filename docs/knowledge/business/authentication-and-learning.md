# 认证与学习业务规则
用户通过验证码注册或密码登录，获得 HTTP-only 会话后选择学习阶段（小学/高中）和教材册别，再按间隔重复调度学习词条；学习和交互过程由埋点分析跟踪。

## Architecture

- 认证由 [`server/src/auth/auth.controller.ts`](../../../server/src/auth/auth.controller.ts)、[`server/src/auth/auth.service.ts`](../../../server/src/auth/auth.service.ts) 和 [`server/src/auth/auth.guard.ts`](../../../server/src/auth/auth.guard.ts) 组成。
- 会话令牌只以哈希写入学习库 `sessions` 表，客户端 Cookie 名为 `learning_session`；默认有效期 30 天。
- `users.learning_stage` 支持 `elementary/middle/high` 类型，当前产品接受 `elementary`（小学）、`middle`（初中）与 `high`（高中）；阶段白名单为 `SUPPORTED_STAGES`（见 [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)），阶段更新由 [`server/src/users/users.controller.ts`](../../../server/src/users/users.controller.ts) 强制校验。
- `users.current_textbook_id` 记录用户当前选择的教材册别（默认 `pep-2019-b1`）；选册由 `PATCH /api/learning/textbooks/current` 触发，切换时关闭当前活动会话。教材常量和辅助函数见 [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)；服务端通过 `textbookStage()` 按用户阶段过滤教材（小学 → `pep-primary-*` 8 册 + `pep-2024-3a`..`6a` 6 册，初中 → `pep-2024-7a`..`9b` 6 册 2198 词条，高中 → `pep-2019-*` 7 册），跨阶段选册返回 `TEXTBOOK_NOT_FOUND`。
- 新用户 Onboarding 三步引导：注册 → 阶段选择（`/onboarding/stage`）→ 选册（`/onboarding/book`）→ 学习首页（`/learn`）；阶段选完后自动跳转选册页。

学习调度位于 [`server/src/learning/scheduler.ts`](../../../server/src/learning/scheduler.ts)，会话和记录事务位于 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)：

1. 复习间隔按学习次数使用 1、3、7、14、30 天，并优先选择到期复习。
2. 仍有空位时，从用户当前教材的未学习词条所属 unit 中随机选择一个 unit，再按 `display_order` 稳定取新词。
3. 每次会话总数上限 35，且不必凑满：到期复习最多 30、新词最多 10；复习项按到期时间、词条 ID 稳定排序。
4. 取词时先从词库预加载 word→textbook 映射（`wordTextbookIndex`），在 JS 层按用户当前教材过滤学习库的 history，**不使用跨库 SQL JOIN**。
5. 记录必须按会话当前位置顺序提交；最后一项记录后会话完成，重复提交保持幂等。
6. 学习页可对当前词提交内容问题反馈；反馈写入学习库 `word_feedback`，按问题类型筛选后用于集中优化。
7. 非生产环境（`NODE_ENV !== 'production'`）会话词卡会附带 `lastLearnedAt`，供本地调试展示上次学习时间；生产环境不返回该字段。

埋点分析位于 [`server/src/analytics/analytics.service.ts`](../../../server/src/analytics/analytics.service.ts)：

1. `events` 表记录 8 类事件：`register`（注册）、`login`（登录）、`stage_selected`（阶段选择）、`session_start`（会话开始）、`word_recorded`（词条记录）、`self_test_toggled`（自测开关）、`feedback_submitted`（反馈提交）、`textbook_selected`（教材切换）。
2. `track()` 方法 try/catch 吞错，不阻塞主业务流程；埋点失败不影响学习和认证。
3. `stats()` 返回 dau/wau/mau、注册→学习漏斗、次日留存、教材分布和反馈聚合。
4. 管理接口 `GET /api/admin/stats` 通过 `x-admin-token` header 与 `ADMIN_TOKEN` 环境变量校验，无 token 或不匹配返回 401。

## API

- `POST /api/auth/verification-codes`：申请注册验证码。
- `POST /api/auth/register`：提交邮箱、8-128 位且含字母数字的密码和 6 位验证码，成功后写入会话 Cookie，触发 `register` 埋点。
- `POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/me`：登录（触发 `login` 埋点）、注销和恢复当前用户。
- `PATCH /api/users/me/stage`：接受 `{ "stage": "elementary" | "high" }`，触发 `stage_selected` 埋点；`middle` 返回 `STAGE_NOT_SUPPORTED`。
- `GET /api/learning/textbooks`：返回**用户本阶段**教材概览（小学 8 册或高中 7 册，含各册进度、今日学习、streak 连续天数）。
- `PATCH /api/learning/textbooks/current`：设置当前教材 `{ "textbookId": "pep-2019-b2" }`，关闭活动会话，触发 `textbook_selected` 埋点。
- `GET /api/learning/session`：获取或创建当前用户的活动会话（按用户当前教材取词），触发 `session_start` 埋点。
- `POST /api/learning/records`：提交 `{ sessionId, wordId, score?, processData? }`，返回进度和完成状态，触发 `word_recorded` 埋点。
- `POST /api/learning/feedback`：提交 `{ wordId, sessionId?, items: [{ issueType, note? }] }`，支持一次多选；`issueType` 为 `image_mismatch | definition_incomplete | forms_incomplete | example_error`，`note` 可选说明改进方向。触发 `feedback_submitted` 埋点。
- `GET /api/learning/feedback`：按 `issueType`、`status`（默认 `open`）、`wordId` 筛选反馈，返回明细 `items` 与按词聚合 `summary`。
- `POST /api/events`：前端埋点上报，当前仅接受 `{ type: "self_test_toggled", payload: {...} }`。
- `GET /api/admin/stats`：管理看板数据，需 `x-admin-token` header 匹配 `ADMIN_TOKEN` 环境变量。

完整请求/响应结构见 [`../public/api-contract.md`](../public/api-contract.md)。

## Usage

- 未选择阶段时学习接口返回 `LEARNING_STAGE_REQUIRED`；非支持阶段（当前仅 `middle`）返回 `STAGE_NOT_SUPPORTED`。
- 用户首次注册后进入 Onboarding：阶段选择页选择 `elementary`（小学）或 `high`（高中）后跳转选册页 `/onboarding/book`，选册页只展示本阶段教材，选册后跳转学习首页 `/learn`。
- 学习首页 `GET /api/learning/textbooks` 返回本阶段教材进度概览（每册已学/总词数、今日学习词数、streak 连续天数），用户可在学习首页切换教材。
- 切换教材时关闭当前活动会话（防止跨册混合），新会话按新教材取词。
- 没有到期复习或未学习词时返回 `NO_WORDS_AVAILABLE`，前端展示空状态并引导切换教材（`ApiError.details` 含下一册信息）。
- 登录失败按邮箱 15 分钟 5 次、IP 15 分钟 20 次节流；验证码 10 分钟有效、最多 5 次尝试、60 秒后才能重发，并按邮箱/IP 1 小时窗口节流。
- 开发环境验证码响应会带 `developmentCode`（注册页直接回显），且**不调用邮件发送器**——即使 .env 配置了 SMTP 也不会真正发信；生产环境必须配置发送器，不能把验证码写入日志或知识库。
- 学习页首次完成会话时显示庆祝信息（TrophyOutlined 图标）。

## Constraints

- 受保护接口必须经过 `AuthGuard`；不能用请求体中的用户 ID 代替会话身份。
- 会话 Cookie 必须是 `httpOnly`、`sameSite=lax`，生产环境 `secure=true`；注销需同时失效服务端会话和清理 Cookie。
- 学习记录只能写入当前用户自己的会话和当前项；越序、跨用户或未知词条必须拒绝。
- 埋点 `track()` 必须 try/catch 吞错，不得阻塞主业务流程；管理看板接口必须校验 `x-admin-token`。
- 修改间隔、节流、阶段、教材选择或状态码时，必须同步更新 API 条目、前端安全错误映射和测试。

## Sources

- [`server/src/auth/auth.constants.ts`](../../../server/src/auth/auth.constants.ts)
- [`server/src/auth/auth.service.ts`](../../../server/src/auth/auth.service.ts)
- [`server/src/learning/scheduler.ts`](../../../server/src/learning/scheduler.ts)
- [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)
- [`server/src/learning/textbooks.ts`](../../../server/src/learning/textbooks.ts)
- [`server/src/analytics/analytics.service.ts`](../../../server/src/analytics/analytics.service.ts)
- 返回索引：[`../index.md`](../index.md)
