"""Playground-specific Daedalus routing helpers (no heavy agent imports)."""
from __future__ import annotations

import re

_CHAT_SMALLTALK = (
    "здравей", "как си", "добър ден", "hi", "hello",
    "благодар", "thanks", "супер", "добре", "окей", "ок",
    "мислиш ли", "какво смяташ", "не ми харесва", "защо е така",
    "общоприети", "как се настройва", "поговорим",
)
# Whole words, not substrings. Found 2026-12-06: "hi" matched "this", "ship" and "high", and "ок" matched "покриви",
# so most real game requests ("a shooter with this neon ship", "лисица, която скача по покриви") went to plain chat
# and nothing was built. "благодар" is a stem ("благодаря", "благодарско"); the rest are words or phrases.
_SMALLTALK_RE = re.compile(
    r"(?<!\w)(?:" + "|".join(re.escape(k) + (r"\w*" if k == "благодар" else "") for k in _CHAT_SMALLTALK)
    + r")(?!\w)",
    re.I,
)


def is_playground_work_session(session_id: str, user_message: str) -> bool:
    """True when the turn must run the full agent loop (tools, NEED_*), not chat fast-path."""
    sid = (session_id or "").strip().lower()
    if sid.startswith((
        "playground:",
        "pg-",
        "pg_auto",
        "autopilot",
        "pg-auto",
    )):
        return True
    msg = user_message or ""
    return (
        "[🎮 PLAYGROUND РЕЖИМ" in msg
        or "[🔬 PLAYGROUND ПРОУЧВАНЕ" in msg
        or "[AUTOPILOT PLAYGROUND" in msg.upper()
    )


def treat_as_conversational(
    user_message: str,
    *,
    nav_intent: str = "",
    block_chat: bool = False,
) -> bool:
    """Whether to skip native-tool discovery / NEED_BATCH planning.

    Build mode and Playground work sessions always keep tools. Navigator
    falling back to intent=chat (cheap Haiku down) must not strip math3d
    / spatial / game_canon from a "направи игра" turn.
    """
    if block_chat:
        return False
    msg = user_message or ""
    from .game_engineer import wants_game_build

    if wants_game_build(msg):      # "направи тетрис" is short, and still a build (whatever a cheap navigator says)
        return False
    if (nav_intent or "").strip().lower() == "chat":
        return True
    if len(msg) < 40:
        return True
    return bool(_SMALLTALK_RE.search(msg))


def native_build_system(user_message: str, *, kind: str = "", intent: str = "") -> str:
    """System prompt for Playground/game native-tool rounds — build, do not recon."""
    from .tool_router import format_system, route, run_consult

    rt = route(user_message or "", kind=kind, intent=intent)
    _log, extra = run_consult(rt)
    return format_system(rt, extra=extra, user_message=user_message)
