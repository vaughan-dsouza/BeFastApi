from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.models.models import Post
from app.database import get_session
from app.auth import get_current_user, require_roles
from typing import List

router = APIRouter(prefix="/posts", tags=["posts"]) #tags are for the swagger

@router.get("", response_model=List[Post])
def get_posts(user=Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(Post).where(Post.user_id  == user["id"])).all()

@router.post("", response_model=Post)
def create_post(post: Post, user=Depends(require_roles("admin")), session: Session = Depends(get_session)):
    new_post = Post(title=post.title, user_id = user["id"])
    session.add(new_post)
    session.commit()
    session.refresh(new_post)
    return new_post

@router.put("/{id}", response_model=Post)
def update_post(id: int, post: Post, user=Depends(require_roles("admin")), session: Session = Depends(get_session)):
    db_post = session.get(Post, id)
    if not db_post:
        raise HTTPException(status_code=404, detail="Post not found")
    db_post.title = post.title
    session.add(db_post)
    session.commit()
    session.refresh(db_post)
    return db_post

@router.delete("/{id}")
def delete_post(id: int, user=Depends(require_roles("admin")), session: Session = Depends(get_session)):
    db_post = session.get(Post, id)
    if not db_post:
        raise HTTPException(status_code=404, detail="Post not found")
    if db_post.user_id != user["id"]:
        raise HTTPException(status_code=403, detail="Not your post")
    session.delete(db_post)
    session.commit()
    return {"message": "Deleted successfully"}
