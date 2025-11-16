from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship

'''table=True
Makes the class a real database table. Without it, it's just a data model (like Pydantic).
'''
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    password: str
    role: str = "user"

    # Relationship (not required, but useful)
    posts: List["Post"] = Relationship(
        back_populates="user",
        # passive_deletes=True
    )
    '''Relationship should exist in both the models
    You can reference a class normally only if it is already defined above.
    If the class is not yet defined, you must use a string forward reference.

    passive_deletes=True is only required for ondelete CASCADE
    Without passive_deletes=True:
    You delete a User
    SQLAlchemy tries to load all posts to delete them manually
    But since you told the DB to cascade, you don’t need that
    SQLAlchemy gets confused → performance hit or errors
    With passive_deletes=True:
    SQLAlchemy does NOT load posts
    Lets the database's CASCADE do the work
    No Python-side delete loops
    No extra queries
    Faster + clean
    '''

class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str

    user_id: int = Field(
        foreign_key="user.id",
        # sa_column_kwargs={"ondelete": "CASCADE"}
    )
    user: Optional[User] = Relationship(back_populates="posts")
