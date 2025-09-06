import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
import pytest_asyncio
from src.main.utils.db_helper import DatabaseHelper
from src.main.domain import Config
from sqlalchemy import inspect


class TestDatabaseHelper:
    @pytest_asyncio.fixture
    async def db_helper(self):
        conf = Config.from_yaml()
        helper = DatabaseHelper(f"postgresql+asyncpg://{conf.postgres.user}:{conf.postgres.password}"
                                f"@{conf.postgres.host}:{conf.postgres.port}/{conf.postgres.db}")
        yield helper


    @pytest.mark.asyncio
    async def test_create_schema(self, db_helper):
        await db_helper.create_schema()
        
        async with db_helper._engine.begin() as conn:
            tables = await conn.run_sync(lambda sync_conn: 
                inspect(sync_conn).get_table_names())
            assert len(tables) > 0
