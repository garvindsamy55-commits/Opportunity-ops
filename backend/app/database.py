"""Pure Python Database Engine & Session Management for OpportunityOps."""
import asyncio
from typing import AsyncGenerator, Any
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from app.config import get_settings
import logging

logger = logging.getLogger("opportunityops.database")
settings = get_settings()

# Use SQLite synchronous engine (pure-python, zero DLL/greenlet dependencies)
db_url = settings.DATABASE_URL
if db_url.startswith("sqlite+aiosqlite:///"):
    db_url = db_url.replace("sqlite+aiosqlite:///", "sqlite:///")

connect_args = {"check_same_thread": False} if "sqlite" in db_url else {}

engine = create_engine(
    db_url,
    echo=False,
    connect_args=connect_args,
    future=True
)

_SyncSessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)

class Base(DeclarativeBase):
    pass

class AsyncSessionWrapper:
    """Async-compatible wrapper around synchronous SQLAlchemy Session."""
    def __init__(self, sync_session: Session):
        self._sync = sync_session

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self.rollback()
        else:
            await self.commit()
        await self.close()

    async def execute(self, statement, *args, **kwargs):
        return self._sync.execute(statement, *args, **kwargs)

    async def scalar(self, statement, *args, **kwargs):
        return self._sync.scalar(statement, *args, **kwargs)

    async def scalars(self, statement, *args, **kwargs):
        result = self._sync.execute(statement, *args, **kwargs)
        return result.scalars()

    async def get(self, *args, **kwargs):
        return self._sync.get(*args, **kwargs)

    async def commit(self):
        return self._sync.commit()

    async def rollback(self):
        return self._sync.rollback()

    async def flush(self):
        return self._sync.flush()

    async def refresh(self, instance):
        return self._sync.refresh(instance)

    async def close(self):
        return self._sync.close()

    def add(self, instance):
        self._sync.add(instance)

    def add_all(self, instances):
        self._sync.add_all(instances)

    def delete(self, instance):
        self._sync.delete(instance)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._sync, name)

class AsyncSessionFactory:
    """Callable context manager returning AsyncSessionWrapper."""
    def __call__(self) -> AsyncSessionWrapper:
        sync_session = _SyncSessionLocal()
        return AsyncSessionWrapper(sync_session)

async_session_factory = AsyncSessionFactory()
AsyncSessionLocal = async_session_factory
AsyncSession = AsyncSessionWrapper

async def get_db() -> AsyncGenerator[AsyncSessionWrapper, None]:
    async with async_session_factory() as session:
        yield session

async def init_db():
    from app.models.models import (
        User, StudentProfile, Opportunity, MatchResult, Application,
        ApplicationDraft, ApprovalRequest, AgentExecution, AuditLog
    )
    await asyncio.to_thread(Base.metadata.create_all, engine)
    logger.info("OpportunityOps database tables initialized successfully.")
