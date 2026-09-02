"""⌨️ کیبوردهای تلگرام"""
from typing import List, Optional, Union

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from config import CONFIG
from models import DownloadLink, ContentType, MediaType
from relevance import RELEVANCE_THRESHOLD

def build_media_type_keyboard(name_hash: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🎬 فیلم", callback_data=f"set_media|{name_hash}|movie"),
         InlineKeyboardButton("📺 سریال", callback_data=f"set_media|{name_hash}|series")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"cancel_type|{name_hash}")],
    ])

def build_season_keyboard(name_hash: str) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for i in range(1, 9):
        row.append(InlineKeyboardButton(str(i), callback_data=f"set_season|{name_hash}|{i}"))
        if len(row) == 4:
            buttons.append(row)
            row = []
    if row: buttons.append(row)
    buttons.append([InlineKeyboardButton("🔢 عدد دیگه", callback_data=f"input_season|{name_hash}")])
    buttons.append([InlineKeyboardButton("◀ بازگشت", callback_data=f"back_to_media|{name_hash}"),
                    InlineKeyboardButton("❌ لغو", callback_data=f"cancel_type|{name_hash}")])
    return InlineKeyboardMarkup(buttons)

def build_episode_keyboard(name_hash: str) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for i in range(1, 11):
        row.append(InlineKeyboardButton(str(i), callback_data=f"set_episode|{name_hash}|{i}"))
        if len(row) == 5:
            buttons.append(row)
            row = []
    if row: buttons.append(row)
    buttons.append([InlineKeyboardButton("📚 کل فصل", callback_data=f"set_episode|{name_hash}|all")])
    buttons.append([InlineKeyboardButton("🔢 عدد دیگه", callback_data=f"input_episode|{name_hash}")])
    buttons.append([InlineKeyboardButton("◀ بازگشت", callback_data=f"back_to_season|{name_hash}"),
                    InlineKeyboardButton("❌ لغو", callback_data=f"cancel_type|{name_hash}")])
    return InlineKeyboardMarkup(buttons)

def build_content_type_keyboard(name_hash: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📝 زیرنویس فارسی", callback_data=f"set_type|{name_hash}|subbed"),
         InlineKeyboardButton("🎙️ دوبله فارسی", callback_data=f"set_type|{name_hash}|dubbed")],
        [InlineKeyboardButton("🎬 عادی", callback_data=f"set_type|{name_hash}|normal"),
         InlineKeyboardButton("🔍 همه موارد", callback_data=f"set_type|{name_hash}|any")],
        [InlineKeyboardButton("❌ لغو", callback_data=f"cancel_type|{name_hash}")],
    ])

def build_results_keyboard(name_hash: str, links: List[DownloadLink], page: int,
                           current_filter: str = "all", show_advanced: bool = False) -> InlineKeyboardMarkup:
    buttons = []
    if not links or show_advanced:
        buttons.append([InlineKeyboardButton("🔍 جستجوی پیشرفته‌تر", callback_data=f"advanced|{name_hash}")])
        buttons.append([InlineKeyboardButton("🔄 شروع مجدد", callback_data=f"restart|{name_hash}")])
        return InlineKeyboardMarkup(buttons)

    per_page = CONFIG.results_per_page
    total_pages = max(1, (len(links) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))

    nav = []
    if page > 1: nav.append(InlineKeyboardButton("◀ قبلی", callback_data=f"page|{name_hash}|{page-1}"))
    if page < total_pages: nav.append(InlineKeyboardButton("بعدی ▶", callback_data=f"page|{name_hash}|{page+1}"))
    if nav: buttons.append(nav)

    qualities = sorted(set(l.quality for l in links),
                       key=lambda q: {"2160p":0,"1080p":1,"720p":2,"480p":3,"N/A":4}.get(q,5))

    if current_filter != "all" and current_filter in qualities:
        buttons.append([
            InlineKeyboardButton(
                f"🎯 نمایش همه کیفیت‌ها ({len(links)})",
                callback_data=f"filter|{name_hash}|all"
            )
        ])

    if len(qualities) > 1:
        row = []
        for q in qualities:
            if q == current_filter:
                label = f"✅ {q}" if q != "N/A" else "✅ سایر"
            else:
                label = q if q != "N/A" else "سایر"
            cnt = sum(1 for l in links if l.quality == q)
            row.append(InlineKeyboardButton(f"{label} ({cnt})", callback_data=f"filter|{name_hash}|{q}"))
        for i in range(0, len(row), 3):
            buttons.append(row[i:i+3])

    buttons.append([
        InlineKeyboardButton("🔍 پیشرفته", callback_data=f"advanced|{name_hash}"),
        InlineKeyboardButton("🔄 شروع مجدد", callback_data=f"restart|{name_hash}"),
    ])
    return InlineKeyboardMarkup(buttons)