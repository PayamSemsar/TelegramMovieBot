"""🕷️ کراولر اصلی"""
import re
from typing import List, Optional, Union
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import OrderedDict
import threading

from config import CONFIG
from models import DownloadLink, ContentType, MediaType
from relevance import calculate_relevance_score, QUALITY_ORDER
from utils import detect_season_episode, detect_quality, is_video_download
from http_client import http_client
from search_engine import search_engine
from parsers import parser_registry

class MovieCrawler:
    def __init__(self):
        self._cache: OrderedDict = OrderedDict()
        self._cache_lock = threading.Lock()
        self._stats = {"total_searches": 0, "total_links_found": 0}

    def _cache_key(self, name, media_type, content_type, season=None, episode=None) -> str:
        mt = media_type.value if media_type else "movie"
        ct = content_type.value if content_type else "normal"
        s = f"|s{season}" if season else ""
        e = f"|e{episode}" if episode else ""
        return f"{name.lower().strip()}|{mt}|{ct}{s}{e}"

    def _get_from_cache(self, name, media_type, content_type, season=None, episode=None):
        key = self._cache_key(name, media_type, content_type, season, episode)
        with self._cache_lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        return None

    def _save_to_cache(self, name, media_type, content_type, links, season=None, episode=None):
        key = self._cache_key(name, media_type, content_type, season, episode)
        with self._cache_lock:
            self._cache[key] = links
            while len(self._cache) > CONFIG.search_cache_size:
                self._cache.popitem(last=False)

    def _extract_from_page(self, page_url, content_type, target_season, target_episode):
        response = http_client.fetch(page_url)
        if not response: return []
        ct_header = response.headers.get("Content-Type", "")
        if "text/html" not in ct_header and "application/xhtml" not in ct_header:
            if is_video_download(response.url):
                s, e = detect_season_episode(response.url)
                return [DownloadLink(url=response.url, source_page=page_url,
                                    quality=detect_quality(response.url),
                                    site_name="direct-redirect",
                                    content_type=content_type, season=s, episode=e)]
            return []
        response.encoding = response.apparent_encoding or "utf-8"
        html_content = response.text
        parser = parser_registry.get_parser(page_url)
        links = parser.extract_links(page_url, html_content, content_type,
                                     target_season, target_episode)
        for link in links:
            link.content_type = content_type if content_type else ContentType.NORMAL
            link.media_type = MediaType.SERIES if target_season else MediaType.MOVIE
        seen = set()
        unique = []
        for link in links:
            if link.url not in seen:
                seen.add(link.url)
                unique.append(link)
        return unique

    def find_links(self, name, media_type, content_type, season=None, episode=None, advanced=False):
        if content_type is None: content_type = ContentType.NORMAL
        if media_type is None: media_type = MediaType.MOVIE

        cached = self._get_from_cache(name, media_type, content_type, season, episode)
        if cached is not None and not advanced:
            return cached

        pages = search_engine.find_pages(name, media_type, content_type,
                                         season=season, episode=episode,
                                         max_pages=CONFIG.max_pages_per_query, advanced=advanced)
        if not pages: return []

        pages = pages[:CONFIG.max_sites_to_search * (2 if advanced else 1)]

        all_links = []
        with ThreadPoolExecutor(max_workers=CONFIG.max_workers) as pool:
            futures = {pool.submit(self._extract_from_page, p.url, content_type,
                                   season, episode): p for p in pages}
            for f in as_completed(futures):
                try: all_links.extend(f.result())
                except Exception: pass

        seen = set()
        deduped = []
        for link in all_links:
            if link.url not in seen:
                seen.add(link.url)
                deduped.append(link)

        # حذف generic و regex-embedded
        deduped = [l for l in deduped
                   if l.site_name != "generic"
                   and l.label != "regex-embedded"]

        for link in deduped:
            link.relevance_score = calculate_relevance_score(
                link, name, content_type, media_type, season, episode)

        deduped.sort(key=lambda x: (-x.relevance_score,
                                     QUALITY_ORDER.get(x.quality, 5)))

        if not advanced:
            self._save_to_cache(name, media_type, content_type, deduped, season, episode)

        self._stats["total_searches"] += 1
        self._stats["total_links_found"] += len(deduped)

        relevant_count = sum(1 for l in deduped if l.relevance_score >= 60)
        print(f"🔍 {name}: {len(deduped)} لینک ({relevant_count} مرتبط)")

        return deduped

crawler = MovieCrawler()