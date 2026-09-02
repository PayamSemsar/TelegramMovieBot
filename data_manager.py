"""📦 مدیریت فایل‌های داده"""
import json
import os
import threading
from typing import Dict, List, Any, Optional

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# ═══════════════════════════════════════════════════════════════
# مقادیر پیش‌فرض (اگه فایل وجود نداشت)
# ═══════════════════════════════════════════════════════════════
DEFAULT_SETTINGS = {
    "bot_token": "7632396213:AAHFYvIfinTZhVke8KvgfwlHWY62XOmD0p4",
    "admin_id": 5017016817,
    "max_sites_to_search": 20,
    "max_pages_per_query": 25,
    "max_workers": 8,
    "request_timeout": 30,
    "ddg_retry_attempts": 2,
    "search_cache_size": 50,
    "results_per_page": 3,
    "max_movie_name_length": 80,
    "relevance_threshold": 60,
    "advanced_search_multiplier": 3,
    "sleep_between_queries_min": 0.8,
    "sleep_between_queries_max": 1.5,
}

DEFAULT_MESSAGES = {
    "welcome": "👋 سلام {name}!\n\nمن به شما کمک می‌کنم فیلم و سریال مورد علاقه‌تون رو پیدا کنید 🎬\n\n🎥 یکی از این موارد را برای من ارسال کنید:\n\n🎬 نام فیلم\n📺 نام سریال\n🎭 نام فیلم یا سریال به همراه سال ساخت",
    "movie_or_series": "🎬 <b>{name}</b>\n\n📺 <b>این فیلم است یا سریال؟</b>",
    "select_content_type": "🎯 <b>نوع محتوا؟</b>",
    "select_season": "🎬 <b>فصل چندم؟</b>",
    "select_episode": "📺 <b>قسمت چندم؟</b>",
    "searching": "⏳ در حال جستجو...",
    "no_results": "😢 هیچ لینکی پیدا نشد.\n\n💡 <b>پیشنهاد:</b>\n• نام را به فارسی امتحان کنید (اگر انگلیسی بود)\n• نام را به انگلیسی امتحان کنید (اگر فارسی بود)\n• دکمه جستجوی پیشرفته را بزنید",
    "expired_session": "⏰ جلسه منقضی شده. دوباره جستجو کنید.",
    "cancelled": "❌ لغو شد.",
    "session_cleared": "🗑️ پاک شد.",
    "type_number": "❌ لطفاً فقط یک عدد معتبر وارد کنید.",
}

