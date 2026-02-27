import asyncio
import aiohttp
import yaml
import random
from bs4 import BeautifulSoup
from pathlib import Path
from typing import Dict, List, Optional

from common.logger import get_logger
from common.proxy_manager import ProxyManager
from common.db import DatabasePool

logger = get_logger()

class ProfileScraperTask:
    """
    Script B: Data Scraping and Snapshot Archiving.
    Extracts profile statistics and stores them as immutable historical snapshots.
    """
    def __init__(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)
        
        self.proxy_manager = ProxyManager(self.config)
        self.db_pool = DatabasePool()
        self.semaphore = asyncio.Semaphore(self.config['scraper']['concurrency_limit'])
        self.timeout = aiohttp.ClientTimeout(total=self.config['scraper']['timeout_seconds'])
        self.current_run_id = None

    async def setup(self) -> None:
        """Initializes database pool and registers a new scraping run."""
        await self.db_pool.init_pool(self.config)
        
        # Log a new entry in scraping_runs to track this session.
        query = "INSERT INTO scraping_runs (run_type) VALUES ('scraping')"
        async with self.db_pool.get_connection() as cursor:
            await cursor.execute(query)
            self.current_run_id = cursor.lastrowid
            
        logger.info(f"Initialized Database pool. Current Run ID: {self.current_run_id}")

    async def teardown(self) -> None:
        """Marks the current run as COMPLETED and cleans up."""
        if self.current_run_id:
            query = "UPDATE scraping_runs SET status = 'COMPLETED', end_time = CURRENT_TIMESTAMP WHERE run_id = %s"
            async with self.db_pool.get_connection() as cursor:
                await cursor.execute(query, (self.current_run_id,))
                
        await self.db_pool.close_pool()
        logger.info("Database pool closed safely. Script B Finished.")

    async def _fetch_active_profiles(self) -> List[Dict]:
        """Retrieves list of active profile URLs from the database."""
        query = "SELECT id, url FROM profiles WHERE is_active = TRUE"
        async with self.db_pool.get_connection() as cursor:
            await cursor.execute(query)
            return await cursor.fetchall()

    def _parse_html_for_stats(self, html_content: str) -> Dict[str, int]:
        """
        Parses HTML to extract numeric stats. 
        Note: Implement specific BeautifulSoup/LXML selectors here for real production usage.
        """
        # Simulated parsing logic - returns random stats for demo purposes.
        return {
            "follower_count": random.randint(100, 10000),
            "following_count": random.randint(10, 500),
            "post_count": random.randint(0, 100)
        }

    async def _scrape_and_store(self, session: aiohttp.ClientSession, profile: Dict):
        """Scrapes an individual profile and saves its historical snapshot."""
        profile_id = profile['id']
        url = profile['url']
        proxy_url = self.proxy_manager.get_proxy_url()
        headers = self.proxy_manager.get_random_headers()

        async with self.semaphore:
            for attempt in range(self.config['scraper']['max_retries']):
                try:
                    async with session.get(url, proxy=proxy_url, headers=headers, timeout=self.timeout) as response:
                        if response.status == 200:
                            html = await response.text()
                            stats = self._parse_html_for_stats(html)
                            
                            # Append snapshot data to maintain history.
                            insert_query = """
                            INSERT INTO profile_snapshots 
                            (profile_id, run_id, follower_count, following_count, post_count)
                            VALUES (%s, %s, %s, %s, %s)
                            """
                            async with self.db_pool.get_connection() as cursor:
                                await cursor.execute(
                                    insert_query, 
                                    (profile_id, self.current_run_id, stats['follower_count'], stats['following_count'], stats['post_count'])
                                )
                            logger.info(f"✅ Scraped & saved snapshot for Profile ID {profile_id}")
                            return
                        else:
                            logger.warning(f"⚠️ Failed to fetch {url}, status {response.status}")
                except Exception as e:
                    logger.debug(f"Attempt {attempt+1} failed for {url}: {e}")
                
                await asyncio.sleep(1 + random.uniform(0, 2))
            
            logger.error(f"❌ Exhausted retries for {url}")

    async def run(self):
        """Orchestrates the full-scale scraping process."""
        await self.setup()
        profiles = await self._fetch_active_profiles()
        logger.info(f"Loaded {len(profiles)} active profiles for scraping.")
        
        connector = aiohttp.TCPConnector(limit=0, ssl=False)
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [self._scrape_and_store(session, p) for p in profiles]
            await asyncio.gather(*tasks)
            
        await self.teardown()

if __name__ == "__main__":
    config_file = Path(__file__).resolve().parent.parent / 'config' / 'config.yaml'
    task = ProfileScraperTask(str(config_file))
    try:
        asyncio.run(task.run())
    except KeyboardInterrupt:
        logger.info("Graceful shutdown initiated... 喵")
