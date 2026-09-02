"""🔧 توابع کمکی"""
import re
import hashlib
from typing import Optional, Tuple
from urllib.parse import urlparse, urljoin

VIDEO_EXTENSIONS = (".mp4", ".mkv", ".avi", ".mpg", ".mpeg", ".wmv", ".flv", ".mov", ".webm", ".ts", ".m4v")

QUALITY_KEYWORDS = {
    "2160p": ["2160p", "4k", "uhd"],
    "1080p": ["1080p", "bluray", "blu-ray", "fhd"],
    "720p": ["720p", "hdrip", "webrip"],
    "480p": ["480p", "dvdrip", "camrip"],
}

NOISE_DOMAINS = (
    "facebook.com", "twitter.com", "instagram.com", "youtube.com",
    "google.com", "googleapis.com", "gstatic.com", "googletagmanager",
    "doubleclick.net", "gravatar.com", "justwatch.com",
    "duckduckgo.com", "bing.com", "telegram.org", "t.me",
    "aparat.com", "namasha.com",
)

NOISE_EXTENSIONS = (".jpg", ".png", ".gif", ".css", ".js", ".ico", ".svg", ".woff", ".woff2")

NOISE_PATH_PATTERNS = (
    "ads.", "popup", "banner", "/poster/", "/backdrop/",
    "/icon_", "/portrait/", "/thumbnail", "/preview",
    "wp-content/uploads", "/assets/", "/static/", "/images/",
)

def sanitize_movie_name(text: str, max_length: int = 80) -> str:
    text = text.strip()[:max_length]
    return re.sub(r'[<>"\'\\]', '', text)

def compute_name_hash(name: str) -> str:
    return hashlib.md5(name.encode()).hexdigest()[:10]

def has_persian_chars(text: str) -> bool:
    return bool(re.search(r'[\u0600-\u06FF]', text))

def has_english_chars(text: str) -> bool:
    return bool(re.search(r'[a-zA-Z]', text))

def get_language_suggestion(name: str) -> str:
    has_fa = has_persian_chars(name)
    has_en = has_english_chars(name)
    if has_en and not has_fa:
        return "💡 <b>پیشنهاد:</b> نام را به <b>فارسی</b> امتحان کنید\nمثال: به جای <b>Inception</b> بنویسید <b>تلقین</b>"
    elif has_fa and not has_en:
        return "💡 <b>پیشنهاد:</b> نام را به <b>انگلیسی</b> امتحان کنید\nمثال: به جای <b>تلقین</b> بنویسید <b>Inception</b>"
    else:
        return "💡 <b>پیشنهاد:</b> نام را بدون سال امتحان کنید"

def extract_year(name: str) -> Tuple[str, Optional[int]]:
    match = re.search(r'\b(19|20)\d{2}\b', name)
    if match:
        year = int(match.group(0))
        clean_name = name[:match.start()].strip()
        return clean_name, year
    return name, None

def detect_quality(url: str) -> str:
    url_lower = url.lower()
    for quality, keywords in QUALITY_KEYWORDS.items():
        if any(kw in url_lower for kw in keywords):
            return quality
    return "N/A"

def detect_season_episode(text: str) -> Tuple[Optional[int], Optional[int]]:
    if not text:
        return None, None
    text_lower = text.lower()
    m = re.search(r's(\d{1,2})\s*e(\d{1,3})', text_lower)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r'\b(\d{1,2})\s*x\s*(\d{1,3})\b', text_lower)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r'season\s*(\d+).*?episode\s*(\d+)', text_lower)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r'فصل\s*[\s\-:]*(\d+).*?قسمت\s*[\s\-:]*(\d+)', text)
    if m: return int(m.group(1)), int(m.group(2))
    m = re.search(r'(?:episode|ep|قسمت)\s*[\s\-:]*(\d+)', text_lower)
    if m: return None, int(m.group(1))
    return None, None

def is_video_download(url: str) -> bool:
    url_lower = url.lower()
    if any(noise in url_lower for noise in NOISE_DOMAINS): return False
    if any(url_lower.endswith(ext) for ext in NOISE_EXTENSIONS): return False
    if any(pattern in url_lower for pattern in NOISE_PATH_PATTERNS): return False
    if any(url_lower.endswith(ext) for ext in VIDEO_EXTENSIONS): return True
    download_hints = ["/dl/", "/download/", "cdn.", "media.", "dl.", "s1.", "s2.", "s3.", "server", "stream"]
    if any(hint in url_lower for hint in download_hints): return True
    return False

def to_absolute_url(href: str, base_url: str) -> str:
    if not href: return ""
    if href.startswith("//"): return "https:" + href
    if href.startswith("/"):
        parsed = urlparse(base_url)
        return f"{parsed.scheme}://{parsed.netloc}{href}"
    if href.startswith("http"): return href
    if href.startswith("data:") or href.startswith("javascript:"): return ""
    return urljoin(base_url, href)

def is_iranian_domain(url: str) -> bool:
    try:
        domain = urlparse(url).netloc.lower()
        iranian_hints = (
            ".ir", "film2movie", "film2media", "zarfilm",
            "filmehd", "digimoviez", "upfilm", "hexdl",
            "dlfars", "takmovie", "dlrozaneh", "dibamovz",
            "gibfilm", "cinemafakher", "iranianfilm",
            "ginfilm", "film-tv", "moojo", "emimovie", "uptvs",
            "golamovie", "avaval", "yekmovie", "dibamoviez",
            "kingmovie", "nightmovie", "centerdl", "foxmovie", "30nema",
            "donyayeserial",
        )
        return any(hint in domain or hint in url for hint in iranian_hints)
    except Exception:
        return False