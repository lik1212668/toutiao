from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends, HTTPException, Header
from starlette import status

from config.db_conf import get_db
from crud import users

# 整合  根据token查询用户，返回用户
async def get_current_user(
        authorization: str = Header(...,alias="Authorization"), 
        db: AsyncSession = Depends(get_db)
        ):
    # 形式 Bearer token_value   中间会有空格
    # 方法一 token=authorization.split(" ")[1]  # 直接切割字符串获取token部分
    token = authorization.replace("Bearer ", "")  # 替换掉 "Bearer " 前缀，获取纯token部分
    user = await users.get_user_by_token(db, token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的令牌或令牌已过期")
    
    return user