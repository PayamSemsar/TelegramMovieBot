"""🌐 کلاینت HTTP با پروکسی دوگانه"""
import random
import threading
import time
from typing import Dict, Optional

import cloudscraper
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

from config import CONFIG, V2RAY_PROXY
from utils import is_iranian_domain

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36",
]

class TLSAdapter(HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context(ciphers='DEFAULT@SECLEVEL=1')
        ctx.check_hostname = False
        kwargs['ssl_context'] = ctx
        return super().init_poolmanager(*args, **kwargs)

class HttpClient:
    def __init__(self):
        self._scraper_proxy = None
        self._scraper_direct = None
        self._lock = threading.Lock()

    def _get_proxy_scraper(self):
        with self._lock:
            if self._scraper_proxy is None:
                self._scraper_proxy = cloudscraper.create_scraper(
                    browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False}
                )
                self._scraper_proxy.trust_env = False
                self._scraper_proxy.proxies = {'http': V2RAY_PROXY, 'https': V2RAY_PROXY}
                self._scraper_proxy.mount('https://', TLSAdapter())
                self._scraper_proxy.headers.update({
                    "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                })
            return self._scraper_proxy

    def _get_direct_scraper(self):
        with self._lock:
            if self._scraper_direct is None:
                self._scraper_direct = cloudscraper.create_scraper(
                    browser={'browser': 'chrome', 'platform': 'windows', 'mobile': False}
                )
                self._scraper_direct.trust_env = False
                self._scraper_direct.proxies = {'http': None, 'https': None}
                self._scraper_direct.mount('https://', TLSAdapter())
                self._scraper_direct.headers.update({
                    "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                })
            return self._scraper_direct

    def reset(self, proxy=False):
        with self._lock:
            if proxy: self._scraper_proxy = None
            else: self._scraper_direct = None

    def get_random_headers(self, referer="https://www.google.com/") -> Dict[str, str]:
        return {
            "User-Agent": random.choice(USER_AGENTS),
            "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
            "Referer": referer,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }

    def fetch(self, url: str, method: str = "GET", data: Optional[Dict] = None,
              params: Optional[Dict] = None, use_proxy: bool = None) -> Optional:
        if use_proxy is None:
            use_proxy = not is_iranian_domain(url)
        scraper = self._get_proxy_scraper() if use_proxy else self._get_direct_scraper()

        for attempt in range(CONFIG.ddg_retry_attempts):
            try:
                time.sleep(random.uniform(0.5, 1.5) * (attempt + 1))
                if method == "POST":
                    response = scraper.post(url, data=data, params=params,
                        headers=self.get_random_headers(), timeout=CONFIG.request_timeout)
                else:
                    response = scraper.get(url, params=params,
                        headers=self.get_random_headers(), timeout=CONFIG.request_timeout,
                        allow_redirects=True)
                if response.status_code == 403:
                    self.reset(proxy=use_proxy)
                    time.sleep(2 * (attempt + 1))
                    continue
                if response.status_code == 429:
                    time.sleep(5 * (attempt + 1))
                    continue
                if response.status_code in (405, 503, 504):
                    return None
                response.raise_for_status()
                return response
            except Exception:
                time.sleep(random.uniform(1, 2))
        return None

http_client = HttpClient()