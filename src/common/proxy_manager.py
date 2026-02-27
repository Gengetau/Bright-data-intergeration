from typing import Dict, Optional
from fake_useragent import UserAgent

class ProxyManager:
    """
    Manages Proxy configuration and Random Headers.
    Supports Bright Data integration with an automatic fallback to Local Direct Connection.
    """
    def __init__(self, config: Dict):
        bd_cfg = config.get('bright_data', {})
        self.host = bd_cfg.get('host')
        self.port = bd_cfg.get('port')
        self.username = bd_cfg.get('username')
        self.password = bd_cfg.get('password')
        self.ua = UserAgent()

    def get_proxy_url(self) -> Optional[str]:
        """
        Constructs the Bright Data proxy URL.
        Returns None to trigger local direct connection if credentials are placeholders.
        """
        if not self.username or "xxxx" in self.username or "your_zone" in self.password:
            # Fallback to direct local connection if no valid proxy config is found.
            return None
        return f"http://{self.username}:{self.password}@{self.host}:{self.port}"

    def get_random_headers(self) -> Dict[str, str]:
        """Generates randomized headers to mimic a real browser session."""
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
