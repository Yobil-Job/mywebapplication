from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime


class UserRegister(BaseModel):
    name: str = Field(..., min_length=1, max_length=100, description="Full name of the user", examples=["John Owner"])
    email: EmailStr = Field(..., description="Unique email address", examples=["owner@demo.com"])
    password: str = Field(..., min_length=6, description="Password (minimum 6 characters)", examples=["pass123"])
    role: str = Field(default="owner", description="User role: 'owner' or 'contributor'", examples=["owner"])

    @field_validator("role")
    @classmethod
    def role_must_be_valid(cls, v: str) -> str:
        if v not in ("owner", "contributor"):
            raise ValueError("role must be 'owner' or 'contributor'")
        return v

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("password must be at least 6 characters")
        return v


class UserLogin(BaseModel):
    email: EmailStr = Field(..., description="Registered email address", examples=["owner@demo.com"])
    password: str = Field(..., description="Account password", examples=["pass123"])


class UserResponse(BaseModel):
    id: str = Field(..., description="Unique user ID (UUID)")
    name: str = Field(..., description="User's full name")
    email: str = Field(..., description="User's email address")
    role: str = Field(..., description="User role: 'owner' or 'contributor'")
    created_at: datetime = Field(..., description="Account creation timestamp (UTC)")

    model_config = {"from_attributes": True}


class LoginResponse(BaseModel):
    access_token: str = Field(..., description="JWT access token. Use as 'Bearer <token>' in Authorization header.")
    token_type: str = Field(default="bearer", description="Token type (always 'bearer')")
    user: UserResponse = Field(..., description="Authenticated user profile")
