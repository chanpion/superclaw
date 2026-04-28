from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional

from app.core.config import settings

# 创建路由器
router = APIRouter()

# OAuth2密码Bearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/token")


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    """创建访问令牌"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm="HS256")
    return encoded_jwt


def verify_token(token: str = Depends(oauth2_scheme)):
    """验证令牌（如果 AUTH_ENABLED=False 则跳过验证）"""
    # 如果认证未启用，返回默认用户名
    if not settings.AUTH_ENABLED:
        return "anonymous_user"
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    return username


def optional_verify_token(token: Optional[str] = Depends(OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/token", auto_error=False))):
    """可选的令牌验证（如果认证未启用或没有 token，返回匿名用户）"""
    # 如果认证未启用，直接返回匿名用户
    if not settings.AUTH_ENABLED:
        return "anonymous_user"
    
    # 如果没有提供 token，返回匿名用户
    if not token:
        return "anonymous_user"
    
    # 尝试验证 token
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        username: str = payload.get("sub")
        return username or "anonymous_user"
    except JWTError:
        # 如果验证失败，返回匿名用户（当认证未启用时）
        if not settings.AUTH_ENABLED:
            return "anonymous_user"
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """用户登录获取令牌（如果 AUTH_ENABLED=False 则返回匿名 token）"""
    # 如果认证未启用，直接返回匿名 token
    if not settings.AUTH_ENABLED:
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": "anonymous_user"}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer", "message": "Authentication disabled"}
    
    # 这里应该验证用户名和密码
    # 暂时使用简单的验证逻辑
    if form_data.username != "admin" or form_data.password != "123456":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": form_data.username}, expires_delta=access_token_expires
    )
    
    return {"access_token": access_token, "token_type": "bearer"}
