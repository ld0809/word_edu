# 本地开发与验证
本项目使用 Node.js/npm 运行前后端，使用 Python 运行词库脚本，SQLite 文件作为本地持久化边界。

## Architecture

- 前端开发服务器默认监听所有网卡（`host: true`）的 `5173`，本机可用 `http://localhost:5173`，局域网可用 `http://<本机IP>:5173`；NestJS API 默认 `http://0.0.0.0:3001`。联合命令由 [`package.json`](../../../package.json) 的 `dev:all` 提供，前端脚本以 `frontend/` 为项目根。
- 默认路径由 [`server/src/app-options.ts`](../../../server/src/app-options.ts) 解析：学习库 `db/learning_app.sqlite`、词库 `db/pep_senior_high_english.sqlite`、新用户默认教材 `pep-2019-b1`（`VOCABULARY_TEXTBOOK_ID`，小学 14 册（旧版 8 册 + 2024 修订版 6 册）与高中 7 册已全部开放，此值仅作为新用户初始教材）、音频根目录 `data/audio`、管理看板 token `ADMIN_TOKEN`（可选，用于 `GET /api/admin/stats` 的 `x-admin-token` 校验）；完整模板见 [`.env.example`](../../../.env.example)。
- 测试分为 `frontend/` 中的 Vitest 前端、`server/` 中的 NestJS/Vitest 服务端和 Python `unittest` 数据管线。

## API

开发环境前端应访问 `/api` 相对路径，Vite 代理到本机 `127.0.0.1:3001`；因此用局域网 IP 打开前端时，API 仍走同源代理，不依赖浏览器直连 3001。开发环境 CORS 默认允许 localhost 与私有网段来源（如 `http://172.28.1.188:5173`）；生产必须把 `FRONTEND_ORIGIN` 设为精确浏览器源。健康验证可从 `GET /api/auth/me` 开始，它在无 Cookie 时应返回认证错误而不是泄露内部信息。

环境变量包括 `PORT`、`FRONTEND_ORIGIN`、`NODE_ENV`、`TRUST_PROXY_HOPS`、三个数据库/音频路径变量（`VOCABULARY_DB_PATH`、`LEARNING_DB_PATH`、`AUDIO_ROOT`）、新用户默认教材变量 `VOCABULARY_TEXTBOOK_ID`（默认 `pep-2019-b1`，小学 14 册（旧版 8 册 + 2024 修订版 6 册）与高中 7 册已全部开放，此值仅作为新用户初始教材）、管理看板 token `ADMIN_TOKEN`（可选，用于 `GET /api/admin/stats` 校验），以及生产验证码邮件所需的 `SMTP_HOST`、`SMTP_PORT`、`SMTP_SECURE`、`SMTP_USER`、`SMTP_PASSWORD`、`SMTP_FROM`；生产环境必须成组配置这六项 SMTP 变量。两个可选项：`SMTP_REQUIRE_TLS`（`true`/`false`，为 `true` 时对 nodemailer 启用 `requireTLS` 强制 STARTTLS 升级，隐式 TLS 的 465 端口保持 `false`）和 `SMTP_VERIFY_SUBJECT`（验证码邮件主题，未配置时回退到 `高中英语学习验证码`）。

## Usage

常用命令：

```bash
npm install
npm run dev:all
npm run lint
npm run typecheck
npm test
npm run test:server
npm run build:all
npm run build:seo
npm run db:test
npm run db:images
npm run db:images:check
npm run db:images:network
npm run db:images:network:check
npm run db:memory-aids
npm run db:form-examples
npm run db:feedback
npm run db:check
```

数据重建顺序和来源清单见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)。文档-only 变更至少检查 Markdown 相对链接；跨模块代码变更应运行 lint、类型检查、相关测试和构建。

`npm run build:seo` 运行 [`scripts/generate-seo-pages.mjs`](../../../scripts/generate-seo-pages.mjs)，以 `dist/index.html` 为模板，从词库读取全部词条，为每个词生成 `dist/words/<id>/index.html`（含 title/description/og/JSON-LD），并生成 `dist/sitemap.xml`（首页 + `/words` + 全部词条页）和 `dist/robots.txt`（允许 `/` 和 `/words`，禁止 `/api/`、`/admin/`、`/learn`、`/onboarding`）。可通过 `--base-url` 指定站点 URL（默认 `https://word.vipke888.com`），通过 `--db` 指定词库路径。前置条件：`npm run build` 已产出 `dist/index.html`。

