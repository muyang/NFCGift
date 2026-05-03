import uuid
from datetime import date

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.main import app
from app.database import Base, get_db
from app.models import User, NFCTag, NFCBinding, Content, DailyFeed

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

pytestmark = pytest.mark.asyncio(loop_scope="function")


@pytest_asyncio.fixture(autouse=True)
async def setup_db():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    test_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with test_session() as session:
        yield session
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    import app.cache as cache_module
    _test_cache = {}

    async def mock_cache_get(key):
        return _test_cache.get(key)

    async def mock_cache_set(key, value, ttl=300):
        _test_cache[key] = value

    async def mock_cache_delete(key):
        _test_cache.pop(key, None)

    async def mock_cache_delete_pattern(pattern):
        keys = [k for k in _test_cache if pattern.replace("*", "") in k]
        for k in keys:
            _test_cache.pop(k, None)

    cache_module.cache_get = mock_cache_get
    cache_module.cache_set = mock_cache_set
    cache_module.cache_delete = mock_cache_delete
    cache_module.cache_delete_pattern = mock_cache_delete_pattern

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    _test_cache.clear()


@pytest_asyncio.fixture
async def sample_user(db_session: AsyncSession):
    user = User(email="test@test.com", password_hash="hash")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture
async def sample_content(db_session: AsyncSession):
    content = Content(
        type="video",
        title="Test Video",
        content_url="http://localhost:8000/uploads/test.mp4",
        category="greeting",
        is_official=True,
    )
    db_session.add(content)
    await db_session.commit()
    await db_session.refresh(content)
    return content


@pytest_asyncio.fixture
async def sample_nfc_tag(db_session: AsyncSession):
    tag = NFCTag(id="nfc_test_001", status="unbound")
    db_session.add(tag)
    await db_session.commit()
    return tag
