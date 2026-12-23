from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from relayforge.db import get_db
from relayforge.deps import AuthContext, require_org_permission
from relayforge.models import Permission, Role, RolePermission
from relayforge.schemas import PermissionResponse, RoleResponse

router = APIRouter(prefix="/api/v1/roles", tags=["roles"])


@router.get("", response_model=list[RoleResponse])
def list_roles(
    _: AuthContext = Depends(require_org_permission("roles.read")),
    db: Session = Depends(get_db),
) -> list[RoleResponse]:
    roles = db.scalars(select(Role).order_by(Role.name)).all()
    responses: list[RoleResponse] = []
    for role in roles:
        codes = db.scalars(
            select(Permission.code)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .where(RolePermission.role_id == role.id)
            .order_by(Permission.code)
        ).all()
        responses.append(
            RoleResponse(id=role.id, name=role.name, description=role.description, permissions=list(codes))
        )
    return responses


@router.get("/permissions", response_model=list[PermissionResponse])
def list_permissions(
    _: AuthContext = Depends(require_org_permission("roles.read")),
    db: Session = Depends(get_db),
) -> list[PermissionResponse]:
    permissions = db.scalars(select(Permission).order_by(Permission.code)).all()
    return [PermissionResponse.model_validate(permission) for permission in permissions]
