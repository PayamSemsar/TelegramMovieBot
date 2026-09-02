"""💬 هندلرهای تلگرام"""
import asyncio
from html import escape as html_escape

from telegram import Update
from telegram.ext import ContextTypes

from config import CONFIG
from models import ContentType, MediaType
from utils import sanitize_movie_name, compute_name_hash
from crawler import crawler
from keyboards import (build_media_type_keyboard, build_season_keyboard,
                       build_episode_keyboard, build_content_type_keyboard,
                       build_results_keyboard)
from formatters import format_link_message
from session_manager import (purge_old_sessions, find_session_by_hash,
                              find_awaiting_session, create_session,
                              delete_session, clear_user_sessions,
                              get_filtered_links, sessions_lock, user_sessions)

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    name = update.effective_user.first_name or "دوست عزیز"
    text = (
        f"👋 سلام <b>{html_escape(name)}</b>!\n\n"
        "من به شما کمک می‌کنم فیلم و سریال مورد علاقه‌تون رو پیدا کنید 🎬\n\n"
        "🎥 یکی از این موارد را برای من ارسال کنید:\n\n"
        "🎬 نام فیلم\n"
        "📺 نام سریال\n"
        "🎭 نام فیلم یا سریال به همراه سال ساخت\n\n"
        "💡 <b>مثال‌ها:</b>\n"
        "• <code>Inception</code>\n"
        "• <code>Breaking Bad</code>\n"
        "• <code>Game of Thrones 2011</code>\n\n"
        "🍿 لذت ببرید!"
    )
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 راهنما", callback_data="btn_help")],
        [InlineKeyboardButton("🗑️ پاک کردن حافظه", callback_data="btn_clear")],
    ])
    await update.message.reply_text(text, parse_mode="HTML", reply_markup=kb)

