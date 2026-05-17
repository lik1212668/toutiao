from fastapi import APIRouter,Depends, HTTPException,Query
from sqlalchemy.ext.asyncio import AsyncSession

from crud import news
from config.db_conf import get_db

router = APIRouter(prefix="/api/news", tags=["news"])



@router.get("/categories")
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    categories = await news.get_categories(db, skip, limit)

    return {
        "code": 200,
        "message": "获取新闻分类成功",
        "data": categories
    }

@router.get("/list")
async def get_news_list(
    category_id: int = Query(default=...,alias="categoryId", description="新闻分类ID"),
    page: int = 1,
    page_size: int = Query(default=10, alias="pageSize", le=100, description="每页新闻数量"),
    db: AsyncSession = Depends(get_db)
):
    offset = (page - 1) * page_size
    news_list = await news.get_news_list(db, category_id, skip=offset, limit=page_size)
    total = await news.get_news_count(db, category_id)
    # 跳过+当前列表里面的数量 是否小于 总量
    has_more = (offset+len(news_list)) < total
    return {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more
        }
    }

@router.get("/detail")
async def get_news_detail(news_id: int = Query(..., alias="id"), db: AsyncSession = Depends(get_db)):
    # 获取新闻详情 + 浏览量+1 +相关新闻
    news_detail = await news.get_news_detail(db, news_id)
    if not news_detail:
        raise HTTPException(status_code=404, detail="新闻未找到")
    
    views_updated = await news.increment_news_views(db, news_detail.id)   # 浏览量+1    
    if not views_updated:
        raise HTTPException(status_code=404, detail="更新浏览量失败")
    
    related_news = await news.get_related_news(db, news_detail.id, news_detail.category_id)



    return {
        "code": 200,
        "message": "success",
        "data": {
            "id": news_detail.id,
            "title": news_detail.title,
            "content": news_detail.content,
            "image": news_detail.image,
            "author": news_detail.author,
            "publishTime": news_detail.publish_time,
            "categoryId": news_detail.category_id,
            "views": news_detail.views,
            "relatedNews": related_news
        }
    }

