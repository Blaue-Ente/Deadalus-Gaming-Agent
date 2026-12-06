"""Play the game with real keys and read what it did — not "a canvas exists".

The old keyboard check counted keydown events with a listener of its own, so it passed for every page, including a
game that ignored every key (found 2026-12-06). This module drives an open Playwright page the way a player would and
reads the answer from the game itself:

- A game built on ``game-shell.js`` exposes ``window.__daedalus`` (``getState``, ``sendAction``, ``runSelfTests``).
  Then every check is exact: Enter starts it, the arrow keys move the hero, the loop ticks, P pauses, a loss shows
  game over and Enter restarts with the score at zero, the game's own self-tests pass, and on a 390×844 phone the
  page does not overflow and a tap starts the game.
- A game without the hook is judged by its pixels: if the screen is still while idle and still after Enter, Space,
  a click and the arrow keys, nothing answers the player. Animated screens cannot be judged this way and say so.

Every check is ``{id, ok, required, detail, fix}``; ``fix`` tells the writer what to change. ``drive`` never raises.
"""
from __future__ import annotations

import logging
import math
from typing import Any

log = logging.getLogger(__name__)

HOOK = "window.__daedalus"
MOVE_KEYS = ("ArrowRight", "ArrowLeft", "d", "ArrowUp", "Space")
HOLD_MS = 450
MOBILE = {"width": 390, "height": 844}

_STATE_JS = """() => { try { const h = window.__daedalus; return h && h.getState ? h.getState() : null; }
  catch (e) { return { error: String(e) }; } }"""
_SELF_JS = """() => { try { const h = window.__daedalus; return h && h.runSelfTests ? h.runSelfTests() : null; }
  catch (e) { return { __error: String(e) }; } }"""
_ACTION_JS = """(a) => { try { return window.__daedalus.sendAction(a); } catch (e) { return { error: String(e) }; } }"""
_FINGERPRINT_JS = """() => {
  const c = document.querySelector('canvas');
  if (!c || !c.width || !c.height) return '';
  try {
    const off = document.createElement('canvas'); off.width = 24; off.height = 24;
    const x = off.getContext('2d'); x.drawImage(c, 0, 0, 24, 24);
    const d = x.getImageData(0, 0, 24, 24).data; let s = 0, out = [];
    for (let i = 0; i < d.length; i += 4) { out.push((d[i] >> 4) * 256 + (d[i+1] >> 4) * 16 + (d[i+2] >> 4)); s += d[i] + d[i+1] + d[i+2]; }
    return s === 0 ? '' : out.join(',');
  } catch (e) { return ''; }
}"""
_LAYOUT_JS = """() => {
  const doc = document.documentElement, c = document.querySelector('canvas');
  const r = c ? c.getBoundingClientRect() : null;
  return { scrollWidth: Math.max(doc.scrollWidth, document.body ? document.body.scrollWidth : 0),
    innerWidth: window.innerWidth, innerHeight: window.innerHeight,
    canvas: r ? { left: r.left, top: r.top, right: r.right, bottom: r.bottom, width: r.width, height: r.height } : null };
}"""


def _check(cid: str, ok: bool, detail: str, *, required: bool = True, fix: str = "", skipped: bool = False) -> dict:
    row: dict[str, Any] = {"id": cid, "ok": bool(ok), "required": bool(required), "detail": detail[:300],
                           "phase": "playtest"}
    if skipped:
        row["skipped"] = True
    if fix and not ok:
        row["fix"] = fix
    return row


def _dist(a: Any, b: Any) -> float | None:
    try:
        return math.hypot(float(b["x"]) - float(a["x"]), float(b["y"]) - float(a["y"]))
    except (TypeError, KeyError, ValueError):
        return None


async def _state(page) -> dict | None:
    try:
        st = await page.evaluate(_STATE_JS)
    except Exception:
        return None
    return st if isinstance(st, dict) else None


async def _press(page, key: str) -> None:
    try:
        await page.keyboard.press(key)
    except Exception:
        pass


async def _hold(page, key: str, ms: int = HOLD_MS) -> None:
    try:
        await page.keyboard.down(key)
        await page.wait_for_timeout(ms)
        await page.keyboard.up(key)
    except Exception:
        pass


async def _focus(page) -> None:
    """Keys go to the page, not to the browser chrome: click the canvas once, away from any button."""
    try:
        canvas = await page.query_selector("canvas")
        if canvas:
            await canvas.focus()
    except Exception:
        pass


