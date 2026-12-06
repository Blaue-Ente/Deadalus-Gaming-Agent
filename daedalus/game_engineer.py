"""Wiring hub — game engineer knowledge must run on the build path, not only sit in RAG.

Used by the chat agent, autopilot, Game Studio gates, job contract, and planner
addenda. Native tools remain ``math3d`` / ``spatial`` / ``game_lint`` / ``profiler``.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# Latin words end at a word boundary; Bulgarian ones are stems, because the language inflects: "игра" must also match
# "играта", "игри" and "игричка", "платформър" also "платформъра". Found 2026-12-06: "направи тетрис", "Създай
# космически шутър" and "Направи ми платформър с лисица…" were not games at all and went to plain chat.
_GAME_RE = re.compile(
    r"\b(?:game|games|gameplay|godot|unity|phaser|three\.?js|webgpu|webgl|canvas|playground|demo|"
    r"racer|racing|gdscript|platformer|shooter|shmup|rpg|jrpg|roguelike|roguelite|metroidvania|voxel|"
    r"snake|tetris|pong|breakout|arkanoid|asteroids|pac-?man|flappy|sokoban|minesweeper|match-?3|"
    r"tower[- ]defen[cs]e|bullet[- ]hell|endless[- ]runner|auto-?runner|beat[- ]?'?em[- ]up|"
    r"dungeon[- ]crawler|arcade|puzzle game|card game|idle game|clicker)\b"
    r"|\.tscn\b"
    r"|\b(?:игр[аиуеоя]?\w*|геймплей\w*|платформър\w*|платформинг\w*|шутър\w*|стрелялк\w*|стрелб\w*|"
    r"пъзел\w*|тетрис\w*|змия|змии|змийк\w*|понг\w*|арканоид\w*|аркад\w*|рейсър\w*|състезани\w*|"
    r"състезателн\w*|гонк\w*|писта\w*|лабиринт\w*|рпг|ролев\w*|подземи\w*|куест\w*|босов\w*|"
    r"камера\w*|спрайт\w*)",
    re.I,
)
# The narrow game test: the owner asked for a game (mentor_lead's gates, the build prompt, the game kit). Genre and
# title words name a game in either language (2026-12-06: "Направи ми платформър с лисица" and "направи тетрис" had no
# "игра" in them, so they got no handbook, no tests and no lead). Still no "player", "level" or "canvas".
GAME_WORDS = re.compile(
    r"\b(games?|arcade|platformer|shooter|shmup|roguelike|roguelite|metroidvania|snake|tetris|pong|breakout|"
    r"arkanoid|asteroids|flappy|sokoban|minesweeper|pac-?man|tower[- ]defen[cs]e|bullet[- ]hell|endless[- ]runner)\b"
    r"|игр[аиуё]|платформър|шутър|стрелялк|тетрис|змийк|арканоид|аркад|рейсър|spiel|\bjeu|juego",
    re.I,
)
# A request to make or change something (not a question about it). Bulgarian stems again.
_BUILD_VERB_RE = re.compile(
    r"\b(?:make|build|create|write|code|develop|generate|design|prototype|add|change|fix|turn)\b"
    r"|\b(?:направ\w*|създа\w*|напиш\w*|постро\w*|изград\w*|сглоб\w*|генерир\w*|искам|добав\w*|"
    r"промен\w*|поправ\w*|оправ\w*|пренаправ\w*)",
    re.I,
)
_HEAVY_RE = re.compile(
    r"\b(quaternion|slerp|ray[- ]?cast|ray[- ]?triangle|octree|quadtree|bvh|"
    r"simd|lag compensation|client-side prediction|broadphase|"
    r"custom physics|shader|glsl|hlsl)\b",
    re.I,
)
_NESTED_COLLIDE = re.compile(
    r"for\s*\([^;)]+\)\s*\{.{0,800}?for\s*\([^;)]+\).{0,800}?"
    r"(distance|length\s*\(|collid|overlaps|intersects|vector3\.distance)",
    re.I | re.S,
)
_NESTED_JS = re.compile(
    r"for\s*\(\s*(const|let|var)\s+\w+\s+of\s+\w+.\{0,600}?"
    r"for\s*\(\s*(const|let|var)\s+\w+\s+of\s+\w+.\{0,600}?"
    r"(distanceTo|manhattan|collid|overlaps)",
    re.I | re.S,
)

_SCAN_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".gd", ".cs", ".cpp", ".cc", ".h", ".hpp"}

PROMPT_BLOCK = """\
━━━ GAME ENGINEER CONTRACT (harness — use the tools) ━━━
You are building a game. Knowledge in RAG is not enough — call tools.
1. Custom 3D math (SLERP, rays, look-at, projection) → math3d with claimed.
2. Collision / many entities → spatial(action=advise) BEFORE nested for-loops. Grid/quad/octree/BVH; O(N²) only for tiny N.
3. C++ vectors → GLM or DirectXMath (game_canon ids glm / directxmath), then game_lint. Not a home-grown vec class.
4. Frame spikes → profiler (kind=tracy for Tracy CSV). RenderDoc captures happen on the owner's machine — do not fake them here.
5. Need a worked engine example → game_canon study/open/chunk (milo-path, awesome-engine, engine-arch-samples, unity-chop wiki). Steal structure; never copy assets, books, or Chop Chop.
Load skill senior_tools if the body is not already in context.
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""


def looks_like_game(text: str, *, kind: str = "", intent: str = "") -> bool:
    blob = f"{text or ''} {kind or ''} {intent or ''}"
    if (kind or "").lower() in ("godot", "unity", "phaser"):
        return True
    if "playground" in blob.lower():
        return True
    return bool(_GAME_RE.search(blob))


