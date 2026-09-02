"""📝 فرمت پیام‌ها"""
from typing import List, Optional, Union
from html import escape as html_escape

from config import CONFIG
from models import DownloadLink, ContentType, MediaType, CONTENT_DISPLAY, MEDIA_DISPLAY
from relevance import RELEVANCE_THRESHOLD
from utils import get_language_suggestion

QUALITY_EMOJI = {"2160p": "🔴", "1080p": "🟢", "720p": "🟡", "480p": "🟣", "N/A": "⚪"}

def format_link_message(name, links, page=1, content_type=ContentType.NORMAL,
                         media_type=MediaType.MOVIE, season=None, episode=None, advanced=False) -> str:
    if content_type is None: content_type = ContentType.NORMAL
    type_display = CONTENT_DISPLAY.get(content_type, "🎬 عادی")
    media_display = MEDIA_DISPLAY.get(media_type, "🎬 فیلم")

    if not links:
        suggestion = get_language_suggestion(name)
        msg = (
            f"🔍 جستجو برای: <b>{html_escape(name)}</b>\n"
            f"📺 نوع: <b>{media_display}</b>\n"
        )
        if media_type == MediaType.SERIES and season:
            ep_str = episode if episode != 'all' else 'کل فصل'
            msg += f"🎬 فصل: <b>{season}</b> | قسمت: <b>{ep_str}</b>\n"
        msg += (
            f"🎯 محتوا: <b>{type_display}</b>\n"
            "😢 هیچ لینکی پیدا نشد.\n\n"
            f"{suggestion}\n\n"
            "🔥 دکمه <b>جستجوی پیشرفته</b> را هم امتحان کنید"
        )
        return msg

    per_page = CONFIG.results_per_page
    total = len(links)
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    start = (page - 1) * per_page
    end = min(start + per_page, total)
    page_links = links[start:end]

    relevant_total = sum(1 for l in links if l.relevance_score >= RELEVANCE_THRESHOLD)
    other_total = total - relevant_total

    adv_tag = " 🔥 <b>(پیشرفته)</b>" if advanced else ""
    lines = [f"<b>{html_escape(name)}</b>{adv_tag}", ""]

    if media_type == MediaType.SERIES:
        ep_str = f"قسمت {episode}" if episode != "all" else "کل فصل"
        lines.append(f"📺 <b>سریال</b> | فصل {season} | {ep_str}")
    else:
        lines.append("🎬 <b>فیلم</b>")
    lines.append(f"🎯 {type_display}")
    lines.append(f"📊 <b>{total}</b> لینک | 🎯 {relevant_total} مرتبط | 📎 {other_total} سایر")
    lines.append(f"📄 صفحه {page}/{total_pages}")
    lines.append("")

    for i, link in enumerate(page_links, 1):
        idx = start + i
        emoji = QUALITY_EMOJI.get(link.quality, "⚪")
        relevance_tag = "🎯" if link.relevance_score >= RELEVANCE_THRESHOLD else "📎"

        se_info = ""
        if link.season is not None:
            se_info = f" [S{link.season:02d}"
            if link.episode is not None:
                se_info += f"E{link.episode:02d}"
            se_info += "]"

        lines.append(f"<b>[{idx}]</b> {relevance_tag} {emoji} <b>{link.quality}</b>{se_info}")

        if link.site_name and link.site_name != "generic":
            lines.append(f"   📁 <i>{html_escape(link.site_name)}</i>")

        if link.label and link.label != "regex-embedded" and link.label != "html-embed":
            lines.append(f"   🏷️ {html_escape(link.label[:50])}")

        lines.append(f"   🔗 {html_escape(link.url[:300])}")
        lines.append("")

    result = "\n".join(lines)
    if len(result) > 3900:
        result = result[:3850] + "\n... (ادامه در صفحات بعدی)"
    return result