async def _drive_hook(page) -> list[dict]:
    checks: list[dict] = []
    st = await _state(page) or {}
    checks.append(_check("hook_present", True, f"window.__daedalus v{st.get('version', 1)} phase={st.get('phase')}",
                         required=False))
    await _focus(page)
    # 1. start with a real key
    if st.get("phase") in ("title", "over", "win", None):
        await _press(page, "Enter")
        await page.wait_for_timeout(250)
        st = await _state(page) or {}
    started = st.get("phase") == "playing"
    checks.append(_check(
        "starts_on_enter", started, f"after Enter phase={st.get('phase')}",
        fix="Enter (and Space, or a tap) must start the game from the title screen. Use createGame from "
            "game-shell.js; do not draw a start screen of your own that waits for something else.",
    ))
    if not started:
        await page.evaluate(_ACTION_JS, {"type": "start"})
        await page.wait_for_timeout(150)
        st = await _state(page) or {}
    if st.get("error"):
        checks.append(_check("no_game_error", False, f"the game stopped: {st.get('error')}",
                             fix="Fix this exception in game.js (update/draw/init threw)."))
        return checks

    # 2. the loop runs
    t0 = st.get("tick") or 0
    await page.wait_for_timeout(500)
    st = await _state(page) or {}
    ticking = (st.get("tick") or 0) > t0 or st.get("phase") in ("over", "win")
    checks.append(_check("loop_ticks", ticking, f"tick {t0} → {st.get('tick')} in 0.5 s (phase {st.get('phase')})",
                         fix="The update loop does not advance while playing. Do not stop requestAnimationFrame "
                             "or throw in update()."))

    # 3. the hero answers the keys
    if st.get("movesPlayer"):
        moved, tried = 0.0, []
        for key in MOVE_KEYS:
            if (await _state(page) or {}).get("phase") != "playing":
                await page.evaluate(_ACTION_JS, {"type": "start"})
                await page.wait_for_timeout(120)
            before = (await _state(page) or {}).get("player")
            await _hold(page, key)
            after = (await _state(page) or {}).get("player")
            d = _dist(before, after)
            tried.append(f"{key}:{'?' if d is None else round(d, 1)}")
            if d is not None and d > 2:
                moved = d
                break
        checks.append(_check(
            "player_moves", moved > 2, "held " + ", ".join(tried) + " (world units)",
            fix="Holding the arrow keys / WASD / Space did not move the hero that player(w) returns. In update() "
                "move it with input.x / input.y (or input.left/right, input.pressed('action') for a jump) times dt, "
                "and return that same object from player: (w) => w.player.",
        ))
    else:
        checks.append(_check("player_moves", True, "no moving hero declared (player left out): not asserted",
                             required=False, skipped=True))

    # 4. pause and resume
    if (await _state(page) or {}).get("phase") != "playing":
        await page.evaluate(_ACTION_JS, {"type": "start"})
        await page.wait_for_timeout(120)
    await _press(page, "p")
    await page.wait_for_timeout(120)
    paused = (await _state(page) or {}).get("phase") == "paused"
    await _press(page, "p")
    await page.wait_for_timeout(120)
    resumed = (await _state(page) or {}).get("phase") == "playing"
    checks.append(_check("pause_resume", paused and resumed, f"P → paused={paused}, P → playing={resumed}",
                         fix="P must pause and resume (game-shell.js does this; do not swallow the P key)."))

    # 5. the game's own invariants, while it is running
    selfs = None
    try:
        selfs = await page.evaluate(_SELF_JS)
    except Exception as exc:
        selfs = {"__error": str(exc)}
    if isinstance(selfs, dict):
        if selfs.get("__error"):
            checks.append(_check("self_tests", False, str(selfs["__error"]),
                                 fix="runSelfTests threw: fix selfTests in game.js."))
        for name, row in selfs.items():
            if name == "__error" or not isinstance(row, dict):
                continue
            checks.append(_check(f"self:{name}", bool(row.get("pass")), str(row.get("detail") or ""),
                                 fix=f"Self-test '{name}' failed while playing: the game broke its own rule."))

    # 6. a loss ends the run, and Enter starts a fresh one
    await page.evaluate(_ACTION_JS, {"type": "score", "n": 5})
    await page.evaluate(_ACTION_JS, {"type": "lose"})
    await page.wait_for_timeout(150)
    over = (await _state(page) or {}).get("phase")
    await _press(page, "Enter")
    await page.wait_for_timeout(200)
    st = await _state(page) or {}
    restarted = over == "over" and st.get("phase") == "playing" and (st.get("score") or 0) == 0
    checks.append(_check(
        "lose_and_restart", restarted,
        f"lose → {over}; Enter → {st.get('phase')} with score {st.get('score')}",
        fix="After a loss the game must show game over, and Enter must start a new run with the score reset: "
            "call g.lose() to end a run, and keep all run state inside init() so a restart resets it.",
    ))
    return checks


