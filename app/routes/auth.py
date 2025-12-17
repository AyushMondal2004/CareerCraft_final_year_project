import uuid
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, status, Depends, Request
# This line below is the one causing your error!
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm 
from app.models.auth import (
    UserCreate, Token, UserResponse, UserUpdate, 
    ForgotPasswordRequest, ResetPasswordConfirm, UserLogin
)
from app.utils.auth_utils import get_password_hash, verify_password, create_access_token
from app.db.mongo import get_database
from typing import Annotated
from jose import jwt, JWTError
from app.config import settings

router = APIRouter()

# 1. SIGNUP ROUTE
@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def signup(user: UserCreate):
    db = await get_database()
    
    # Check if email already exists
    existing_user = await db["users"].find_one({"email": user.email})
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash the password
    hashed_pw = get_password_hash(user.password)
    
    # Create user document
    new_user = {
        "name": user.name,
        "email": user.email,
        "password_hash": hashed_pw,
        "created_at": datetime.utcnow()
    }
    
    # Save to MongoDB
    result = await db["users"].insert_one(new_user)
    
    return {
        "id": str(result.inserted_id),
        "name": new_user["name"],
        "email": new_user["email"]
    }

# app/routes/auth.py

# ... (keep your imports at the top)

@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Standard Login for Swagger UI compatibility.
    """
    db = await get_database()
    
    # Swagger sends email in the 'username' field
    user = await db["users"].find_one({"email": form_data.username})
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    access_token = create_access_token(data={"sub": str(user["_id"]), "email": user["email"]})
    
    return {"access_token": access_token, "token_type": "bearer"}
# 3. SECURITY LOCK (Dependency)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("email")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
    db = await get_database()
    user = await db["users"].find_one({"email": email})
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
        
    return {"id": str(user["_id"]), "name": user["name"], "email": user["email"]}

# 4. PROFILE UPDATE
@router.put("/profile", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate, 
    current_user: dict = Depends(get_current_user)
):
    db = await get_database()
    update_fields = {k: v for k, v in update_data.model_dump().items() if v is not None}
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No valid fields to update")

    await db["users"].update_one({"_id": current_user["_id"]}, {"$set": update_fields})
    updated_user = await db["users"].find_one({"_id": current_user["_id"]})
    
    return {
        "id": str(updated_user["_id"]),
        "name": updated_user["name"],
        "email": updated_user["email"]
    }

# 5. FORGOT PASSWORD
@router.post("/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    db = await get_database()
    user = await db["users"].find_one({"email": request.email})
    
    if not user:
        return {"msg": "If the email exists, a reset link has been sent."}
    
    reset_token = str(uuid.uuid4())
    expiry = datetime.utcnow() + timedelta(minutes=15)
    
    await db["users"].update_one(
        {"email": request.email},
        {"$set": {"reset_token": reset_token, "reset_token_expiry": expiry}}
    )
    
    print(f"\n========================================")
    print(f"📧 [MOCK EMAIL] Password Reset Link:")
    print(f"👉 Token: {reset_token}")
    print(f"========================================\n")
    
    return {"msg": "If the email exists, a reset link has been sent."}

# 6. RESET PASSWORD
@router.post("/reset-password")
async def reset_password(confirm: ResetPasswordConfirm):
    db = await get_database()
    user = await db["users"].find_one({"reset_token": confirm.token})
    
    if not user:
        raise HTTPException(status_code=400, detail="Invalid token")
        
    if datetime.utcnow() > user.get("reset_token_expiry", datetime.min):
        raise HTTPException(status_code=400, detail="Token expired")
        
    new_hashed_pw = get_password_hash(confirm.new_password)
    
    await db["users"].update_one(
        {"_id": user["_id"]},
        {
            "$set": {"password_hash": new_hashed_pw},
            "$unset": {"reset_token": "", "reset_token_expiry": ""}
        }
    )
    
    return {"msg": "Password updated successfully"}