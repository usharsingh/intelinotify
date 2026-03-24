"""JWT Authentication — email + password, DB-backed user store."""
import secrets
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session
import logging

from ..config.settings import get_settings
from ..database import get_db
from ..models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api/auth", tags=["auth"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/token", auto_error=False)

# Reset tokens stay in-memory (ephemeral is fine — short-lived)
_reset_tokens: dict[str, dict] = {}

# ── Schemas ───────────────────────────────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class RegisterRequest(BaseModel):
    email: str
    password: str
    name: Optional[str] = None

class UpdateProfileRequest(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    bio: Optional[str] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str]
    bio: Optional[str]
    is_active: bool
    created_at: str

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_token(email: str) -> str:
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": email.lower(), "exp": expire}, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def _user_to_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        phone=user.phone,
        bio=user.bio,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else datetime.utcnow().isoformat(),
    )

def seed_admin(db: Session):
    pass  # No default admin — all users register normally

# ── Auth dependencies ─────────────────────────────────────────────────────────

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email = payload.get("sub")
        if not email:
            return None
        return db.query(User).filter(User.email == email).first()
    except JWTError:
        return None

async def require_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    user = await get_current_user(token, db)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated",
                            headers={"WWW-Authenticate": "Bearer"})
    return user

# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    email = form_data.username.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if not user or not pwd_context.verify(form_data.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    token = _make_token(user.email)
    logger.info(f"Login: {user.email}")
    return Token(access_token=token, expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60)

@router.post("/register", response_model=UserResponse, status_code=201)
async def register(body: RegisterRequest, db: Session = Depends(get_db)):
    email = body.email.lower().strip()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Invalid email address")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    name = (body.name or email.split("@")[0]).strip()
    user = User(
        email=email,
        name=name,
        hashed_password=pwd_context.hash(body.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"Registered: {email}")
    return _user_to_response(user)

@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(require_user)):
    return _user_to_response(current_user)

@router.post("/logout")
async def logout(current_user: User = Depends(require_user)):
    logger.info(f"Logout: {current_user.email}")
    return {"message": "Logged out"}

@router.put("/profile", response_model=UserResponse)
async def update_profile(body: UpdateProfileRequest, current_user: User = Depends(require_user), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == current_user.id).first()

    if body.name is not None:
        user.name = body.name.strip() or user.name
    if body.phone is not None:
        user.phone = body.phone.strip() or None
    if body.bio is not None:
        user.bio = body.bio.strip() or None

    if body.new_password:
        if not body.current_password:
            raise HTTPException(status_code=400, detail="Current password is required")
        if not pwd_context.verify(body.current_password, user.hashed_password):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        if len(body.new_password) < 6:
            raise HTTPException(status_code=400, detail="New password must be at least 6 characters")
        user.hashed_password = pwd_context.hash(body.new_password)

    db.commit()
    db.refresh(user)
    logger.info(f"Profile updated: {user.email}")
    return _user_to_response(user)

@router.post("/forgot-password")
async def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = body.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    if user:
        token = secrets.token_urlsafe(32)
        _reset_tokens[token] = {
            "email": email,
            "expires_at": datetime.utcnow() + timedelta(minutes=30),
        }
        logger.info(f"Password reset token for {email}: {token}")
        return {"message": "If that email exists, a reset link has been generated.", "dev_token": token}
    return {"message": "If that email exists, a reset link has been generated."}

@router.post("/reset-password")
async def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    entry = _reset_tokens.get(body.token)
    if not entry:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    if datetime.utcnow() > entry["expires_at"]:
        del _reset_tokens[body.token]
        raise HTTPException(status_code=400, detail="Reset token has expired")
    if len(body.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    user = db.query(User).filter(User.email == entry["email"]).first()
    if not user:
        raise HTTPException(status_code=400, detail="User not found")

    user.hashed_password = pwd_context.hash(body.new_password)
    db.commit()
    del _reset_tokens[body.token]
    logger.info(f"Password reset for {user.email}")
    return {"message": "Password reset successfully. You can now log in."}