class DataManager:
    """مدیریت فایل‌های داده با قابلیت ریستارت بدون ریستارت ربات"""
    
    def __init__(self):
        self._lock = threading.Lock()
        self._cache: Dict[str, Any] = {}
        self._ensure_data_dir()
        self._create_default_files()
    
    def _ensure_data_dir(self):
        os.makedirs(DATA_DIR, exist_ok=True)
    
    def _create_default_files(self):
        """اگه فایل‌ها وجود ندارن، مقادیر پیش‌فرض رو بساز"""
        defaults = {
            "queries.json": DEFAULT_QUERIES,
            "sites.json": DEFAULT_SITES,
            "settings.json": DEFAULT_SETTINGS,
            "messages.json": DEFAULT_MESSAGES,
        }
        for filename, default_data in defaults.items():
            filepath = os.path.join(DATA_DIR, filename)
            if not os.path.exists(filepath):
                self.save_json(filename, default_data)
    
    def load_json(self, filename: str, default: Any = None) -> Any:
        with self._lock:
            filepath = os.path.join(DATA_DIR, filename)
            if not os.path.exists(filepath):
                return default or {}
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                print(f"⚠️ خطا در خواندن {filename}: {e}")
                return default or {}
    
    def save_json(self, filename: str, data: Any):
        self._ensure_data_dir()
        filepath = os.path.join(DATA_DIR, filename)
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def get(self, filename: str, key: str = None, default: Any = None) -> Any:
        """دریافت داده با کش"""
        cache_key = f"{filename}:{key}" if key else filename
        
        if cache_key not in self._cache:
            data = self.load_json(filename)
            if key:
                self._cache[cache_key] = data.get(key, default)
            else:
                self._cache[cache_key] = data
        
        return self._cache[cache_key]
    
    def reload_all(self):
        """ریستارت کش و خواندن دوباره فایل‌ها"""
        with self._lock:
            self._cache.clear()
    
    def update_setting(self, key: str, value: Any):
        """بروزرسانی یک تنظیم"""
        settings = self.load_json("settings.json")
        settings[key] = value
        self.save_json("settings.json", settings)
        self._cache.pop("settings.json", None)
    
    def add_query(self, content_type: str, media_type: str, query: str):
        """اضافه کردن کوئری جدید"""
        queries = self.load_json("queries.json")
        key = f"{media_type}.{content_type}"
        if key not in queries:
            queries[key] = []
        if query not in queries[key]:
            queries[key].append(query)
            self.save_json("queries.json", queries)
            self._cache.pop("queries.json", None)
    
    def remove_query(self, content_type: str, media_type: str, query: str):
        """حذف کوئری"""
        queries = self.load_json("queries.json")
        key = f"{media_type}.{content_type}"
        if key in queries and query in queries[key]:
            queries[key].remove(query)
            self.save_json("queries.json", queries)
            self._cache.pop("queries.json", None)
    
    def get_queries(self, media_type: str, content_type: str) -> List[str]:
        """دریافت کوئری‌ها برای یک نوع خاص"""
        queries = self.load_json("queries.json")
        key = f"{media_type}.{content_type}"
        return queries.get(key, [])
    
    def get_all_queries(self) -> Dict[str, List[str]]:
        """دریافت همه کوئری‌ها"""
        return self.load_json("queries.json")
    
    def get_sites(self) -> Dict[str, Any]:
        """دریافت سایت‌ها"""
        return self.load_json("sites.json")
    
    def get_trusted_sites(self) -> Dict[str, int]:
        """دریافت سایت‌های مورد اعتماد با امتیاز"""
        sites = self.load_json("sites.json")
        return {site["domain"]: site["score"] 
                for site in sites.get("trusted", [])}
    
    def get_noise_domains(self) -> List[str]:
        """دریافت دامنه‌های نامعتبر"""
        sites = self.load_json("sites.json")
        return sites.get("noise_domains", [])
    
    def get_settings(self) -> Dict[str, Any]:
        """دریافت تنظیمات"""
        return self.load_json("settings.json", DEFAULT_SETTINGS)
    
    def get_messages(self) -> Dict[str, str]:
        """دریافت پیام‌ها"""
        return self.load_json("messages.json", DEFAULT_MESSAGES)
    
    def get_message(self, key: str, **kwargs) -> str:
        """دریافت یک پیام خاص با جایگزینی متغیرها"""
        messages = self.get_messages()
        msg = messages.get(key, "")
        try:
            return msg.format(**kwargs)
        except (KeyError, ValueError):
            return msg