`npm run db:memory-aids` 运行 `python3 scripts/enrich_memory_aids.py` 生成构词拆解与中文助记（人工种子 `reviewed`、自动拆分 `pending`，幂等可重复运行），回归测试位于 `scripts/test_memory_aids.py` 并已纳入 `npm run db:test`。构词/助记只作为词卡展示数据，不影响学习调度；自动生成行必须保持 pending 待复核。

调整逐词图片后，先运行 `npm run db:images` 写入 SVG 回退并用 `npm run db:images:check` 验证覆盖率；随后运行 `npm run db:images:network` 写入由 Wikimedia Commons、Bing 图片搜索和 Flickr/LoremFlickr 多候选择优后的网络图片缓存和来源清单，并用 `npm run db:images:network:check` 严格验证每个词的缓存路径、位图签名、来源字段和词条映射。API 会按清单 mtime 热更新图片映射，无需仅为重抓图片而重启；只有传入 `npm run db:images:network -- --replace` 才会重搜和替换已有有效图片，也可用 `--word=<lemma|wordId>` 限定词条。完整管线见 [`../data/vocabulary-pipeline.md`](../data/vocabulary-pipeline.md)。

学习页提交的词条问题反馈保存在 `db/learning_app.sqlite` 的 `word_feedback` 表。可用 `npm run db:feedback` 或 `npm run db:feedback -- --issueType=image_mismatch` 按类型筛选待优化词条。

## Constraints

- 不要提交 `db/learning_app.sqlite-wal`、`db/learning_app.sqlite-shm`、验证码、Cookie、令牌或本机浏览器状态；开发数据库属于运行时状态。
- 生产启动必须提供验证码发送器和安全 Cookie 环境；开发环境的 `developmentCode` 只用于本地测试。
- 修改 `LEARNING_DB_PATH`、`VOCABULARY_DB_PATH`、`VOCABULARY_TEXTBOOK_ID` 或 `AUDIO_ROOT` 后必须确认路径权限、存在性和音频路径越界校验仍通过。
- 发布或合并前，应以 `npm run db:check` 的报告为数据门禁，并确认所有知识条目链接存在；不要把 pending 数据当作已审核内容。
- 不得只复制网络图片文件而遗漏 `data/word-image-manifest.json`；删除或替换缓存时，必须保留更新后的来源、作者、许可和 `pending_review` 审核状态。

## Production

生产部署到 `https://word.vipke888.com`，沿用与 aitodo 项目一致的 releases + `current` 软链 + root pm2 + nginx + Let's Encrypt 模式。服务器 `118.89.115.242`，登录用户 `ubuntu`（免密 sudo），SSH 密钥 `~/.ssh/aitodo.pem`；node/pm2 由 root 运行（pm2 v6，node `/usr/local/bin/node`）。Git 仓库为 `https://github.com/ld0809/word_edu.git`。

目录拓扑（`/opt/word_edu`，ubuntu 拥有，pm2 以 root 读写）：

- `releases/<时间戳>/`：每次发布的代码与构建产物（`dist/`、`dist-server/`），由 [`scripts/deploy-release.sh`](../../../scripts/deploy-release.sh) 从本地 rsync 工作树后构建。每个 release 内建 `data` → `$APP_ROOT/data` 软链，使工作树根相对的数据读取（如图片清单 `data/word-image-manifest.json`）能解析到 release 外的持久目录。
- `current` → 某个 release 的软链。
- `configs_backup/.env`：生产环境变量（持久，不在 git，权限 600）。
- `db/`：持久数据库，release 外，跨发布保留——词库 `pep_senior_high_english.sqlite`（只读种子，由本地同步）、学习库 `learning_app.sqlite`（运行时，首次启动自动建表）。
- `data/audio/`、`data/word-image-manifest.json`：持久音频与图片清单，release 外。音频由生产 `.env` 的 `AUDIO_ROOT` 直接指向 `/opt/word_edu/data/audio`；图片清单无 env 覆盖，靠各 release 的 `data` 软链（见上）解析。
- `logs/`。

进程与入口：pm2 应用名 `word-edu-backend`，以 root 运行 `dist-server/main.js`，监听 `127.0.0.1:3001`（仅本机，对外由 nginx 反代）。构建命令为 `npm run build:server`（→ `dist-server/`）+ `npm run build`（→ `dist/`）。

