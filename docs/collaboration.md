# MeetFlow 多用户协同与权限契约

> Status: active | Authority: user-approved

本文记录项目工作区访问边界、服务端能力推导、以及项目进展乐观并发控制的当前实现契约。

## 1. 角色与能力矩阵

项目是工作区访问边界，所有判断均以当前数据库状态为准（移出项目后立即生效；管理员不受项目成员关系限制）：

| 身份 | 查看项目及项目级资源 | 修改项目资料/成员、删除项目 | 创建或修改会议、系列、议题、产出、附件、进展 | 查看单场受邀会议 | 在受邀会议评论 |
| --- | --- | --- | --- | --- | --- |
| `admin` | 是 | 是 | 是 | 是 | 是 |
| 项目负责人（`lead_user_id`） | 是 | 是 | 是 | 是 | 是 |
| `ProjectMember(role=member)` | 是 | 否 | 是 | 是 | 是 |
| `ProjectMember(role=stakeholder)` | 是 | 否 | 否 | 是 | 否 |
| 非项目成员但为该会议参与人 | 否 | 否 | 否 | 是（仅该场会议及材料/评论） | 是（仅该场会议） |
| 其他已启用账号 | 否 | 否 | 否 | 否 | 否 |

## 2. 可见性与写入边界

- **列表过滤与直接访问隔离**：`/api/projects`（及 `/api/v1/projects`）仅返回当前用户可见项目；使用已知资源 ID 直接访问不可见项目或附属资源返回 `403` 及稳定错误码（`project_view_forbidden`、`project_contribution_forbidden`、`project_management_forbidden`、`meeting_comment_forbidden`），不泄露业务内容。
- **创建者自动加入**：任意已启用账号可创建新项目，服务端自动将创建者纳入项目成员。
- **作者约束**：编辑/删除项目进展、附件或评论时，在工作区能力校验之后仍保留“仅作者本人或管理员可操作”的约束。
- **个人通知范围**：个人 attention 与 inbox 共享同一工作区访问范围；权限撤销后，既有私有项目通知不再出现在列表、增量、未读数或已读命令中。

## 3. 服务端集中访问策略

`backend/app/projects/access.py` 中的 `WorkspaceAccess` 是唯一的访问判定入口，供所有公开服务与路由适配层调用：

- `require_project_view` / `require_project_contribute` / `require_project_manage`
- `require_meeting_view` / `require_meeting_contribute` / `require_meeting_comment`
- `project_capabilities(project, actor)` 与 `meeting_capabilities(meeting, actor)`
- `visible_project_ids(actor)`

内部调度器与同一事务内的纯领域辅助方法不直接处理 HTTP actor 校验，仅由已通过边界校验的服务调用。

## 4. `capabilities` API 契约

项目详情和会议详情均由服务端返回能力对象，前端必须据此控制操作入口，不得从登录角色或成员列表自行推导权限：

```json
{
  "capabilities": {
    "can_manage": false,
    "can_contribute": true,
    "can_comment": true
  }
}
```

附件响应额外包含逐项 `can_delete`，同时反映贡献能力与作者/管理员约束。

## 5. 乐观并发控制（`expected_version`）

`Project`、`Meeting`、`AgendaItem`、`Comment` 及 `ProjectUpdate` 均配置 SQLAlchemy `version_id_col`（`ProjectUpdate.version` 与 `project_members.user_id` 索引由 Alembic 迁移 `0009` 交付）：

- 编辑请求必须提交 `expected_version >= 1`（缺失返回 `422`）。
- 并发覆盖触发 `StaleDataError` 时回滚事务，经 `backend/app/domain/versioning.py::resolve_stale` 返回统一 `409 version_conflict`：

```json
{
  "error": {
    "code": "version_conflict",
    "details": {
      "expected_version": 1,
      "actual_version": 2
    }
  }
}
```

客户端收到 `409` 时应提示用户刷新或进入版本冲突处理流程，服务端不做静默覆盖。
