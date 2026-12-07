# [负责人：周世航 | 权限纯函数层（FastAPI 版）]
"""权限判定（app/permissions.py）

两层权限模型保持不变：
- 接口层（粗粒度）：FastAPI 依赖 require_login / require_roles(...)（见 app/deps.py），
  回答“这个人能不能调这个接口”；
- 对象层（细粒度）：本文件的 can_xxx(user, project) 纯函数，返回 bool，不直接 abort，
  由服务层决定抛 403（越权）/ 404（防探测）/ 409（状态冲突）。

本文件在 Flask → FastAPI 重构中只删除了装饰器实现（改由依赖注入承担），
对象层规则（BR-04/BR-06/BR-07 权限矩阵）逐字保留。
"""

from __future__ import annotations

from typing import Optional

from app.compat import abort  # noqa: F401  （保留符号以兼容旧调用）
from app.models import Certification, CertStatus, Project, ProjectStatus, Visibility


def _role(user) -> Optional[str]:
    """安全取角色：None / 未登录一律返回 None，匿名调用 can_xxx 得到 False。"""
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return getattr(user, "role", None)


def is_admin(user) -> bool:
    """是否管理员及以上（admin / sysadmin）。匿名返回 False。"""
    return _role(user) in ("admin", "sysadmin")


def is_manager(user) -> bool:
    """是否项目管理者（manager）。匿名返回 False。"""
    return _role(user) == "manager"


def has_approved_cert(user_id: int, project_id: int) -> bool:
    """该用户对该项目是否持有“已通过”的认证（V2.0 编辑权/申请修改权的依据）。

    注意与 Certification.has_active() 的区别：
    - has_active 含 pending + approved，用于“防重复申请”（API-11 的 409）；
    - 本函数只认 approved，用于“能不能编辑/申请修改”——待审认证不授权。
    """
    return (
        Certification.query.filter_by(
            user_id=user_id,
            project_id=project_id,
            status=CertStatus.APPROVED.value,
        ).first()
        is not None
    )


# ---------------------------------------------------------------------------
# 对象层校验：项目（V2.0 §4.15 / §4.17，权限矩阵）
# 全部返回 bool；403/404/409 的取舍由服务层决定。
# ---------------------------------------------------------------------------


def can_view_project(user, project) -> bool:
    """能否查看项目详情（BR-07 非公开防越权）。

    规则（与权限矩阵一致）：
    - 已软删除：仅管理员可见（审计/恢复场景；普通列表一律过滤）；
    - published + public + 未删除（project.is_public）：任何人含匿名；
    - 其余（草稿/待审/驳回/归档/internal）：管理员、作者本人、持已通过认证的管理者。
    """
    if project.is_deleted:
        return is_admin(user)
    if project.is_public:
        return True
    role = _role(user)
    if role in ("admin", "sysadmin"):
        return True
    if role == "manager":
        return project.owner_id == user.id or has_approved_cert(user.id, project.id)
    return False


def can_edit_project(user, project) -> bool:
    """能否编辑项目——只判“身份/归属”，与脚手架语义完全一致（兼容保证）。

    - admin / sysadmin：任意项目；
    - manager：作者本人（可改自己的草稿/驳回稿）或持该项目已通过认证；
    - 其他角色 / 匿名：False。

    状态冲突不在这里判：归档只读（BR-06）、审核中锁定由服务层返回 409，
    详见 project_service 的编辑入口。前端按钮显隐请用 project_permissions()。
    """
    role = _role(user)
    if role in ("admin", "sysadmin"):
        return True
    if role != "manager":
        return False
    return project.owner_id == user.id or has_approved_cert(user.id, project.id)


def can_review_project(user, project) -> bool:
    """能否审核（approve/reject）项目——身份层。

    BR-04 禁止自审：管理员不能审核自己创建的项目（owner_id == user.id 时 False）。
    “项目必须处于 pending”属于状态冲突（409），由服务层判断。
    """
    return is_admin(user) and project.owner_id != user.id


def can_archive_project(user, project) -> bool:
    """能否归档项目——仅管理员及以上；published→archived 的状态校验在服务层。"""
    return is_admin(user)


def can_restore_project(user, project) -> bool:
    """能否恢复归档项目——仅管理员及以上；archived→published 的状态校验在服务层。"""
    return is_admin(user)


def can_submit_project(user, project) -> bool:
    """能否提交审核（submit）——作者本人或管理员；draft/rejected→pending 在服务层。"""
    role = _role(user)
    if role in ("admin", "sysadmin"):
        return True
    return role == "manager" and project.owner_id == user.id


