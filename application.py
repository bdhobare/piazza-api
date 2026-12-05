from fastapi import FastAPI
from contextlib import asynccontextmanager
from sqlalchemy.orm import sessionmaker

import models
from database import engine
from routers import auth, posts, topics
from seed import seed_topics


def create_app(db_engine=engine):
    sessions = sessionmaker(bind=db_engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        """Seed the configured database with default topics on startup."""
        models.Base.metadata.create_all(bind=db_engine)
        with sessions() as db:
            seed_topics(db)
        yield
        db_engine.dispose()

    app = FastAPI(lifespan=lifespan)
    app.include_router(auth.router, prefix="/auth")
    app.include_router(posts.router, prefix="/posts")
    app.include_router(topics.router, prefix="/topics")

    @app.get("/")
    @app.get("/health")
    def home():
        return {"message": "Piazza API Healthy"}

    return app


app = create_app()