import asyncio
import aiohttp
import yaml
from pathlib import Path
from typing import Dict

from common.logger import get_logger
from common.proxy_manager import ProxyManager
from common.db import DatabasePool

logger = get_logger()

class ProfileDiscoveryTask:
    """
    Script A: Active Profile Discovery.
    Uses a high-concurrency asynchronous model with Semaphore control to scan for valid profile IDs.
    """
    def __init__(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.proxy_manager = ProxyManager(self.config)
        self.db_pool = DatabasePool()
        # Semaphore limits maximum concurrent requests to prevent memory exhaustion and IP bans.
        self.semaphore = asyncio.Semaphore(self.config['scraper']['concurrency_limit'])
        self.target_base = self.config['scraper']['target_base_url']
        self.timeout = aiohttp.ClientTimeout(total=self.config['scraper']['timeout_seconds'])

    async def setup(self):
        """Prepares database pool and configuration."""
        await self.db_pool.init_pool(self.config)
        logger.info("Database pool initialized for Script A.")

    async def teardown(self):
        """Cleans up database resources."""
        await self.db_pool.close_pool()
        logger.info("Database pool closed safely.")

    async def _insert_active_profile(self, numeric_id: int, url: str):
        """Records discovered profile into the DB, ignoring duplicates."""
        query = """
        INSERT IGNORE INTO profiles (site_numeric_id, url)
        VALUES (%s, %s)
        """
        try:
            async with self.db_pool.get_connection() as cursor:
                await cursor.execute(query, (numeric_id, url))
        except Exception as e:
            logger.error(f"DB Error while inserting profile {numeric_id}: {e}")

    async def _check_profile_exists(self, session: aiohttp.ClientSession, numeric_id: int):
        """Validates if a numeric ID corresponds to an active page."""
        url = f"{self.target_base}{numeric_id}"
        proxy_url = self.proxy_manager.get_proxy_url()
        headers = self.proxy_manager.get_random_headers()

        async with self.semaphore:
            for attempt in range(self.config['scraper']['max_retries']):
                try:
                    async with session.get(url, proxy=proxy_url, headers=headers, timeout=self.timeout) as response:
                        if response.status == 200:
                            logger.info(f"✅ Found active profile: {numeric_id}")
                            await self._insert_active_profile(numeric_id, url)
                        elif response.status in [404, 410]:
                            logger.debug(f"❌ Invalid profile: {numeric_id}")
                        else:
                            logger.warning(f"⚠️ Unexpected status {response.status} for {url}")
                        return
                except asyncio.TimeoutError:
                    logger.warning(f"Timeout checking ID {numeric_id} on attempt {attempt+1}")
                except Exception as e:
                    logger.warning(f"Error on {numeric_id}: {e}")
                
                # Exponential backoff with jitter to evade WAF
                await asyncio.sleep(2 ** attempt)

    async def run(self):
        """Main execution flow for discovery scanning."""
        await self.setup()
        start_id = self.config['scraper']['discovery_range']['start']
        end_id = self.config['scraper']['discovery_range']['end']
        
        logger.info(f"Starting Script A: Discovery from ID {start_id} to {end_id}")
        
        # TCPConnector optimizes connection reuse for bulk scraping.
        connector = aiohttp.TCPConnector(limit=0, ssl=False)
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [
                self._check_profile_exists(session, pid)
                for pid in range(start_id, end_id + 1)
            ]
            # Concurrent execution using asyncio.gather.
            await asyncio.gather(*tasks)
        
        await self.teardown()
        logger.info("Script A execution completed.")

if __name__ == "__main__":
    config_file = Path(__file__).resolve().parent.parent / 'config' / 'config.yaml'
    task = ProfileDiscoveryTask(str(config_file))
    try:
        asyncio.run(task.run())
    except KeyboardInterrupt:
        logger.info("Process interrupted by user. Shutting down gracefully... 喵")
