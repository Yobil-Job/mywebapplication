from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime


class MemberAdd(BaseModel):
    email: EmailStr = Field(..., description="Email of the user to add", examples=["site@demo.com"])
    role: str = Field(default="contributor", description="Role to assign: 'owner' or 'contributor'", examples=["contributor"])

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, v: str) -> str:
        if v not in ("owner", "contributor"):
            raise ValueError("role must be 'owner' or 'contributor'")
        return v


class MemberUser(BaseModel):
    id: str = Field(..., description="User ID")
    name: str = Field(..., description="User's display name")
    email: str = Field(..., description="User's email address")

    model_config = {"from_attributes": True}


class MemberResponse(BaseModel):
    id: str = Field(..., description="Membership ID")
    project_id: str = Field(..., description="Project ID")
    user_id: str = Field(..., description="Member user ID")
    role: str = Field(..., description="Member role: 'owner' or 'contributor'")
    user: MemberUser = Field(..., description="User profile details")
    created_at: datetime = Field(..., description="Membership creation timestamp (UTC)")

    model_config = {"from_attributes": True}


class MemberListItem(BaseModel):
    id: str = Field(..., description="Membership ID")
    user_id: str = Field(..., description="Member user ID")
    name: str = Field(..., description="User's display name")
    email: str = Field(..., description="User's email address")
    role: str = Field(..., description="Member role: 'owner' or 'contributor'")
    joined_at: datetime = Field(..., description="Membership creation timestamp (UTC)")
