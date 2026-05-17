from datetime import datetime, timedelta
import uuid

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from models.users import User, UserToken
from schemas.users import UserRequest, UserUpdateRequest
from utils import security


# 根据用户名查询数据库
async def get_user_by_username(db: AsyncSession, username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 创建用户
async def create_user(db: AsyncSession, user_data: UserRequest):
    # 先密码加密 -> add
    hashed_password = security.get_hash_password(user_data.password)
    user = User(username=user_data.username, password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)  # 从数据库读回最新的 user
    return user


# 生成Token（访问令牌）
async def create_token(db: AsyncSession, user_id: int):
    # 生成token + 设置过期时间 -> 查询数据库当前是否有 token -> 有：更新 没有：添加
    token = str(uuid.uuid4())
    # timedalta 用于计算过期时间 days=7 表示令牌有效期为7天, eg:days=7,hours=2,mintes=30,seconds=10表示令牌有效期为7天2小时30分钟10秒
    expires_at = datetime.now() + timedelta(days=7)  # 令牌有效期7天
    # 查询数据库当前是否有 token
    query = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(query)
    user_token = result.scalar_one_or_none()

    if user_token:
        # 更新 token 和 expires_at
        user_token.token = token
        user_token.expires_at = expires_at
    else:
        # 添加新的 token 记录
        user_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
        db.add(user_token)
    
    await db.commit()

    return token

async def authenticate_user(db: AsyncSession, username: str, password: str):
    # 验证用户是否存在 -> 验证密码
    user = await get_user_by_username(db, username)
    if not user:
        return None
    if not security.verify_password(password, user.password):
        return None
    
    return user


# 根据 token 查询用户：验证token -> 查询用户信息
async def get_user_by_token(db: AsyncSession, token: str):
    # 验证 token 是否有效 -> 查询用户信息
    query = select(UserToken).where(UserToken.token == token)
    result = await db.execute(query)
    db_token = result.scalar_one_or_none()

    if not db_token or db_token.expires_at < datetime.now():
        return None
    
    # 查询用户信息
    query = select(User).where(User.id == db_token.user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    return user

# 更新用户信息: update更新 -> 检查是否命中 -> 获取更新后的用户信息
async def update_user(db: AsyncSession, username: str, user_update: UserUpdateRequest):
    # user_data是一个pydantic类型，得到字典 -> ** 解包 
    query = update(User).where(User.username == username).values(**user_update.model_dump(exclude_unset=True))  # exclude_unset=True 只更新用户输入的字段
    result = await db.execute(query)
    await db.commit()

    # 检查更新
    if result.rowcount == 0:
        raise Exception("用户信息更新失败")
    
    # 获取一下更新后的用户
    updated_user = await get_user_by_username(db, username)
    return updated_user


# 修改密码： 验证旧密码 -> 新密码加密 -> 修改密码
async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str):
    if not security.verify_password(old_password, user.password):
        return False
    
    hashed_new_password = security.get_hash_password(new_password)
    user.password = hashed_new_password
    # 更新： 由SQLAlchemy 真正接管这个 User对象，确保可以 commit
    # 规避 session过期或者关闭导致的不能提交的问题
    db.add(user)  
    await db.commit()
    await db.refresh(user)
    return True