def asks_for_game(text: str) -> bool:
    """The words ask for a game (narrow: "canvas", "demo" or "player" alone do not)."""
    return bool(GAME_WORDS.search(text or ""))


def wants_game_build(text: str) -> bool:
    """The owner asks to make or change a game ("направи тетрис", "make a snake game"): never a chat-only turn,
    however short. A question that only names a game ("what do you think of Tetris?") is not."""
    return looks_like_game(text) and bool(_BUILD_VERB_RE.search(text or ""))


def looks_like_heavy_eng(text: str) -> bool:
    return bool(_HEAVY_RE.search(text or ""))


def extra_skill_ids(text: str, intent: str = "", hint: str = "", kind: str = "") -> list[str]:
    """Skills that must be in extra_ids so disclose actually lists them on game jobs."""
    blob = f"{text or ''} {intent or ''} {hint or ''} {kind or ''}"
    if not looks_like_game(blob, kind=kind, intent=intent):
        return []
    ids = ["senior_tools", "spatial_simd", "platform_acceptance_qa"]
    low = blob.lower()
    if any(k in low for k in ("3d", "quaternion", "slerp", "shader", "camera", "matrix", "ray")):
        ids.append("transform_math")
    if any(k in low for k in ("collision", "physics", "octree", "bvh", "simd", "cache", "entity", "n^2", "broadphase")):
        ids.append("data_oriented_design")
    if any(k in low for k in ("multiplayer", "netcode", "lag", "prediction")):
        ids.append("netcode")
    ids.append("game_canon")
    # unique, stable order
    seen: list[str] = []
    for i in ids:
        if i not in seen:
            seen.append(i)
    return seen


def prefer_skill_id(text: str, *, kind: str = "", intent: str = "") -> str | None:
    blob = f"{text or ''} {intent or ''}"
    try:
        from .platform_acceptance import looks_like_qa
        if looks_like_qa(blob):
            return "platform_acceptance_qa"
    except Exception:
        pass
    if looks_like_game(text, kind=kind, intent=intent):
        return "senior_tools"
    return None


def prompt_block(text: str = "", *, kind: str = "", intent: str = "") -> str:
    if not looks_like_game(text, kind=kind, intent=intent):
        return ""
    return PROMPT_BLOCK


def attach_to_sys(sys: str, *, text: str = "", kind: str = "", intent: str = "") -> str:
    """Append the engineer contract to a builder/planner system prompt."""
    block = prompt_block(text, kind=kind, intent=intent)
    if not block:
        return sys
    if block in (sys or ""):
        return sys
    return f"{sys.rstrip()}\n\n{block}"


def planner_addendum(kind: str = "", description: str = "") -> str:
    if not looks_like_game(description, kind=kind):
        return ""
    return (
        "━━━ GAME ENGINEER (wired) ━━━\n"
        "Plan stages that call math3d / spatial when the slice has custom math or many colliders. "
        "C++: GLM or DirectXMath. Profile with Tracy CSV → profiler kind=tracy. "
        "Architecture/events/FSM: game_canon study those ids (chunk C++ samples). "
        "RenderDoc is owner-side. No O(N²) broadphase past a handful of actors."
    )


def _iter_source(root: Path) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if not root.is_dir():
        return out
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in _SCAN_SUFFIXES:
            continue
        if any(p in path.parts for p in ("node_modules", ".godot", "Library", "bin")):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if len(text) > 200_000:
            continue
        out.append((str(path.relative_to(root)).replace("\\", "/"), text))
    return out


def scan_text(text: str, *, rel: str = "") -> list[str]:
    warnings: list[str] = []
    if _NESTED_COLLIDE.search(text or "") or _NESTED_JS.search(text or ""):
        where = f" in {rel}" if rel else ""
        warnings.append(
            f"nested loop + distance/collision{where} — likely O(N²) broadphase; call spatial(action=advise)"
        )
    return warnings


def scan_project(slug: str) -> dict[str, Any]:
    if not slug:
        return {"ok": True, "scanned": 0, "warnings": []}
    try:
        from . import playground as pg
        root = pg.project_dir(slug)
    except Exception as exc:                 # not a clean scan: say so (it reported ok with 0 files scanned)
        return {"ok": False, "scanned": 0, "warnings": [], "error": f"project not readable: {str(exc)[:160]}"}
    if not root.is_dir():                    # no project, no scan: never a clean "0 files" pass (review 2026-11-12)
        return {"ok": False, "scanned": 0, "warnings": [], "error": f"project {slug} not found"}
    warnings: list[str] = []
    n = 0
    for rel, text in _iter_source(root):
        n += 1
        warnings.extend(scan_text(text, rel=rel))
        if len(warnings) >= 8:
            break
    return {
        "ok": len(warnings) == 0,
        "slug": slug,
        "scanned": n,
        "warnings": warnings[:8],
        "note": "static scan; not a profiler. Use spatial + profiler on the hot path.",
    }


def tools_used(tool_calls: list[dict[str, Any]] | None) -> set[str]:
    names: set[str] = set()
    for c in tool_calls or []:
        names.add(str(c.get("tool") or c.get("name") or "").lower())
    return names


def missing_eng_tools(user_message: str, tool_calls: list[dict[str, Any]] | None) -> str:
    """If the owner asked for heavy 3D/physics work, require at least one eng tool."""
    if not looks_like_heavy_eng(user_message):
        return ""
    used = tools_used(tool_calls)
    eng = {"math3d", "spatial", "game_lint", "profiler", "game_canon"}
    if used & eng:
        return ""
    return (
        "Тежък 3D/physics/SIMD срез без math3d, spatial, game_lint, profiler или game_canon "
        "— извикай инструмента преди готово."
    )
