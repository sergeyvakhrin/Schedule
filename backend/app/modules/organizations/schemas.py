from typing import Any
from pydantic import BaseModel, Field

class OrganizationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    business_type: str = Field(default="general", description="school, beauty, auto_service, general")

class RoleShort(BaseModel):
    id: int
    name: str
    permissions: list[str]

    model_config = {"from_attributes": True}

class OrganizationResponse(BaseModel):
    id: int
    name: str
    slug: str
    business_type: str
    logo_url: str | None
    settings: dict[str, Any]
    is_active: bool

    model_config = {"from_attributes": True}

class MyOrganizationResponse(BaseModel):
    organization: OrganizationResponse
    position: str | None
    roles: list[RoleShort]
