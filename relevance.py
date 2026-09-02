"""🎯 سیستم امتیازدهی مرتبط بودن"""
from typing import Optional, Union
from models import DownloadLink, ContentType, MediaType
from data_manager import data_manager

RELEVANCE_THRESHOLD = data_manager.get_settings().get("relevance_threshold", 60)
TRUSTED_SITES = data_manager.get_trusted_sites()
UNTRUSTED_SITES = data_manager.get_sites().get("untrusted", [])

QUALITY_SCORES = {"2160p": 15, "1080p": 12, "720p": 10, "480p": 8, "N/A": 5}
QUALITY_ORDER = {"2160p": 0, "1080p": 1, "720p": 2, "480p": 3, "N/A": 4}

def calculate_relevance_score(link: DownloadLink, movie_name: str,
                               content_type: ContentType, media_type: MediaType,
                               season: Optional[int] = None,
                               episode: Optional[Union[int, str]] = None) -> int:
    score = 0
    url_lower = link.url.lower()
    label_lower = (link.label or "").lower()
    combined = f"{url_lower} {label_lower}"
    name_lower = movie_name.lower().strip()

    name_parts = [p for p in name_lower.split() if len(p) > 2]
    matched_parts = sum(1 for p in name_parts if p in url_lower or p in label_lower)
    if name_parts:
        score += int(40 * (matched_parts / len(name_parts)))

    name_no_space = name_lower.replace(" ", "")
    if name_no_space in url_lower.replace(" ", ""): score += 40
    if name_lower.replace(" ", "-") in url_lower: score += 30
    if name_lower.replace(" ", "_") in url_lower: score += 30

    if content_type == ContentType.SUBBED:
        if any(kw in combined for kw in ["زیرنویس", "sub", "subtitle", "فارسی", "persian", "chsub", "softsub"]):
            score += 35
        if any(kw in combined for kw in ["دوبله", "dubbed"]) and "زیرنویس" not in combined:
            score -= 25
    elif content_type == ContentType.DUBBED:
        if any(kw in combined for kw in ["دوبله", "dubbed", "dub", "persian dub"]):
            score += 35
        if any(kw in combined for kw in ["زیرنویس", "sub"]) and "دوبله" not in combined:
            score -= 20

    if media_type == MediaType.SERIES:
        if season is not None:
            if link.season == season: score += 45
            elif link.season is not None and link.season != season: score -= 35
            else:
                season_hints = [f"s{season:02d}", f"فصل{season}", f"فصل {season}"]
                if any(h in combined for h in season_hints): score += 30
        if episode is not None and episode != "all":
            if link.episode == episode: score += 45
            elif link.episode is not None and link.episode != episode: score -= 35
            else:
                episode_hints = [f"e{episode:02d}", f"قسمت{episode}", f"قسمت {episode}"]
                if any(h in combined for h in episode_hints): score += 30

    score += QUALITY_SCORES.get(link.quality, 5)

    for site, site_score in TRUSTED_SITES.items():
        if site in url_lower or (link.site_name and site in link.site_name.lower()):
            score += site_score
            break

    if any(url_lower.endswith(ext) for ext in [".mp4", ".mkv", ".avi", ".mov", ".webm"]):
        score += 20

    if any(hint in url_lower for hint in ["/dl/", "/download/", "cdn.", "dl.", ".mp4", ".mkv"]):
        score += 15

    for bad_site in UNTRUSTED_SITES:
        if bad_site in url_lower:
            score -= 60
            break

    return max(0, score)