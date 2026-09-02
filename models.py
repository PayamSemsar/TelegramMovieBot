"""📦 مدل‌ها و دیتاکلاس‌ها"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional

class MediaType(Enum):
    MOVIE = "movie"
    SERIES = "series"

MEDIA_DISPLAY = {
    MediaType.MOVIE: "🎬 فیلم",
    MediaType.SERIES: "📺 سریال",
}

class ContentType(Enum):
    SUBBED = "subbed"
    DUBBED = "dubbed"
    NORMAL = "normal"
    ANY = "any"

CONTENT_DISPLAY = {
    ContentType.SUBBED: "📝 زیرنویس فارسی",
    ContentType.DUBBED: "🎙️ دوبله فارسی",
    ContentType.NORMAL: "🎬 عادی",
    ContentType.ANY: "🔍 همه موارد",
}

@dataclass
class DownloadLink:
    url: str
    source_page: str
    quality: str = "N/A"
    label: str = ""
    site_name: str = ""
    content_type: ContentType = ContentType.NORMAL
    season: Optional[int] = None
    episode: Optional[int] = None
    media_type: MediaType = MediaType.MOVIE
    relevance_score: int = 0

@dataclass
class SearchResult:
    title: str
    url: str