nginx：`/etc/nginx/sites-enabled/word_edu`，`server_name word.vipke888.com`，`root /opt/word_edu/current/dist`，`location /api/` 反代 `http://127.0.0.1:3001`，`location /` 走 `try_files $uri /index.html`；443 SSL 由 Let's Encrypt 签发（证书 `/etc/letsencrypt/live/word.vipke888.com/`，自动续期），80 段 301 跳转 https。健康探针为 `GET /api/auth/me`，未登录应返回 401（`AUTHENTICATION_REQUIRED`）。

生产 `.env`（`configs_backup/.env`）：`PORT=3001`、`NODE_ENV=production`、`FRONTEND_ORIGIN=https://word.vipke888.com`、`TRUST_PROXY_HOPS=1`、`VOCABULARY_DB_PATH`/`LEARNING_DB_PATH`/`AUDIO_ROOT` 指向 `/opt/word_edu/{db,data}` 持久路径，SMTP 六项必填 + 可选 `SMTP_REQUIRE_TLS`/`SMTP_VERIFY_SUBJECT`（见上节）。`VOCABULARY_TEXTBOOK_ID` 不配置时默认 `pep-2019-b1`，仅作为新用户初始教材（小学 14 册（旧版 8 册 + 2024 修订版 6 册）与高中 7 册均已开放，用户可在学习首页按阶段切换）。`ADMIN_TOKEN` 可选，配置后 `GET /api/admin/stats` 需 `x-admin-token` header 匹配此值。

部署与同步脚本（均在 `scripts/`）：

```bash
npm run build:all              # 本地验证可构建
npm run build:seo              # 生成 SEO 静态词条页 + sitemap.xml + robots.txt（前置 build:all）
./scripts/deploy-release.sh    # push + 本地 rsync 工作树到新 release（--link-dest 上一版 release：未变化文件服务器端硬链接复用，只传变化文件，日常部署约 1 分钟；无上一版时全量约 22 分钟）+ 按 package.json 版本复用 node_modules（无上一版则服务器 npm ci 构建原生模块）+ 构建 + 切 current 软链 + 建 release 内 data 软链 + pm2 restart + 健康探针，失败自动回滚上一版
./scripts/rollback-release.sh  # 手动回滚：切 current 软链到上一 release（或 --target 指定）+ pm2 restart + 健康探针，探针失败自动切回原 current；--dry-run 只解析目标不切换。只动 release 软链，不碰 db/data 持久数据
./scripts/restart-production.sh # 仅 pm2 restart + 健康探针
./scripts/sync-local-data.sh    # rsync 本地词库 DB + data/audio + word-image-manifest.json 到 /opt/word_edu/{db,data}；同步前会在生产 /opt/word_edu/db/ 生成时间戳备份并保留最近 N 份，同步后校验远程词库 sha256 与本地一致，学习库为运行时数据绝不同步
```

`node_modules` 复用策略：首部署在服务器 `npm ci` 安装（构建 better-sqlite3 等 linux 原生模块）；后续若 `package.json` 版本不变，部署脚本从上一 release 复用 `node_modules`，跳过安装。代码经本地 rsync 传输（GitHub codeload 从国内服务器不可靠，故不走 tarball 下载）；存在上一 release 时 rsync 以其为 `--link-dest`，未变化文件（如 `frontend/public/images/` 约 640M 图片）在服务器端硬链接复用不重传——因此 **release 构建完成后视为只读**，禁止原地修改其中文件（会通过共享 inode 波及其他 release）。`.env`、`.omc/`、`artifacts/` 已 gitignore 且从历史清除；`node_modules/`、`dist/`、`dist-server/`、`db/`、`data/` 不随 rsync 传输（release 内 `data` 由部署脚本建软链，见上）。

回滚语义：`deploy-release.sh` 在健康探针失败时自动回滚到上一 release；`rollback-release.sh` 提供手动回滚（默认上一 release，或 `--target <release目录名/绝对路径>` 指定任意历史 release）。代码回滚不涉及 `db/`（词库在 release 外持久，新表对旧代码是前向兼容的——服务端对缺失的记忆辅助表返回 `null`）；若需回退词库数据本身，用 `sync-local-data.sh` 重传本地 DB（其内置时间戳备份可找回线上旧 DB）。

## Sources

- [`package.json`](../../../package.json)
- [`server/src/app-options.ts`](../../../server/src/app-options.ts)
- [`server/src/main.ts`](../../../server/src/main.ts)
- [`scripts/generate-seo-pages.mjs`](../../../scripts/generate-seo-pages.mjs)
- [`scripts/check_pep_database.py`](../../../scripts/check_pep_database.py)
- 返回索引：[`../index.md`](../index.md)
