# MeetFlow 文档与决策总账

本仓库全部用户确认锚点与活跃开发、运维及发布文档的唯一入口。进行任何架构取舍、权限/契约改动、数据库迁移或发布操作前，先核销本页；普通使用者请从根目录 [README.md](../README.md) / [README_CN.md](../README_CN.md) 开始。

## 用户确认锚点（`Authority: user-approved`）

以下为仓库所有者拍板的持久约束。严禁静默覆盖或稀释；修改前必须先摊明权衡并经明确同意。

| 领域 | 持久决策 / 锚点 | 适用范围 | 确认日期 | 权威文档 |
| --- | --- | --- | --- | --- |
| 单容器与持久化 | FastAPI + Vue 3 SPA + SQLite WAL + 内置 Worker 打包为单容器只读运行，持久化目录固定为 `-v "$PWD/data:/app/data"`。 | 运行时与部署 | 2026-07-01 | [operations.md](operations.md) |
| 服务端权限权威 | `WorkspaceAccess` 是唯一访问控制入口；前端严格依据服务端返回的 `capabilities` 与 `can_delete` 渲染操作，不自行推导权限。 | 后端 API 与前端 UI | 2026-07-15 | [collaboration.md](collaboration.md) |
| 迁移与乐观锁 | 生产库结构变更必须提供审查过的 Alembic 迁移；编辑操作必须携带 `expected_version >= 1` 并按 `409 version_conflict` 处理。 | 数据库与写接口 | 2026-07-15 | [collaboration.md](collaboration.md) |
| 受信任只读插件 | `/app/plugins` 为管理员只读挂载的受信任代码；Web UI 仅允许配置与启停，严禁上传或执行任意代码。 | 插件运行时 | 2026-07-15 | [backend/app/plugins/README.md](../backend/app/plugins/README.md) |
| CI / CD 严格分离 | `ci.yml` 仅执行测试、文档守卫与 `compose.yaml` 静态校验；容器构建、`ci-container-smoke.sh` 与多架构 GHCR 发布统一归 `release.yml`（仅正式 `v*` tag 推 `:latest`）。 | GitHub Actions | 2026-12-24 | [release.md](release.md) |

## 活跃文档路由表

仓库内全部活跃设计、契约、运维与插件文档均在此索引并给出具体阅读触发时机。

| 文档 | Status | Authority | 何时阅读（触发条件） |
| --- | --- | --- | --- |
| [development.md](development.md) | `active` | `mixed (Part I user-approved; Part II ai-derived)` | 修改后端服务、Alembic 迁移、前端主题/交互约定、本地调试或测试前阅读。 |
| [collaboration.md](collaboration.md) | `active` | `user-approved` | 修改多用户角色矩阵、`WorkspaceAccess`、`capabilities` API 契约或 `expected_version` 乐观锁前阅读。 |
| [operations.md](operations.md) | `active` | `user-approved` | 执行生产部署、反向代理 TLS 配置、SQLite 在线备份/恢复、镜像回滚或 `/app/plugins` 挂载前阅读。 |
| [release.md](release.md) | `active` | `user-approved` | 修改 CI/CD 工作流、`ci-container-smoke.sh`、容器标签规则或创建 `v*` 发布 tag 前阅读。 |
| [backend/app/plugins/README.md](../backend/app/plugins/README.md) | `active` | `user-approved` | 修改插件 manifest v1/v2 能力声明、outbox 事件重试、Exporter 沙箱或上下文边界前阅读。 |
| [plugins/ai-work-assistant/README.md](../plugins/ai-work-assistant/README.md) | `active` | `ai-derived` | 调整内置 AI 工作助手插件配置、上下文构造或标签语法前阅读。 |
