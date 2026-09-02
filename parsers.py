"""🎬 پارسرهای سایت‌های فیلم"""
from typing import List, Optional, Tuple, Union
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from models import DownloadLink, ContentType
from utils import (to_absolute_url, is_video_download, detect_quality,
                   detect_season_episode, VIDEO_EXTENSIONS, NOISE_DOMAINS)
from http_client import http_client

class BaseSiteParser:
    site_name: str = "generic"
    domain_patterns: Tuple[str, ...] = ()

    def can_handle(self, url: str) -> bool:
        domain = urlparse(url).netloc.lower()
        return any(p in domain for p in self.domain_patterns)

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        raise NotImplementedError

    def _find_video_links_in_html(self, soup, page_url: str) -> List[DownloadLink]:
        links = []
        for anchor in soup.find_all("a", href=True):
            url = to_absolute_url(anchor["href"], page_url)
            if url and is_video_download(url):
                label = anchor.get_text(strip=True)[:80]
                season, episode = detect_season_episode(label + " " + url)
                links.append(DownloadLink(
                    url=url, source_page=page_url,
                    quality=detect_quality(url), label=label,
                    site_name=self.site_name, season=season, episode=episode,
                ))
        for src in soup.find_all(["source", "video"], src=True):
            url = to_absolute_url(src["src"], page_url)
            if url and is_video_download(url):
                season, episode = detect_season_episode(url)
                links.append(DownloadLink(
                    url=url, source_page=page_url,
                    quality=detect_quality(url), label="video source",
                    site_name=self.site_name, season=season, episode=episode,
                ))
        for el in soup.find_all(True):
            for attr in ("onclick", "data-href", "data-url", "data-src", "data-link"):
                val = el.get(attr, "")
                if not val: continue
                import re
                for m in re.findall(r'(https?://[^\s"\'<>]+)', val):
                    if is_video_download(m):
                        label = el.get_text(strip=True)[:80]
                        season, episode = detect_season_episode(label + " " + m)
                        links.append(DownloadLink(
                            url=m, source_page=page_url,
                            quality=detect_quality(m), label=label,
                            site_name=self.site_name, season=season, episode=episode,
                        ))
        return links

    def _follow_iframes(self, soup, page_url: str, depth: int = 0) -> List[DownloadLink]:
        if depth >= 2: return []
        links = []
        for iframe in soup.find_all("iframe", src=True):
            iframe_url = to_absolute_url(iframe["src"], page_url)
            if not iframe_url: continue
            if any(n in iframe_url for n in NOISE_DOMAINS): continue
            if "googletagmanager" in iframe_url or "analytics" in iframe_url: continue
            resp = http_client.fetch(iframe_url, use_proxy=False)
            if not resp: continue
            resp.encoding = resp.apparent_encoding or "utf-8"
            isoup = BeautifulSoup(resp.text, "lxml")
            links.extend(self._find_video_links_in_html(isoup, iframe_url))
            links.extend(self._follow_iframes(isoup, iframe_url, depth + 1))
        return links

    def _filter_by_content_type(self, links, content_type):
        if content_type is None or content_type == ContentType.ANY:
            return links
        filtered = []
        for link in links:
            combined = f"{link.label.lower()} {link.url.lower()}"
            if content_type == ContentType.SUBBED:
                if any(kw in combined for kw in ["زیرنویس", "sub", "subtitle", "فارسی", "persian", "chsub"]):
                    filtered.append(link)
                elif not any(kw in combined for kw in ["دوبله", "dubbed"]):
                    filtered.append(link)
            elif content_type == ContentType.DUBBED:
                if any(kw in combined for kw in ["دوبله", "dubbed", "dub", "persian dub"]):
                    filtered.append(link)
            else:
                filtered.append(link)
        return filtered if filtered else links

    def _filter_by_season_episode(self, links, target_season, target_episode):
        if target_season is None and target_episode is None:
            return links
        filtered = []
        for link in links:
            s, e = link.season, link.episode
            if s is None or e is None:
                ds, de = detect_season_episode(link.label + " " + link.url)
                if s is None: s = ds
                if e is None: e = de
            if target_season is not None and s is not None and s != target_season:
                continue
            if target_episode == "all":
                filtered.append(link)
            elif target_episode is not None and e is not None:
                if e == target_episode: filtered.append(link)
            else:
                filtered.append(link)
        return filtered if filtered else links


