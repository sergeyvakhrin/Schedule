from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.logging import logger
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import Organization, OrganizationMember, Role, User
from app.modules.organizations.dependencies import get_current_member
from app.modules.organizations.schemas import (
    MyOrganizationResponse,
    OrganizationCreate,
    OrganizationResponse,
)

router = APIRouter()

@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(select(Organization).where(Organization.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Организация с таким адресом (slug) уже существует",
        )

    # 1. Создаем организацию
    org = Organization(
        name=data.name,
        slug=data.slug,
        business_type=data.business_type,
    )
    db.add(org)
    await db.flush()

    # 2. Создаем базовые системные роли
    owner_role = Role(
        organization_id=org.id,
        name="Владелец",
        permissions=["*"],
        is_system=True,
    )
    staff_role = Role(
        organization_id=org.id,
        name="Сотрудник",
        permissions=["schedule:read"],
        is_system=True,
    )
    db.add_all([owner_role, staff_role])
    await db.flush()

    # 3. Привязываем создателя как Владельца
    member = OrganizationMember(
        user_id=current_user.id,
        organization_id=org.id,
        position="Владелец",
        roles=[owner_role],
    )
    db.add(member)
    await db.commit()
    await db.refresh(org)

    logger.info("organization_created", org_id=org.id, owner_id=current_user.id, slug=org.slug)
    return org

@router.get("/my", response_model=list[MyOrganizationResponse])
async def get_my_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(OrganizationMember)
        .options(
            selectinload(OrganizationMember.organization),
            selectinload(OrganizationMember.roles),
        )
        .where(
            OrganizationMember.user_id == current_user.id,
            OrganizationMember.is_active.is_(True),
        )
    )
    result = await db.execute(query)
    memberships = result.scalars().all()

    return [
        MyOrganizationResponse(
            organization=m.organization,
            position=m.position,
            roles=m.roles,
        )
        for m in memberships
    ]

@router.get("/current", response_model=OrganizationResponse)
async def get_current_organization(
    member: OrganizationMember = Depends(get_current_member),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Organization).where(Organization.id == member.organization_id))
    return result.scalar_one()
