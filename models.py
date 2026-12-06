from sqlalchemy import CheckConstraint, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, relationship, mapped_column
from datetime import datetime


from database import Base
import schemas
import utils
from utils import AwareDateTime


def utc_now():
    return utils.get_clock()()


class User(Base):
    __tablename__ = "users"

    id = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    name = mapped_column(String, nullable=False)
    email = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password = mapped_column(String, nullable=False)

    posts: Mapped[list["Post"]] = relationship(back_populates="author")
    comments: Mapped[list["Comment"]] = relationship(back_populates="author")
    reactions: Mapped[list["Reaction"]] = relationship(back_populates="author")

class Topic(Base):
    __tablename__ = "topics"
    id = mapped_column(Integer, primary_key=True, autoincrement=True)
    name = mapped_column(String, nullable=False, unique=True)

    post_topics: Mapped[list["PostTopics"]] = relationship(back_populates="topic")

class Post(Base):
    __tablename__ = "posts"
    id = mapped_column(Integer, primary_key=True, autoincrement=True)
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    title = mapped_column(String, nullable=False)
    body = mapped_column(String, nullable=False)
    status: Mapped[schemas.PostStatus] = mapped_column(String, default=schemas.PostStatus.Live) # posts are live when they are created
    like_count: Mapped[int] = mapped_column(Integer, default=0) # We will increase or decrease this value in a transaction
    dislike_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(AwareDateTime, nullable=False)

    author: Mapped[User] = relationship(back_populates="posts")
    comments: Mapped[list["Comment"]] = relationship(back_populates="post")
    reactions: Mapped[list["Reaction"]] = relationship(back_populates="post")
    post_topics: Mapped[list["PostTopics"]] = relationship(back_populates="post")

    @property
    def topics(self) -> list[str]:
        '''Topic names for this post, read through the post_topics link table.'''
        return [pt.topic.name for pt in self.post_topics]

class Comment(Base):
    __tablename__ = "comments"
    id = mapped_column(Integer, primary_key=True, autoincrement=True)
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"))
    post_id: Mapped[int] = mapped_column(Integer, ForeignKey("posts.id"))
    body = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime, default=utc_now)

    author: Mapped[User] = relationship(back_populates="comments")
    post: Mapped[Post] = relationship(back_populates="comments")

class Reaction(Base):
    __tablename__ = "reactions"
    # Ensure a combination of author_id x post_id is unique by marking the two fields as primary keys
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), primary_key=True)
    post_id: Mapped[int] = mapped_column(Integer, ForeignKey("posts.id"), primary_key=True)
    reaction = mapped_column(String, CheckConstraint("reaction IN ('like', 'dislike')")) # prevent invalid values from being inserted into the database
    updated_at: Mapped[datetime] = mapped_column(AwareDateTime, default=utc_now)

    author: Mapped[User] = relationship(back_populates="reactions")
    post: Mapped[Post] = relationship(back_populates="reactions")

class PostTopics(Base):
    __tablename__ = "post_topics"
    post_id: Mapped[int] = mapped_column(Integer, ForeignKey("posts.id"), primary_key=True)
    topic_id: Mapped[int] = mapped_column(Integer, ForeignKey("topics.id"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(AwareDateTime, default=utc_now)

    post: Mapped[Post] = relationship(back_populates="post_topics")
    topic: Mapped[Topic] = relationship(back_populates="post_topics")
