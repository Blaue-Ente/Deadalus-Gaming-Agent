"""The game kit and the real-input playtest.

The kit's starters must pass the playtest as shipped; games that ignore the keys, crash, or have nothing that answers
the player must fail it with a fix the writer can act on. The browser tests skip without Chromium.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from daedalus import game_kit
from daedalus.game_playtest import fix_list


# ── kit (no browser) ─────────────────────────────────────────────────────────

@pytest.mark.parametrize("text,want", [
    ("Make a platformer where a fox jumps between trees", "platformer"),
    ("Направи платформър с лисица, която скача", "platformer"),
    ("a space shooter with waves of aliens", "shooter"),
    ("Искам шутър с космически кораб", "shooter"),
    ("dodge the falling meteors", "dodge"),
    ("игра в която избягваш падащи камъни", "dodge"),
    ("направи тетрис", None),          # a named classic gets the shell and a blank game.js
    ("make a snake game", None),
    ("Направи змийка", None),
    ("a cosy farming game", None),     # unknown genre: blank, not a wrong starter
])
def test_pick_template(text, want):
    assert game_kit.pick_template(text) == want


def test_every_template_ships_and_uses_the_shell():
    for template_id in game_kit.TEMPLATES:
        code = game_kit.template_js(template_id)
        assert "from './game-shell.js'" in code and "createGame(" in code
        assert "player:" in code and "selfTests:" in code
    assert "export function createGame" in game_kit.shell_js()
    assert "window.__daedalus" in game_kit.shell_js()


def test_index_html_escapes_the_title():
    page = game_kit.index_html('<Fox & "Hound">')
    assert "<title>&lt;Fox &amp; &quot;Hound&quot;&gt;</title>" in page
    assert '<canvas id="game">' in page and 'src="./game.js"' in page


def test_seed_blank_project(tmp_path: Path):
    info = game_kit.seed_game(tmp_path, request="Make a platformer", title="Fox Run")
    assert info == {"template": "platformer", "files": "index.html, game.js, game-shell.js, sfx.js"}
    for name in ("index.html", "game.js", "game-shell.js", "sfx.js"):
        assert (tmp_path / name).is_file(), name
    assert "<title>Fox Run</title>" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert game_kit.uses_shell(tmp_path)
    assert not game_kit.is_blank(tmp_path)


def test_seed_classic_gets_blank_game_with_its_title(tmp_path: Path):
    info = game_kit.seed_game(tmp_path, request="направи тетрис", title="Tet's Blocks")
    assert info and info["template"] == "blank"
    code = (tmp_path / "game.js").read_text(encoding="utf-8")
    assert "title: 'Tet\\'s Blocks'" in code and "__TITLE__" not in code


def test_seed_replaces_the_generic_scaffold_card(tmp_path: Path):
    (tmp_path / "index.html").write_text(
        "<!DOCTYPE html><html><body><h1>Работи!</h1><button>Кликни ме</button></body></html>", encoding="utf-8")
    assert game_kit.is_blank(tmp_path)
    assert game_kit.seed_game(tmp_path, request="shooter", title="X")
    assert "Кликни ме" not in (tmp_path / "index.html").read_text(encoding="utf-8")


def test_seed_never_overwrites_a_game(tmp_path: Path):
    (tmp_path / "index.html").write_text("<html><body><script src='main.js'></script></body></html>",
                                         encoding="utf-8")
    (tmp_path / "main.js").write_text("// my own game", encoding="utf-8")
    assert not game_kit.is_blank(tmp_path)
    assert game_kit.seed_game(tmp_path, request="platformer") is None
    assert (tmp_path / "main.js").read_text(encoding="utf-8") == "// my own game"
    assert not (tmp_path / "game.js").exists()

    other = tmp_path / "b"
    other.mkdir()
    (other / "game.js").write_text("// mine", encoding="utf-8")
    assert game_kit.seed_game(other, request="shooter") is None
    assert (other / "game.js").read_text(encoding="utf-8") == "// mine"


def test_ensure_shell_keeps_an_edited_shell(tmp_path: Path):
    assert game_kit.ensure_shell(tmp_path, "static") is True
    (tmp_path / "game-shell.js").write_text("// edited", encoding="utf-8")
    assert game_kit.ensure_shell(tmp_path, "static") is False
    assert (tmp_path / "game-shell.js").read_text(encoding="utf-8") == "// edited"
    assert game_kit.shell_path("vite") == "src/game-shell.js"


def test_brief_names_the_starters_and_the_hook():
    text = game_kit.brief()
    assert "GAME KIT" in text and "platformer" in text and "window.__daedalus" in text
    assert "{{" not in text and "{starters}" not in text and "createGame({title" in text


def test_new_static_game_project_starts_from_the_kit(tmp_path: Path):
    from daedalus import playground as pg
    from daedalus.playtest_scenario import write_default_if_missing

    game = tmp_path / "fox"
    game.mkdir()
    pg._write_scaffold(game, "static", "Fox Run", "fox-run", "платформър с лисица, която скача")
    assert game_kit.starter_of(game) == "platformer" and game_kit.uses_shell(game)
    assert "Enter" in write_default_if_missing(game).read_text(encoding="utf-8")
    note = game_kit.seed_note(game)
    assert "side-view platformer starter" in note and "game-shell.js" in note

    app = tmp_path / "todo"
    app.mkdir()
    pg._write_scaffold(app, "static", "Todo", "todo", "a todo list for the shop")
    assert not (app / "game.js").exists() and not game_kit.uses_shell(app)
    assert game_kit.seed_note(app) == ""


def test_fix_list_only_blocking_failures():
    checks = [
        {"id": "loop_ticks", "ok": True, "required": True, "detail": "ok"},
        {"id": "player_moves", "ok": False, "required": True, "detail": "held ArrowRight:0", "fix": "move it"},
        {"id": "hook_present", "ok": False, "required": False, "detail": "no hook"},
    ]
    text = fix_list(checks)
    assert text.startswith("PLAYTEST FAILED")
    assert "1. player_moves: held ArrowRight:0" in text and "fix: move it" in text
    assert "hook_present" not in text and "loop_ticks" not in text
    assert fix_list([{"id": "a", "ok": True, "required": True}]) == ""


# ── the playtest in a real browser ───────────────────────────────────────────

def _chrome_or_skip():
    pytest.importorskip("playwright")
    from daedalus.playground_browser import _find_chrome
    if _find_chrome() is None:
        pytest.skip("Chromium not found")


@pytest.fixture
def projects(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _chrome_or_skip()
    monkeypatch.setenv("DAEDALUS_STANDALONE", "1")
    monkeypatch.setenv("DAEDALUS_PLAYGROUND", str(tmp_path / "projects"))
    from daedalus.paths import playground_projects_dir
    playground_projects_dir.cache_clear()
    yield playground_projects_dir()
    playground_projects_dir.cache_clear()


def _verify(slug: str) -> dict:
    from daedalus.playground_gameplay_verify import gameplay_verify_app
    result = asyncio.run(gameplay_verify_app(slug, "static", milestone_id="M1"))
    if result.get("skipped"):
        pytest.skip(result.get("summary") or "gameplay verify skipped")
    return result


def _ids(result: dict) -> dict[str, dict]:
    return {c["id"]: c for c in result.get("checks") or []}


@pytest.mark.parametrize("request_text", ["dodge the meteors", "a platformer", "space shooter", "make a snake game"])
def test_starters_pass_the_playtest(projects: Path, request_text: str):
    slug = "kit-" + request_text.split()[-1]
    info = game_kit.seed_game(projects / slug, request=request_text, title="Probe")
    assert info
    result = _verify(slug)
    ids = _ids(result)
    assert result["ok"] is True, result.get("fix_list") or result.get("summary")
    for cid in ("hook_present", "starts_on_enter", "loop_ticks", "player_moves", "pause_resume",
                "lose_and_restart", "mobile_fits", "tap_starts"):
        assert ids[cid]["ok"], (cid, ids[cid])
    assert any(cid.startswith("self:") for cid in ids)
    assert "no_game_error" not in ids


def _shell_game(root: Path, body: str) -> None:
    game_kit.seed_game(root, request="make a snake game", title="Broken")
    (root / "game.js").write_text(body, encoding="utf-8")


def test_hero_that_ignores_the_keys_fails(projects: Path):
    _shell_game(projects / "deaf", """
