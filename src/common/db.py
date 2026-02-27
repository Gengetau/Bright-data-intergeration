import aiomysql
from typing import Dict, Optional
from contextlib import asynccontextmanager

class DatabasePool:
    """
    Asynchronous Connection Pool Manager.
    Uses Singleton Pattern to maintain a shared connection pool, reducing overhead.
    """
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabasePool, cls).__new__(cls)
            cls._instance.pool = None
        return cls._instance

    async def init_pool(self, config: Dict):
        """Initializes the aiomysql connection pool."""
        if self.pool is None:
            self.pool = await aiomysql.create_pool(
                host=config['database']['host'],
                port=config['database']['port'],
                user=config['database']['user'],
                password=config['database']['password'],
                db=config['database']['db_name'],
                autocommit=True,
                minsize=5,
                maxsize=20
            )

    async def close_pool(self):
        """Safely closes the database connection pool."""
        if self.pool is not None:
            self.pool.close()
            await self.pool.wait_closed()

    @asynccontextmanager
    async def get_connection(self):
        """
        Async Context Manager for database operations.
        Ensures connections and cursors are properly released after use.
        """
        if self.pool is None:
            raise RuntimeError("Database pool is not initialized. Call init_pool() first.")
        
        async with self.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cursor:
                yield cursor
