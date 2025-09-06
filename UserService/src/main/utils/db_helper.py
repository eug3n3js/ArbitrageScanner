from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from ..domain import Base


class DatabaseHelper:
    """Database connection and schema management helper.
    
    """
    def __init__(self, db_url: str):
        """Initializes database helper.
        
        Args:
            connection_string (str): Database connection string
        """
        self._engine = create_async_engine(url=db_url)
        self.session_maker = async_sessionmaker(bind=self._engine,
                                                autoflush=False,
                                                expire_on_commit=False,
                                                autocommit=False)

    async def session_dependency(self):
        """Dependency for database session.
        
        Returns:
            AsyncGenerator[AsyncSession, None]: Database session
        """
        session = self.session_maker()
        try:
            yield session
        finally:

            await session.close()

    async def create_schema(self):
        """Creates database schema.
        
        Raises:
            SQLAlchemyError: If schema creation fails
        """
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def del_schema(self):
        async with self._engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
