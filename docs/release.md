# MeetFlow 发布指南

> Status: active | Authority: user-approved

本文面向维护 GitHub 仓库、发布公共镜像或修改 CI 的开发者和 agent。服务器更新和回滚请阅读[运维指南](operations.md)，普通使用者的启动方式在根目录[README](../README.md)。

## 持续集成

`.github/workflows/ci.yml` 在推送到 `main` 和所有 Pull Request 上运行。它只执行快速、确定性的代码与配置检查，不构建或推送容器镜像：

- 后端完整测试与 Python 字节码编译检查；
- 前端依赖安装、测试与生产构建；
- 文档四层架构守卫（`python3 scripts/check_docs_architecture.py`）与 `docker compose -f compose.yaml config -q` 静态配置校验。

后端与前端测试步骤由可复用工作流 `.github/workflows/test-backend.yml` 和 `test-frontend.yml` 提供；`ci.yml` 与发布工作流共用这两份定义，避免测试命令分叉。修改测试步骤时只需改对应可复用工作流。

`ci.yml` 不支持手动派发。需要测试未发布提交时，推送 `main` 或创建 Pull Request；需要验证容器镜像构建与只读冒烟时，手动触发 `.github/workflows/release.yml`（`workflow_dispatch` dry-run）。

## 发布镜像

`.github/workflows/release.yml` 在 `v*` tag 推送或手动 `workflow_dispatch` 时启动：

- **手动 `workflow_dispatch`（dry-run）**：运行前后端完整测试后，本地构建单架构冒烟镜像 `meetflow:release-smoke` 并执行 `scripts/ci-container-smoke.sh`（检查镜像默认环境变量、只读根文件系统启动、健康接口与宿主机绑定 SQLite 持久化），不登录 GHCR、不推送镜像也不创建 Release。
- **`v*` tag 推送（正式/预发布）**：首先校验 tag 是带 `v` 前缀的 SemVer（可带预发布后缀），并与 `pyproject.toml` 的 `version` 严格对应（`v0.3.0` 对应 `0.3.0`，预发布可用 `v0.3.0-rc.1`），随后运行前后端测试，并在多架构推送前先执行本地构建与 `scripts/ci-container-smoke.sh` 容器冒烟。

发布 tag 必须指向 `main` 历史中的提交。GitHub 的 `main` 保护规则负责要求 PR 与 CI；发布工作流还会拉取 `main` 并拒绝任何不在该历史中的 tag，因此不能从未合并的功能分支发布镜像。

通过测试后，工作流使用 QEMU 和 Buildx 将公开镜像发布到 `ghcr.io/mcocdaa/meetflow`，目标是 `linux/amd64` 和 `linux/arm64`。发布过程附带构建来源证明（provenance）与 SBOM，它们附着在 OCI 镜像上。

镜像推送成功后，工作流会创建或更新同名 GitHub Release，正文包含不可变镜像地址（精确 digest）、平台、证明类型和拉取命令。需要按 digest 精确拉取时，使用：

```bash
docker pull ghcr.io/mcocdaa/meetflow@sha256:<digest>
```

GitHub Actions 只发布镜像和 GitHub Release，不会连接或更新生产服务器；服务器仍由运维人员按[运维指南](operations.md)手动拉取、备份、替换并检查健康状态。

稳定标签例如 `v1.4.2` 会创建：

```text
ghcr.io/mcocdaa/meetflow:v1.4.2
ghcr.io/mcocdaa/meetflow:1.4.2
ghcr.io/mcocdaa/meetflow:1.4
ghcr.io/mcocdaa/meetflow:latest
ghcr.io/mcocdaa/meetflow:sha-<short-commit>
```

预发布标签如 `v1.4.2-rc.1` 不会推进 `latest` 或 `1.4`，但仍会发布该 tag 和 SHA 标签。镜像为公开包，服务器拉取不需要 `docker login ghcr.io`。

创建发布 tag：

```bash
git tag vX.Y.Z
git push origin vX.Y.Z
```

不要把无效 tag、真实密钥或 GHCR 凭据写入仓库。发布工作流使用 GitHub 提供的 `GITHUB_TOKEN` 进行 GHCR 登录。

## 发布前检查清单

1. 确认 `main` 已包含要发布的提交，并且该提交对应的 CI 成功；tag 必须直接指向该历史中的提交。
2. 确认版本号符合带 `v` 前缀的 SemVer，稳定版本不带预发布后缀。
3. 确认用户 README 和相关 `docs/` 页面反映了这次可见的部署、配置或发布行为。
4. 推送 tag 后，在 GitHub Actions 中确认 `Publish container` job 成功，并检查 GitHub Release 正文中的 digest、镜像地址与拉取命令。
5. 在目标架构的服务器上拉取精确 `vX.Y.Z` 镜像，并按[运维指南](operations.md)保留同一个 `./data/` 与 `APP_SECRET_KEY` 启动和检查健康接口。