def can_delete_project(user, project) -> bool:
    """能否软删除项目（V2.0 §4.17 delete 行，BR-10）。

    - admin / sysadmin：任意项目（软删除，写 is_deleted + deleted_at）；
    - manager：仅本人创建且处于 draft / rejected 的项目——
      已发布项目管理者无权删，须走管理员（权限矩阵“删除项目”行）。
    这里的 status 判断属于“权限边界”而非“状态冲突”，因此放在本函数内。
    """
    role = _role(user)
    if role in ("admin", "sysadmin"):
        return True
    return (
        role == "manager"
        and project.owner_id == user.id
        and project.status in (ProjectStatus.DRAFT.value, ProjectStatus.REJECTED.value)
    )


def can_request_edit_project(user, project) -> bool:
    """能否对归档项目发起“修改申请”（request_edit，P1，V2.0 §4.17）。

    条件：manager + 持该项目已通过认证 + 项目已归档。
    申请写入 edit_request（pending），管理员审批（API-25）通过后解除只读。
    防重复申请用 EditRequest.pending_for()（服务层 409）。
    """
    return (
        is_manager(user)
        and project.status == ProjectStatus.ARCHIVED.value
        and has_approved_cert(user.id, project.id)
    )


def project_permissions(user, project) -> dict:
    """计算 V2.0 API-15 详情响应里的 permissions 对象（前端按钮显隐唯一依据）。

    返回固定五键（bool）：
    - can_edit    ：身份可编辑 且 状态允许（draft/rejected/published；
                    归档只读、审核中锁定、已删除 → False）；
    - can_review  ：管理员 且 pending 且 非本人创建（BR-04）；
    - can_archive ：管理员 且 published；
    - can_restore ：管理员 且 archived；
    - can_submit  ：作者或管理员 且 draft/rejected。

    匿名或已软删除项目 → 五键全 False。
    再次强调：本对象只服务前端体验，动作接口（API-18）必须用上面的 can_xxx
    重新校验，不能信任前端传回的任何权限标记。
    """
    keys = ("can_edit", "can_review", "can_archive", "can_restore", "can_submit")
    if _role(user) is None or project.is_deleted:
        return dict.fromkeys(keys, False)

    admin = is_admin(user)
    owner = project.owner_id == getattr(user, "id", None)
    status = project.status
    return {
        "can_edit": can_edit_project(user, project)
        and status
        in (
            ProjectStatus.DRAFT.value,
            ProjectStatus.REJECTED.value,
            ProjectStatus.PUBLISHED.value,
        ),
        "can_review": admin and status == ProjectStatus.PENDING.value and not owner,
        "can_archive": admin and status == ProjectStatus.PUBLISHED.value,
        "can_restore": admin and status == ProjectStatus.ARCHIVED.value,
        "can_submit": (owner or admin)
        and status in (ProjectStatus.DRAFT.value, ProjectStatus.REJECTED.value),
    }


# ---------------------------------------------------------------------------
# 对象层校验：用户管理（V2.0 §4.8 / §4.9，权限矩阵“用户”各行）
# ---------------------------------------------------------------------------


def can_create_role(actor, target_role: str) -> bool:
    """actor 能否创建 target_role 角色的账号（API-08）。

    - sysadmin 目标：永远 False——系统管理员只能命令行/数据库维护（V2.0 明确）；
    - sysadmin：可建 admin / manager / user；
    - admin：只能建 manager / user（不能建管理员，更不能建 sysadmin）；
    - 其他角色：False。
    公开注册（API-01）另有约束：role 只允许 user/manager，传 admin/sysadmin 一律 403。
    """
    if target_role == "sysadmin":
        return False
    role = _role(actor)
    if role == "sysadmin":
        return target_role in ("admin", "manager", "user")
    if role == "admin":
        return target_role in ("manager", "user")
    return False


def can_manage_user(actor, target_user) -> bool:
    """actor 能否编辑/禁用 target_user（API-09）。

    - 仅管理员及以上可管理用户；
    - admin 不能动 sysadmin 账号（403）；sysadmin 可管理除“命令行专属”外的一切；
    - 禁用即软删除（status=disabled + deleted_at），不提供硬删除。
    """
    if not is_admin(actor):
        return False
    if _role(target_user) == "sysadmin" and _role(actor) != "sysadmin":
        return False
    return True
