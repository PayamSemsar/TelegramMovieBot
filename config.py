"""⚙️ تنظیمات ربات"""
import os
from dataclasses import dataclass, field
from data_manager import data_manager

V2RAY_PROXY = os.environ.get("V2RAY_PROXY", "http://127.0.0.1:10808")
os.environ["HTTP_PROXY"] = V2RAY_PROXY
os.environ["HTTPS_PROXY"] = V2RAY_PROXY

@dataclass(frozen=True)
class BotConfig:
    bot_token: str = field(default_factory=lambda: data_manager.get_settings().get(
        "bot_token", os.environ.get("BOT_TOKEN", "")))
    admin_id: int = field(default_factory=lambda: data_manager.get_settings().get("admin_id", 0))
    max_sites_to_search: int = field(default_factory=lambda: data_manager.get_settings().get("max_sites_to_search", 20))
    max_pages_per_query: int = field(default_factory=lambda: data_manager.get_settings().get("max_pages_per_query", 25))
    max_workers: int = field(default_factory=lambda: data_manager.get_settings().get("max_workers", 8))
    request_timeout: int = field(default_factory=lambda: data_manager.get_settings().get("request_timeout", 30))
    ddg_retry_attempts: int = field(default_factory=lambda: data_manager.get_settings().get("ddg_retry_attempts", 2))
    search_cache_size: int = field(default_factory=lambda: data_manager.get_settings().get("search_cache_size", 50))
    max_user_sessions: int = field(default_factory=lambda: data_manager.get_settings().get("max_user_sessions", 200))
    results_per_page: int = field(default_factory=lambda: data_manager.get_settings().get("results_per_page", 3))
    max_movie_name_length: int = field(default_factory=lambda: data_manager.get_settings().get("max_movie_name_length", 80))

CONFIG = BotConfig()