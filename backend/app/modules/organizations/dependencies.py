from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from structlog.contextvars import bind_contextvars

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import OrganizationMember, User


async def get_current_member(
        x_organization_id: int = Header(..., description="ID активной организации"),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
) -> OrganizationMember:
    query = (
        select(OrganizationMember)
        .options(selectinload(OrganizationMember.roles))
        .where(
            OrganizationMember.user_id == current_user.id,
            OrganizationMember.organization_id == x_organization_id,
            OrganizationMember.is_active.is_(True),
        )
    )
    result = await db.execute(query)
    member = result.scalar_one_or_none()

    if not member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У вас нет доступа к этой организации",
        )

    # Передаем ID организации в сессию PostgreSQL для работы политик RLS
    await db.execute(text(f"SET LOCAL app.current_org_id = '{x_organization_id}'"))

    # Привязываем user_id и org_id ко всем логам этого запроса
    bind_contextvars(user_id=current_user.id, org_id=x_organization_id)

    return member