async def _drive_pixels(page) -> list[dict]:
    """No hook: judge by the screen. Honest about what it cannot tell."""
    checks: list[dict] = [_check("hook_present", False,
                                 "no window.__daedalus: input is judged by the pixels only", required=False)]
    try:
        a = await page.evaluate(_FINGERPRINT_JS)
        await page.wait_for_timeout(500)
        b = await page.evaluate(_FINGERPRINT_JS)
    except Exception:
        return checks
    if not a or not b:
        checks.append(_check("responds_to_input", True, "no readable 2D canvas (WebGL or DOM game): not judged",
                             required=False, skipped=True))
        return checks
    await _focus(page)
    for key in ("Enter", "Space"):
        await _press(page, key)
        await page.wait_for_timeout(120)
    try:
        canvas = await page.query_selector("canvas")
        if canvas:
            await canvas.click(timeout=1500)
    except Exception:
        pass
    for key in ("ArrowRight", "ArrowLeft", "ArrowUp"):
        await _hold(page, key, 300)
    c = await page.evaluate(_FINGERPRINT_JS)
    if a != b:
        checks.append(_check("responds_to_input", True, "the screen animates by itself: input response not judged",
                             required=False, skipped=True))
    else:
        checks.append(_check(
            "responds_to_input", c != b,
            "still while idle; " + ("changed" if c != b else "still unchanged") + " after Enter, Space, click, arrows",
            fix="Nothing on screen changed after Enter, Space, a click and the arrow keys. Read input every frame "
                "and redraw; start the game on Enter/Space/tap.",
        ))
    return checks


async def drive(page) -> list[dict]:
    """Play the open page. Never raises; an infrastructure failure is a non-required note."""
    try:
        has_hook = await page.evaluate("() => !!(window.__daedalus && window.__daedalus.getState)")
    except Exception as exc:
        return [_check("playtest_drive", False, f"could not read the page: {exc}", required=False)]
    try:
        return await (_drive_hook(page) if has_hook else _drive_pixels(page))
    except Exception as exc:
        log.warning("playtest drive failed: %s", exc)
        return [_check("playtest_drive", False, f"playtest crashed: {exc}", required=False)]


async def mobile_check(browser, url: str, *, strict: bool) -> list[dict]:
    """A 390×844 phone held upright: the page must not scroll sideways and the game must be on screen; a game with
    the hook must start on a tap. ``strict`` makes layout failures blocking (games built on the shell)."""
    checks: list[dict] = []
    ctx = None
    try:
        ctx = await browser.new_context(viewport=MOBILE, is_mobile=True, has_touch=True, device_scale_factor=2)
        page = await ctx.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=20000)
        await page.wait_for_timeout(1500)
        lay = await page.evaluate(_LAYOUT_JS)
        cv = lay.get("canvas")
        overflow = int(lay.get("scrollWidth") or 0) > int(lay.get("innerWidth") or MOBILE["width"]) + 1
        on_screen = bool(cv) and cv["width"] > 40 and cv["height"] > 40 and cv["left"] >= -1 and \
            cv["right"] <= MOBILE["width"] + 1
        checks.append(_check(
            "mobile_fits", (not overflow) and on_screen,
            f"390x844: scrollWidth={lay.get('scrollWidth')} canvas={cv and {k: round(v) for k, v in cv.items()}}",
            required=strict,
            fix="On a 390×844 phone the page scrolls sideways or the canvas is off screen. Scale the canvas to "
                "the window keeping its aspect (game-shell.js does this); no fixed widths wider than the screen.",
        ))
        has_hook = await page.evaluate("() => !!(window.__daedalus && window.__daedalus.getState)")
        if has_hook and cv:
            await page.touchscreen.tap(cv["left"] + cv["width"] / 2, cv["top"] + cv["height"] / 2)
            await page.wait_for_timeout(250)
            st = await _state(page) or {}
            checks.append(_check("tap_starts", st.get("phase") == "playing", f"after a tap phase={st.get('phase')}",
                                 fix="A tap on the game must start it on a phone."))
    except Exception as exc:
        checks.append(_check("mobile_fits", False, f"phone check could not run: {exc}", required=False))
    finally:
        if ctx is not None:
            try:
                await ctx.close()
            except Exception:
                pass
    return checks


def fix_list(checks: list[dict], limit: int = 6) -> str:
    """The failing blocking checks as a numbered list the writer can act on."""
    bad = [c for c in checks if c.get("required") and not c.get("ok")]
    if not bad:
        return ""
    lines = ["PLAYTEST FAILED (real keys, read from the game) — fix these, then stop:"]
    for i, c in enumerate(bad[:limit], 1):
        lines.append(f"{i}. {c['id']}: {c.get('detail', '')}")
        if c.get("fix"):
            lines.append(f"   fix: {c['fix']}")
    return "\n".join(lines)
