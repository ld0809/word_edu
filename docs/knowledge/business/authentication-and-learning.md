# 认证与学习业务规则
用户通过验证码注册或密码登录，获得 HTTP-only 会话后选择高中阶段，再按间隔重复调度学习词条。

## Architecture

- 认证由 [`server/src/auth/auth.controller.ts`](../../../server/src/auth/auth.controller.ts)、[`server/src/auth/auth.service.ts`](../../../server/src/auth/auth.service.ts) 和 [`server/src/auth/auth.guard.ts`](../../../server/src/auth/auth.guard.ts) 组成。
- 会话令牌只以哈希写入学习库 `sessions` 表，客户端 Cookie 名为 `learning_session`；默认有效期 30 天。
- `users.learning_stage` 支持 `elementary/middle/high` 类型，但当前产品只接受 `high`；阶段更新由 [`server/src/users/users.controller.ts`](../../../server/src/users/users.controller.ts) 强制校验。

学习调度位于 [`server/src/learning/scheduler.ts`](../../../server/src/learning/scheduler.ts)，会话和记录事务位于 [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)：

1. 复习间隔按学习次数使用 1、3、7、14、30 天，并优先选择到期复习。
2. 仍有空位时，从未学习词条所属 unit 中随机选择一个 unit，再按 `display_order` 稳定取新词。
3. 每次会话总数上限 35，且不必凑满：到期复习最多 30、新词最多 10；复习项按到期时间、词条 ID 稳定排序。
4. 记录必须按会话当前位置顺序提交；最后一项记录后会话完成，重复提交保持幂等。
5. 学习页可对当前词提交内容问题反馈；反馈写入学习库 `word_feedback`，按问题类型筛选后用于集中优化。
6. 非生产环境（`NODE_ENV !== 'production'`）会话词卡会附带 `lastLearnedAt`，供本地调试展示上次学习时间；生产环境不返回该字段。

## API

- `POST /api/auth/verification-codes`：申请注册验证码。
- `POST /api/auth/register`：提交邮箱、8-128 位且含字母数字的密码和 6 位验证码，成功后写入会话 Cookie。
- `POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/me`：登录、注销和恢复当前用户。
- `PATCH /api/users/me/stage`：当前只接受 `{ "stage": "high" }`。
- `GET /api/learning/session`：获取或创建当前用户的活动会话。
- `POST /api/learning/records`：提交 `{ sessionId, wordId, score?, processData? }`，返回进度和完成状态。
- `POST /api/learning/feedback`：提交 `{ wordId, sessionId?, items: [{ issueType, note? }] }`，支持一次多选；`issueType` 为 `image_mismatch | definition_incomplete | forms_incomplete | example_error`，`note` 可选说明改进方向。
- `GET /api/learning/feedback`：按 `issueType`、`status`（默认 `open`）、`wordId` 筛选反馈，返回明细 `items` 与按词聚合 `summary`。

完整请求/响应结构见 [`../public/api-contract.md`](../public/api-contract.md)。

## Usage

- 未选择阶段时学习接口返回 `LEARNING_STAGE_REQUIRED`；非高中阶段返回 `STAGE_NOT_SUPPORTED`。
- 没有到期复习或未学习词时返回 `NO_WORDS_AVAILABLE`，前端展示空状态而不是错误栈。
- 登录失败按邮箱 15 分钟 5 次、IP 15 分钟 20 次节流；验证码 10 分钟有效、最多 5 次尝试、60 秒后才能重发，并按邮箱/IP 1 小时窗口节流。
- 开发环境验证码响应会带 `developmentCode`，生产环境必须配置发送器，不能把验证码写入日志或知识库。

## Constraints

- 受保护接口必须经过 `AuthGuard`；不能用请求体中的用户 ID 代替会话身份。
- 会话 Cookie 必须是 `httpOnly`、`sameSite=lax`，生产环境 `secure=true`；注销需同时失效服务端会话和清理 Cookie。
- 学习记录只能写入当前用户自己的会话和当前项；越序、跨用户或未知词条必须拒绝。
- 修改间隔、节流、阶段或状态码时，必须同步更新 API 条目、前端安全错误映射和测试。

## Sources

- [`server/src/auth/auth.constants.ts`](../../../server/src/auth/auth.constants.ts)
- [`server/src/auth/auth.service.ts`](../../../server/src/auth/auth.service.ts)
- [`server/src/learning/scheduler.ts`](../../../server/src/learning/scheduler.ts)
- [`server/src/learning/learning.service.ts`](../../../server/src/learning/learning.service.ts)
- 返回索引：[`../index.md`](../index.md)