class Film2MovieParser(BaseSiteParser):
    site_name = "film2movie"
    domain_patterns = ("film2movie", "film2media", "film-tv", "filmtv")
    SELECTORS = ['.download-box', '.download-link', '.dl-box', '[class*="download"]',
                 '[class*="dl-"]', '#download', '.post-content', '.entry-content']

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        soup = BeautifulSoup(html_content, "lxml")
        links = []
        for sel in self.SELECTORS:
            for box in soup.select(sel):
                links.extend(self._find_video_links_in_html(box, page_url))
        if not links:
            links.extend(self._find_video_links_in_html(soup, page_url))
        links.extend(self._follow_iframes(soup, page_url))
        links = self._filter_by_season_episode(links, target_season, target_episode)
        return self._filter_by_content_type(links, content_type)


class ZarFilmParser(BaseSiteParser):
    site_name = "zarfilm"
    domain_patterns = ("zarfilm", "zardfilm")

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        soup = BeautifulSoup(html_content, "lxml")
        links = []
        for sel in ['.download', '.dl', '.links-box', '[class*="download"]', '.post-content']:
            for box in soup.select(sel):
                links.extend(self._find_video_links_in_html(box, page_url))
        if not links:
            links.extend(self._find_video_links_in_html(soup, page_url))
        links.extend(self._follow_iframes(soup, page_url))
        links = self._filter_by_season_episode(links, target_season, target_episode)
        return self._filter_by_content_type(links, content_type)


class DigiMoviezParser(BaseSiteParser):
    site_name = "digimoviez"
    domain_patterns = ("digimoviez", "digi-moviez")

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        soup = BeautifulSoup(html_content, "lxml")
        links = self._find_video_links_in_html(soup, page_url)
        links.extend(self._follow_iframes(soup, page_url))
        links = self._filter_by_season_episode(links, target_season, target_episode)
        return self._filter_by_content_type(links, content_type)


class HexDLParser(BaseSiteParser):
    site_name = "hexdl"
    domain_patterns = ("hexdl",)

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        soup = BeautifulSoup(html_content, "lxml")
        links = self._find_video_links_in_html(soup, page_url)
        links.extend(self._follow_iframes(soup, page_url))
        links = self._filter_by_season_episode(links, target_season, target_episode)
        return self._filter_by_content_type(links, content_type)


class GenericParser(BaseSiteParser):
    site_name = "generic"
    domain_patterns = ()

    def can_handle(self, url): return True

    def extract_links(self, page_url, html_content, content_type=ContentType.NORMAL,
                      target_season=None, target_episode=None):
        soup = BeautifulSoup(html_content, "lxml")
        links = self._find_video_links_in_html(soup, page_url)
        links.extend(self._follow_iframes(soup, page_url))
        links = self._filter_by_season_episode(links, target_season, target_episode)
        return self._filter_by_content_type(links, content_type)


class ParserRegistry:
    def __init__(self):
        self._parsers = []
        self._fallback = GenericParser()
    def register(self, p): self._parsers.append(p)
    def get_parser(self, url):
        for p in self._parsers:
            if p.can_handle(url): return p
        return self._fallback
    @property
    def supported_sites(self):
        return [p.site_name for p in self._parsers if p.site_name != "generic"]

parser_registry = ParserRegistry()
parser_registry.register(Film2MovieParser())
parser_registry.register(ZarFilmParser())
parser_registry.register(DigiMoviezParser())
parser_registry.register(HexDLParser())