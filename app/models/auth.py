from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List

# What we receive when a user signs up
class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, example="John Doe")
    email: EmailStr = Field(..., example="john@example.com")
    password: str = Field(..., min_length=6, example="securepassword123")

# What we receive when a user logs in
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# What we return to the user (never return the password!)
class UserResponse(BaseModel):
    id: str
    name: str
    email: EmailStr

# The "Access Badge" definition
class Token(BaseModel):
    access_token: str
    token_type: str

# 1. For Updating Profile
class UserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    skills: Optional[List[str]] = None

# 2. For Requesting a Password Reset (User sends email)
class ForgotPasswordRequest(BaseModel):
    email: EmailStr

# 3. For Actually Resetting the Password (User sends token + new password)
class ResetPasswordConfirm(BaseModel):
    token: str
    new_password: str = Field(..., min_length=6)