import { createGame } from './game-shell.js';
createGame({
  title: 'Deaf',
  init(g) { return { player: { x: 100, y: 100 } }; },
  update(w, input, dt, g) { /* forgets to read input */ },
  draw(w, ctx) { ctx.fillStyle = '#fff'; ctx.fillRect(w.player.x, w.player.y, 20, 20); },
  player: (w) => w.player,
});
""")
    result = _verify("deaf")
    assert result["ok"] is False
    assert _ids(result)["player_moves"]["ok"] is False
    assert "player_moves" in result["fix_list"] and "input.x" in result["fix_list"]


def test_game_that_throws_fails(projects: Path):
    _shell_game(projects / "crash", """
import { createGame } from './game-shell.js';
createGame({
  title: 'Crash',
  init(g) { return { player: { x: 100, y: 100 } }; },
  update(w, input, dt, g) { w.missing.value += 1; },
  draw(w, ctx) {},
  player: (w) => w.player,
});
""")
    result = _verify("crash")
    assert result["ok"] is False
    row = _ids(result)["no_game_error"]
    assert row["ok"] is False and "reading 'value'" in row["detail"]


def test_failing_self_test_fails(projects: Path):
    _shell_game(projects / "liar", """
import { createGame, clamp } from './game-shell.js';
createGame({
  title: 'Liar',
  init(g) { return { player: { x: 100, y: 100 }, lives: 3 }; },
  update(w, input, dt, g) { w.player.x = clamp(w.player.x + input.x * 300 * dt, 0, g.W); w.lives = -1; },
  draw(w, ctx) {},
  player: (w) => w.player,
  selfTests: (w) => ({ livesInRange: w.lives >= 0 }),
});
""")
    result = _verify("liar")
    assert result["ok"] is False
    assert _ids(result)["self:livesInRange"]["ok"] is False


def test_still_canvas_that_ignores_everything_fails(projects: Path):
    root = projects / "dead"
    root.mkdir(parents=True)
    (root / "index.html").write_text("""<!DOCTYPE html><html><body style="margin:0">
<canvas id="c" width="320" height="200"></canvas>
<script>
const ctx = document.getElementById('c').getContext('2d');
function draw() { ctx.fillStyle = '#123'; ctx.fillRect(0, 0, 320, 200); requestAnimationFrame(draw); }
draw();
window.addEventListener('keydown', () => {});   // listens, does nothing: the old check passed this
</script></body></html>""", encoding="utf-8")
    result = _verify("dead")
    assert result["ok"] is False
    row = _ids(result)["responds_to_input"]
    assert row["ok"] is False and row["required"] is True
    assert "keyboard_input" not in _ids(result)


def test_shell_game_that_overflows_a_phone_fails(projects: Path):
    root = projects / "wide"
    game_kit.seed_game(root, request="dodge", title="Wide")
    page = (root / "index.html").read_text(encoding="utf-8")
    (root / "index.html").write_text(
        page.replace("</body>", '<div style="width:1400px;height:10px"></div></body>'), encoding="utf-8")
    result = _verify("wide")
    assert result["ok"] is False
    row = _ids(result)["mobile_fits"]
    assert row["ok"] is False and row["required"] is True
