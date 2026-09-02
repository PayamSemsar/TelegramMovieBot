"""💾 مدیریت سشن‌های کاربر"""
import threading
from collections import OrderedDict
from typing import Optional, Tuple, Dict, List

from config import CONFIG
from models import DownloadLink

_user_sessions: OrderedDict = OrderedDict()
_sessions_lock = threading.Lock()

def purge_old_sessions():
    with _sessions_lock:
        while len(_user_sessions) > CONFIG.max_user_sessions:
            _user_sessions.popitem(last=False)

def find_session_by_hash(chat_id: int, name_hash: str, compute_hash_func) -> Tuple[Optional[str], Optional[Dict]]:
    with _sessions_lock:
        for (cid, name), session in _user_sessions.items():
            if cid == chat_id and compute_hash_func(name) == name_hash:
                return name, session
    return None, None

def find_awaiting_session(chat_id: int) -> Tuple[Optional[str], Optional[Dict]]:
    with _sessions_lock:
        for (cid, name), session in _user_sessions.items():
            if cid == chat_id and session.get("awaiting_input"):
                return name, session
    return None, None

def create_session(chat_id: int, movie_name: str) -> Dict:
    with _sessions_lock:
        _user_sessions[(chat_id, movie_name)] = {
            "links": [], "page": 1, "filter": "all",
            "media_type": None, "season": None, "episode": None,
            "content_type": None, "awaiting_input": None,
            "advanced_searched": False,
        }
        return _user_sessions[(chat_id, movie_name)]

def delete_session(chat_id: int, movie_name: str):
    with _sessions_lock:
        if (chat_id, movie_name) in _user_sessions:
            del _user_sessions[(chat_id, movie_name)]

def clear_user_sessions(chat_id: int):
    with _sessions_lock:
        for k in [k for k in _user_sessions if k[0] == chat_id]:
            del _user_sessions[k]

def get_filtered_links(session: Dict) -> List[DownloadLink]:
    links = session.get("links", [])
    qf = session.get("filter", "all")
    return links if qf == "all" else [l for l in links if l.quality == qf]

# Export lock and sessions for direct access when needed
sessions_lock = _sessions_lock
user_sessions = _user_sessions