# ═══════════════════════════════════════════════════════════════
# مقادیر پیش‌فرض کوئری‌ها
# ═══════════════════════════════════════════════════════════════
DEFAULT_QUERIES = {
    # فیلم - زیرنویس
    "movie.subbed": [
        'site:film2movie.cc "{name}" زیرنویس',
        'site:film2media.cc "{name}" زیرنویس',
        'site:zarfilm.com "{name}" زیرنویس',
        'site:filmehd.com "{name}" زیرنویس',
        'دانلود فیلم "{name}" با زیرنویس فارسی',
        'دانلود "{name}" زیرنویس فارسی چسبیده',
        'دانلود "{name}" زیرنویس فارسی لینک مستقیم',
        'دانلود "{name}" زیرنویس فارسی 1080p',
        'دانلود "{name}" زیرنویس فارسی 720p',
    ],
    # فیلم - دوبله
    "movie.dubbed": [
        'site:film2movie.cc "{name}" دوبله',
        'site:film2media.cc "{name}" دوبله',
        'site:zarfilm.com "{name}" دوبله',
        'دانلود فیلم "{name}" دوبله فارسی',
        'دانلود "{name}" با دوبله فارسی',
        'دانلود "{name}" دوبله فارسی لینک مستقیم',
        'دانلود "{name}" دوبله فارسی 1080p',
    ],
    # فیلم - عادی
    "movie.normal": [
        'site:film2movie.cc "{name}"',
        'site:film2media.cc "{name}"',
        'site:zarfilm.com "{name}"',
        'site:filmehd.com "{name}"',
        'site:digimoviez.com "{name}"',
        'site:hexdl.com "{name}"',
        'دانلود فیلم "{name}"',
        'دانلود "{name}" لینک مستقیم',
        'دانلود "{name}" 1080p',
        'دانلود "{name}" 720p',
    ],
    # فیلم - همه
    "movie.any": [
        'site:film2movie.cc "{name}"',
        'دانلود "{name}"',
        'دانلود فیلم "{name}"',
    ],
    # سریال - زیرنویس
    "series.subbed": [
        'site:film2movie.cc "{name}" فصل {season}',
        'site:zarfilm.com "{name}" فصل {season}',
        'دانلود سریال "{name}" فصل {season} قسمت {episode} زیرنویس فارسی',
        'دانلود "{name}" فصل {season} قسمت {episode} با زیرنویس',
    ],
    # سریال - دوبله
    "series.dubbed": [
        'site:film2movie.cc "{name}" دوبله فصل {season}',
        'دانلود سریال "{name}" فصل {season} قسمت {episode} دوبله فارسی',
    ],
    # سریال - عادی
    "series.normal": [
        'site:film2movie.cc "{name}" فصل {season}',
        'site:donyayeserial.com "{name}"',
        'دانلود سریال "{name}" فصل {season} قسمت {episode}',
    ],
    # سریال - همه
    "series.any": [
        'site:film2movie.cc "{name}"',
        'دانلود سریال "{name}"',
    ],
    # سریال - فصل کامل
    "series_season.subbed": [
        'site:film2movie.cc "{name}" فصل {season} کامل',
        'دانلود سریال "{name}" فصل {season} کامل زیرنویس فارسی',
    ],
    "series_season.dubbed": [
        'دانلود سریال "{name}" فصل {season} کامل دوبله فارسی',
    ],
    "series_season.normal": [
        'site:film2movie.cc "{name}" فصل {season}',
        'دانلود سریال "{name}" فصل {season} کامل',
    ],
    "series_season.any": [
        'site:film2movie.cc "{name}"',
        'دانلود سریال "{name}"',
    ],
}

# ═══════════════════════════════════════════════════════════════
# مقادیر پیش‌فرض سایت‌ها
# ═══════════════════════════════════════════════════════════════
DEFAULT_SITES = {
    "trusted": [
        {"domain": "film2movie", "score": 30, "url": "film2movie.cc"},
        {"domain": "film2media", "score": 30, "url": "film2media.cc"},
        {"domain": "zarfilm", "score": 28, "url": "zarfilm.com"},
        {"domain": "filmehd", "score": 28, "url": "filmehd.com"},
        {"domain": "digimoviez", "score": 28, "url": "digimoviez.com"},
        {"domain": "hexdl", "score": 28, "url": "hexdl.com"},
        {"domain": "upfilm", "score": 25, "url": "upfilm.ir"},
        {"domain": "dlrozaneh", "score": 25, "url": "dlrozaneh.ir"},
        {"domain": "takmovie", "score": 25, "url": "takmovie.ir"},
        {"domain": "gibfilm", "score": 25, "url": "gibfilm.com"},
        {"domain": "dlfars", "score": 25, "url": "dlfars.pw"},
        {"domain": "donyayeserial", "score": 25, "url": "donyayeserial.com"},
        {"domain": "moojo", "score": 22, "url": "moojo.ir"},
        {"domain": "emimovie", "score": 22, "url": "emimovie.com"},
    ],
    "noise_domains": [
        "facebook.com", "twitter.com", "instagram.com", "youtube.com",
        "google.com", "googleapis.com", "gstatic.com",
        "duckduckgo.com", "bing.com", "telegram.org",
        "aparat.com", "namasha.com", "justwatch.com",
    ],
    "untrusted": [
        "justwatch", "chili", "airtel", "hotstar", "tpb", "torrent", "piratebay"
    ],
}

data_manager = DataManager()