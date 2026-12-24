# MeetFlow Agent Instructions

本文件面向在此仓库中工作的 agent。使用者文档在根目录 [README.md](README.md) / [README_CN.md](README_CN.md)；所有持久用户锚点与开发/运维文档从 [docs/README.md](docs/README.md) 开始。

## Read first & Upward Check

1. **决策与文档总账**：先阅读 [docs/README.md](docs/README.md)（包含全部 `Authority: user-approved` 用户锚点与文档阅读触发条件），再按任务进入对应 Layer 3 文档。
2. **上层 / 伞形工作区检查**：基于目录的规则加载器会在 `.git` 边界停止；进行跨仓联调、部署编排或发布前，先执行 `git rev-parse --show-superproject-working-tree`（或向上检查父目录）确认是否存在上层 `AGENTS.md`。
3. 修改已有行为前，阅读相关的当前实现、测试和最近提交；工作区存在无关未提交改动时，仅暂存与提交本任务文件。

## Repository rules

- MeetFlow 是 Vue 3/Vite 前端和 FastAPI/SQLAlchemy 后端组成的单个服务，SQLite、附件和容器内备份依赖持久化数据目录（`-v "$PWD/data:/app/data"`）。
- 公开镜像默认启动方式是复制 `.env.example` 为 `.env` 后使用 `docker run --env-file .env` 启动；命令行 `-e` 仅用于临时覆盖单项。
- 严禁提交 `.env`、真实账号密码、`APP_SECRET_KEY`、插件 API Key、`data/`、备份或 GHCR 凭据。
- 对生产数据库字段或结构的变更必须包含 Alembic 迁移；严禁用临时建表逻辑替代迁移。
- 外部 `/app/plugins` 挂载必须是受信任代码且只读；插件网页配置不得被扩展为上传或运行任意代码的机制。
- 严格区分 CI 与 CD：`ci.yml` 仅执行快检、文档守卫与 `docker compose -f compose.yaml config -q`；镜像构建、容器冒烟与多架构发布均在 `release.yml`（详见 [docs/release.md](docs/release.md)）。
- 所有受追踪 `docs/*.md` 与 `backend/app/plugins/README.md` 必须在首 10 行声明 `Status:` 与 `Authority:` 并在 [docs/README.md](docs/README.md) 中索引。

## Verification

按改动范围运行验证，并在报告中给出实际命令和结果：

```bash
.venv/bin/python -m pytest -q
npm --prefix frontend test
npm --prefix frontend run build
python3 scripts/check_docs_architecture.py
docker compose -f compose.yaml config -q
```

改动 Dockerfile、容器启动脚本或发布工作流时，遵循 [docs/release.md](docs/release.md) 的容器 smoke 说明。修改 Markdown 时检查本地链接和目标文件的 `git diff --check`。
