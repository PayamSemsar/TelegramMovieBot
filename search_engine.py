"""🔍 موتور جستجو با کوئری‌های فارسی"""
import time
import re
from typing import List, Optional, Union
from urllib.parse import unquote

from bs4 import BeautifulSoup

from models import ContentType, MediaType, SearchResult
from utils import NOISE_DOMAINS, extract_year
from http_client import http_client
from data_manager import data_manager

class SearchEngine:
    DDG_URL = "https://html.duckduckgo.com/html/"
    DDG_URL_ALT = "https://lite.duckduckgo.com/lite/"

    def __init__(self):
        self._stats = {"searches": 0, "requests": 0}

    def _get_queries(self, media_type: MediaType, content_type: ContentType,
                     season: Optional[int] = None, episode: Optional[Union[int, str]] = None,
                     advanced: bool = False) -> List[str]:
        """دریافت کوئری‌ها از فایل"""
        queries = []
        
        if advanced:
            # جستجوی پیشرفته: همه کوئری‌ها
            for ct in ["subbed", "dubbed", "normal", "any"]:
                if media_type == MediaType.SERIES:
                    if episode == "all" or episode is None:
                        queries.extend(data_manager.get_queries("series_season", ct))
                    else:
                        queries.extend(data_manager.get_queries("series", ct))
                else:
                    queries.extend(data_manager.get_queries("movie", ct))
        else:
            # جستجوی عادی: فقط کوئری‌های نوع انتخاب شده
            ct_value = content_type.value if content_type else "normal"
            if media_type == MediaType.SERIES:
                if episode == "all" or episode is None:
                    queries = data_manager.get_queries("series_season", ct_value)
                else:
                    queries = data_manager.get_queries("series", ct_value)
            else:
                queries = data_manager.get_queries("movie", ct_value)
        
        return queries

    def _extract_ddg_url(self, href: str) -> str:
        if not href: return ""
        if "uddg=" in href:
            match = re.search(r"uddg=([^&]+)", href)
            if match: return unquote(match.group(1))
        if href.startswith("//"): return "https:" + href
        if href.startswith("http"): return href
        return ""

    def _parse_ddg_html(self, html_text: str, max_results: int) -> List[SearchResult]:
        soup = BeautifulSoup(html_text, "lxml")
        results = []
        seen = set()
        for selector in [".result .result__title a", ".result__title a", "a.result__a", ".result a[href]"]:
            for el in soup.select(selector):
                href = el.get("href", "")
                url = self._extract_ddg_url(href)
                if url and url not in seen and "duckduckgo.com" not in url:
                    if not any(n in url for n in NOISE_DOMAINS):
                        seen.add(url)
                        title = el.get_text(strip=True)
                        if title and len(title) > 3:
                            results.append(SearchResult(title=title, url=url))
            if results: break
            if len(results) >= max_results: break
        return results[:max_results]

    def _search_ddg(self, query: str, max_results: int = 15) -> List[SearchResult]:
        self._stats["requests"] += 1
        for endpoint in [self.DDG_URL, self.DDG_URL_ALT]:
            response = http_client.fetch(endpoint, method="POST",
                data={"q": query, "b": ""}, use_proxy=True)
            if not response: continue
            ct = response.headers.get("Content-Type", "")
            if "text/html" not in ct: continue
            response.encoding = response.apparent_encoding or "utf-8"
            html_text = response.text
            if "anomaly" in html_text.lower() or "captcha" in html_text.lower():
                continue
            results = self._parse_ddg_html(html_text, max_results)
            if results:
                return results
        return []

    def _search_bing(self, query: str, max_results: int = 15) -> List[SearchResult]:
        response = http_client.fetch("https://www.bing.com/search",
            params={"q": query, "count": 30}, use_proxy=True)
        if not response: return []
        soup = BeautifulSoup(response.text, "lxml")
        results = []
        for li in soup.select("li.b_algo"):
            a = li.select_one("h2 a")
            if a and a.has_attr("href"):
                url = a["href"]
                if not any(n in url for n in NOISE_DOMAINS):
                    results.append(SearchResult(title=a.get_text(strip=True), url=url))
            if len(results) >= max_results: break
        return results

    def find_pages(self, movie_name: str, media_type: MediaType,
                   content_type: ContentType, season: Optional[int] = None,
                   episode: Optional[Union[int, str]] = None,
                   max_pages: int = None, advanced: bool = False) -> List[SearchResult]:
        settings = data_manager.get_settings()
        max_pages = max_pages or settings.get("max_pages_per_query", 25)
        if content_type is None: content_type = ContentType.NORMAL
        if media_type is None: media_type = MediaType.MOVIE

        clean_name, year = extract_year(movie_name)
        query_templates = self._get_queries(media_type, content_type, season, episode, advanced)
        
        queries = []
        for q in query_templates:
            try:
                formatted = q.format(
                    name=clean_name,
                    season=season or 1,
                    episode=episode if episode != "all" else 1
                )
                queries.append(formatted)
            except (KeyError, ValueError):
                try:
                    formatted = q.format(name=clean_name, season=season or 1)
                    queries.append(formatted)
                except: pass

        if year:
            if media_type == MediaType.SERIES:
                queries.append(f'دانلود سریال "{clean_name}" {year}')
            else:
                queries.append(f'دانلود فیلم "{clean_name}" {year}')

        if advanced:
            max_pages = max_pages * settings.get("advanced_search_multiplier", 3)

        all_results = []
        seen_urls = set()

        sleep_min = settings.get("sleep_between_queries_min", 0.8)
        sleep_max = settings.get("sleep_between_queries_max", 1.5)

        for query in queries:
            if len(all_results) >= max_pages: break
            results = self._search_ddg(query, max_results=max(8, max_pages - len(all_results)))
            time.sleep((sleep_min + sleep_max) / 2)
            if not results:
                results = self._search_bing(query, max_results=max(8, max_pages - len(all_results)))
            for r in results:
                if r.url not in seen_urls:
                    seen_urls.add(r.url)
                    all_results.append(r)

        self._stats["searches"] += 1
        return all_results[:max_pages]

search_engine = SearchEngine()