async def handle_search_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    text = update.message.text.strip()

    awaiting_name, awaiting_session = find_awaiting_session(chat_id)
    if awaiting_session:
        input_type = awaiting_session.get("awaiting_input")
        name_hash = compute_name_hash(awaiting_name)
        try:
            value = int(text)
            if value < 1 or value > 100:
                await update.message.reply_text("❌ عدد بین ۱ تا ۱۰۰ وارد کنید.")
                return
            with sessions_lock:
                if input_type == "season":
                    awaiting_session["season"] = value
                    awaiting_session["awaiting_input"] = None
                    kb = build_episode_keyboard(name_hash)
                    await update.message.reply_text(
                        f"📺 <b>{html_escape(awaiting_name)}</b>\n"
                        f"🎬 فصل: <b>{value}</b>\n\n📺 <b>قسمت چندم؟</b>",
                        parse_mode="HTML", reply_markup=kb)
                elif input_type == "episode":
                    awaiting_session["episode"] = value
                    awaiting_session["awaiting_input"] = None
                    kb = build_content_type_keyboard(name_hash)
                    await update.message.reply_text(
                        f"📺 <b>{html_escape(awaiting_name)}</b>\n"
                        f"🎬 فصل: <b>{awaiting_session['season']}</b>\n"
                        f"📺 قسمت: <b>{value}</b>\n\n🎯 <b>نوع محتوا؟</b>",
                        parse_mode="HTML", reply_markup=kb)
            return
        except ValueError:
            await update.message.reply_text("❌ لطفاً فقط یک عدد معتبر وارد کنید.\nمثال: <b>5</b>", parse_mode="HTML")
            return

    movie_name = sanitize_movie_name(text)
    if not movie_name: return

    purge_old_sessions()
    name_hash = compute_name_hash(movie_name)
    create_session(chat_id, movie_name)

    kb = build_media_type_keyboard(name_hash)
    await update.message.reply_text(
        f"🎬 <b>{html_escape(movie_name)}</b>\n\n📺 <b>این فیلم است یا سریال؟</b>",
        parse_mode="HTML", reply_markup=kb)

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    try: await query.answer()
    except: pass

    data = query.data
    if not data: return
    chat_id = query.message.chat.id

    if data == "btn_help":
        from telegram import InlineKeyboardButton, InlineKeyboardMarkup
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("◀ بازگشت", callback_data="btn_home")]])
        await query.edit_message_text(
            "📖 <b>راهنما:</b>\n\n"
            "1️⃣ اسم فیلم/سریال را بفرست\n"
            "2️⃣ فیلم یا سریال را انتخاب کن\n"
            "3️⃣ (اگر سریال) فصل و قسمت را مشخص کن\n"
            "4️⃣ نوع محتوا را انتخاب کن\n"
            "5️⃣ از نتایج لذت ببر! 🍿",
            parse_mode="HTML", reply_markup=kb)
        return

    if data == "btn_home":
        await start_command(update, context)
        return

    if data == "btn_clear":
        clear_user_sessions(chat_id)
        await query.edit_message_text("🗑️ پاک شد.")
        return

    if data.startswith("set_media|"):
        _, name_hash, media_value = data.split("|")
        try: media_type = MediaType(media_value)
        except: return
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name:
            await query.edit_message_text("⏰ منقضی شده.")
            return
        with sessions_lock:
            session["media_type"] = media_type
        if media_type == MediaType.MOVIE:
            kb = build_content_type_keyboard(name_hash)
            await query.edit_message_text(
                f"🎬 <b>{html_escape(movie_name)}</b>\n📺 نوع: <b>فیلم</b>\n\n🎯 <b>نوع محتوا؟</b>",
                parse_mode="HTML", reply_markup=kb)
        else:
            kb = build_season_keyboard(name_hash)
            await query.edit_message_text(
                f"📺 <b>{html_escape(movie_name)}</b>\n📺 نوع: <b>سریال</b>\n\n🎬 <b>فصل چندم؟</b>",
                parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("back_to_media|"):
        _, name_hash = data.split("|")
        movie_name, _ = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        kb = build_media_type_keyboard(name_hash)
        await query.edit_message_text(
            f"🎬 <b>{html_escape(movie_name)}</b>\n\n📺 <b>فیلم یا سریال؟</b>",
            parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("back_to_season|"):
        _, name_hash = data.split("|")
        movie_name, _ = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        kb = build_season_keyboard(name_hash)
        await query.edit_message_text(
            f"📺 <b>{html_escape(movie_name)}</b>\n\n🎬 <b>فصل چندم؟</b>",
            parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("set_season|"):
        _, name_hash, season_value = data.split("|")
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        try: season = int(season_value)
        except: return
        with sessions_lock:
            session["season"] = season
        kb = build_episode_keyboard(name_hash)
        await query.edit_message_text(
            f"📺 <b>{html_escape(movie_name)}</b>\n🎬 فصل: <b>{season}</b>\n\n📺 <b>قسمت چندم؟</b>",
            parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("input_season|"):
        _, name_hash = data.split("|")
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        with sessions_lock:
            session["awaiting_input"] = "season"
        await query.edit_message_text(
            f"📺 <b>{html_escape(movie_name)}</b>\n\n🔢 <b>شماره فصل را تایپ کنید:</b>\nمثال: <b>3</b>",
            parse_mode="HTML")
        return

    if data.startswith("set_episode|"):
        _, name_hash, episode_value = data.split("|")
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        try: episode = int(episode_value)
        except ValueError:
            if episode_value == "all": episode = "all"
            else: return
        with sessions_lock:
            session["episode"] = episode
        kb = build_content_type_keyboard(name_hash)
        ep_display = "کل فصل" if episode == "all" else str(episode)
        await query.edit_message_text(
            f"📺 <b>{html_escape(movie_name)}</b>\n🎬 فصل: <b>{session.get('season')}</b>\n"
            f"📺 قسمت: <b>{ep_display}</b>\n\n🎯 <b>نوع محتوا؟</b>",
            parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("input_episode|"):
        _, name_hash = data.split("|")
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        with sessions_lock:
            session["awaiting_input"] = "episode"
        await query.edit_message_text(
            f"📺 <b>{html_escape(movie_name)}</b>\n🎬 فصل: <b>{session.get('season')}</b>\n\n"
            "🔢 <b>شماره قسمت را تایپ کنید:</b>\nمثال: <b>7</b>",
            parse_mode="HTML")
        return

    if data.startswith("restart|"):
        _, name_hash = data.split("|")
        movie_name, _ = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        delete_session(chat_id, movie_name)
        create_session(chat_id, movie_name)
        kb = build_media_type_keyboard(name_hash)
        await query.message.reply_text(
            f"🎬 <b>{html_escape(movie_name)}</b>\n\n📺 <b>فیلم یا سریال؟</b>",
            parse_mode="HTML", reply_markup=kb)
        return

    if data.startswith("set_type|"):
        _, name_hash, type_value = data.split("|")
        try: content_type = ContentType(type_value)
        except: return
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name:
            await query.edit_message_text("⏰ منقضی شده.")
            return
        with sessions_lock:
            session["content_type"] = content_type
        media_type = session.get("media_type", MediaType.MOVIE) or MediaType.MOVIE
        season = session.get("season")
        episode = session.get("episode")
        try:
            if media_type == MediaType.SERIES:
                ep_display = "کل فصل" if episode == "all" else str(episode)
                await query.edit_message_text(
                    f"🔍 جستجو: <b>{html_escape(movie_name)}</b>\n"
                    f"📺 فصل: {season} | قسمت: {ep_display}\n⏳ صبر کنید...",
                    parse_mode="HTML")
            else:
                await query.edit_message_text(
                    f"🔍 جستجو: <b>{html_escape(movie_name)}</b>\n⏳ صبر کنید...",
                    parse_mode="HTML")
        except: pass
        try:
            links = await asyncio.to_thread(
                crawler.find_links, movie_name, media_type, content_type,
                season, episode, False)
            with sessions_lock:
                session["links"] = links
                session["page"] = 1
                session["filter"] = "all"
            filtered = get_filtered_links(session)
            text = format_link_message(movie_name, filtered, content_type=content_type,
                media_type=media_type, season=season, episode=episode)
            show_adv = len(filtered) == 0
            kb = build_results_keyboard(name_hash, filtered, 1,
                current_filter="all", show_advanced=show_adv)
            await query.message.reply_text(text, parse_mode="HTML",
                reply_markup=kb, disable_web_page_preview=True)
        except Exception as e:
            await query.message.reply_text(f"⚠️ خطا: {e}")
        return

    if data.startswith("cancel_type|"):
        _, name_hash = data.split("|")
        movie_name, _ = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if movie_name:
            delete_session(chat_id, movie_name)
        await query.edit_message_text("❌ لغو شد.")
        return

    if data.startswith("advanced|"):
        _, name_hash = data.split("|")
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not movie_name: return
        media_type = session.get("media_type", MediaType.MOVIE) or MediaType.MOVIE
        content_type = session.get("content_type", ContentType.NORMAL) or ContentType.NORMAL
        season = session.get("season")
        episode = session.get("episode")
        try:
            ep_info = ""
            if media_type == MediaType.SERIES and season:
                ep_display = "کل فصل" if episode == "all" else str(episode)
                ep_info = f" | فصل {season} | قسمت {ep_display}"
            await query.edit_message_text(
                f"🔥 جستجوی پیشرفته <b>{html_escape(movie_name)}</b>{ep_info}\n⏳ صبر کنید...",
                parse_mode="HTML")
            links = await asyncio.to_thread(
                crawler.find_links, movie_name, media_type, content_type,
                season, episode, True)
            with sessions_lock:
                session["links"] = links
                session["advanced_searched"] = True
            filtered = get_filtered_links(session)
            text = format_link_message(movie_name, filtered, content_type=content_type,
                media_type=media_type, season=season, episode=episode, advanced=True)
            current_filter = session.get("filter", "all")
            kb = build_results_keyboard(name_hash, filtered, 1, current_filter=current_filter)
            await query.message.reply_text(text, parse_mode="HTML",
                reply_markup=kb, disable_web_page_preview=True)
        except Exception as e:
            await query.message.reply_text(f"⚠️ خطا: {e}")
        return

    if "|" not in data: return
    parts = data.split("|", 2)
    action = parts[0]

    if action in ("page", "filter") and len(parts) == 3:
        name_hash, value = parts[1], parts[2]
        movie_name, session = find_session_by_hash(chat_id, name_hash, compute_name_hash)
        if not session: return
        content_type = session.get("content_type", ContentType.NORMAL) or ContentType.NORMAL
        media_type = session.get("media_type", MediaType.MOVIE) or MediaType.MOVIE
        season = session.get("season")
        episode = session.get("episode")
        if action == "page":
            try: session["page"] = int(value)
            except: return
        else:
            session["filter"] = value
            session["page"] = 1
        filtered = get_filtered_links(session)
        text = format_link_message(movie_name, filtered, page=session["page"],
            content_type=content_type, media_type=media_type,
            season=season, episode=episode)
        current_filter = session.get("filter", "all")
        kb = build_results_keyboard(name_hash, filtered, session["page"],
            current_filter=current_filter)
        try:
            await query.edit_message_text(text, parse_mode="HTML",
                reply_markup=kb, disable_web_page_preview=True)
        except: pass

async def handle_error(update, context):
    print(f"[ERROR] {context.error}")

async def handle_reload_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """🔄 ریستارت داده‌ها بدون ریستارت ربات"""
    from data_manager import data_manager
    data_manager.reload_all()
    await update.message.reply_text("✅ داده‌ها دوباره خوانده شدند!")