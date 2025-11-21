from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session, select, SQLModel
from typing import List
from sqlalchemy import func

from app.models.models import Post
from app.database import get_session
from app.auth import get_current_user, require_roles


class PaginatedPosts(SQLModel):
    total: int
    items: List[Post]


router = APIRouter(prefix="/posts", tags=["posts"])


@router.get("", response_model=PaginatedPosts)
def get_posts(
    user=Depends(get_current_user),
    session: Session = Depends(get_session),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)
):
    query = (
        select(Post)
        .where(Post.user_id == user["id"])
        .limit(limit)
        .offset(offset)
    )

    items = session.exec(query).all()

    total = session.exec(
        select(func.count()).select_from(Post).where(Post.user_id == user["id"])
    ).one()

    return PaginatedPosts(total=total, items=items)


@router.post("", response_model=Post)
def create_post(
    post: Post,
    user=Depends(require_roles("admin")),
    session: Session = Depends(get_session)
):
    new_post = Post(
        title=post.title,
        content=post.content,
        user_id=user["id"]
    )
    session.add(new_post)
    session.commit()
    session.refresh(new_post)
    return new_post


@router.put("/{id}", response_model=Post)
def update_post(
    id: int,
    post: Post,
    user=Depends(require_roles("admin")),
    session: Session = Depends(get_session)
):
    db_post = session.get(Post, id)
    if not db_post:
        raise HTTPException(404, "Post not found")

    db_post.title = post.title
    db_post.content = post.content

    session.add(db_post)
    session.commit()
    session.refresh(db_post)
    return db_post


@router.delete("/{id}")
def delete_post(
    id: int,
    user=Depends(require_roles("admin")),
    session: Session = Depends(get_session)
):
    db_post = session.get(Post, id)
    if not db_post:
        raise HTTPException(404, "Post not found")

    # Admins can delete any post
    if user["role"] != "admin" and db_post.user_id != user["id"]:
        raise HTTPException(403, "Not authorized to delete this post")

    session.delete(db_post)
    session.commit()
    return {"message": "Deleted successfully"}
