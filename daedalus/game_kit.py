"""A browser game starts from working code, not from an empty page.

Writing a game from a blank file every time is where most builds broke: a loop that never starts, keys read on
key-repeat, a canvas that does not fit a phone, no title or game-over screen, no way for the playtest to see what
the game is doing. So a new static web game gets, before the writer starts:

- ``game-shell.js`` (``kits/web/``): canvas, high-DPI and letterbox, one fixed-step loop, keyboard + mouse + touch
  (on-screen buttons on phones), title / playing / paused / over / win screens, score and best score, pause on
  focus loss, shake / flash / hit-stop / particles / pop-ups, and the test hook ``window.__daedalus``.
- ``sfx.js`` (``game_juice``): free Web Audio sounds.
- ``game.js`` + ``index.html``: the starter whose genre is closest to the request (``kits/templates/``): an arcade
  dodger, a platformer or a shooter, each a complete small game. The writer changes it into the requested game.

Nothing here overwrites a game's own files: a project that already has its own code is left as it is.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

KIT_DIR = Path(__file__).resolve().parent / "kits"
SHELL_NAME = "game-shell.js"

TEMPLATES: dict[str, dict[str, str]] = {
    "dodge": {
        "title": "arcade dodge",
        "about": "move left and right, dodge falling hazards (telegraphed), catch pickups; difficulty(t) ramps "
                 "speed and spawn rate; three lives.",
    },
    "platformer": {
        "title": "side-view platformer",
        "about": "run and jump (coyote time, jump buffer, variable jump height), collect pickups, avoid spikes and "
                 "gaps, reach the flag; camera follows; checkpoints; three lives. LEVEL is a list of rectangles.",
    },
    "shooter": {
        "title": "space shooter",
        "about": "move in the lower half, fire, enemies come in WAVES and glow before they shoot; hit points, "
                 "invulnerability after a hit, win after the last wave.",
    },
}

# Latin words end a word; Bulgarian words are stems (the language inflects).
_PICK = (
    ("platformer", r"\b(?:platform(?:er|ing)?|jump(?:ing|er)?|metroidvania|mario|side[- ]?scroll\w*)\b"
                   r"|\b(?:платформ\w*|скач\w*|подскач\w*)"),
    ("shooter", r"\b(?:shoot\w*|shmup|bullet[- ]hell|invaders?|space ?ship|spaceship|galaga|asteroids?|blaster)\b"
                r"|\b(?:шутър\w*|стрел\w*|космическ\w*|кораб\w*|извънземн\w*)"),
    ("dodge", r"\b(?:dodg\w*|avoid\w*|falling|meteors?|endless|survive|survival|arcade)\b"
              r"|\b(?:избягв\w*|падащ\w*|метеор\w*|аркад\w*|оцеля\w*)"),
)
# A named classic has its own rules; a starter of another genre would only get in the way. These get the shell
# and a blank game.js, not a template.
_CLASSIC = re.compile(
    r"\b(?:snake|tetris|pong|breakout|arkanoid|sokoban|minesweeper|2048|match-?3|chess|checkers|sudoku|"
    r"solitaire|flappy|pac-?man|puzzle|memory|quiz|clicker|idle|card|cards)\b"
    r"|\b(?:змия|змийк\w*|тетрис\w*|понг\w*|арканоид\w*|пъзел\w*|шах\w*|судоку|карт[аи]\w*|памет\w*)",
    re.I,
)

# The kit is a 2D canvas frame. A 3D game (three.js, WebGL, voxels) is not built on it.
_THREE_D = re.compile(r"\b(?:3d|three\.?js|webgl|webgpu|voxels?|first[- ]person|fps)\b|\b(?:3д|триизмер\w*)", re.I)

BLANK_GAME_JS = """\
// game.js: the game's rules and drawing. The frame (loop, input, screens, score, sizing, test hook) is
// game-shell.js: keep it and build on it. See the comment at the top of game-shell.js for the API.
import { createGame, clamp } from './game-shell.js';

createGame({
  title: '__TITLE__',
  subtitle: 'Replace this with the goal in one line',
  controls: 'Arrows/WASD move · Space acts · P pauses',
  width: 960,
  height: 540,
  init(g) {
    return { player: { x: g.W / 2, y: g.H / 2, r: 16 } };
  },
  update(w, input, dt, g) {
    const p = w.player;
    p.x = clamp(p.x + input.x * 300 * dt, p.r, g.W - p.r);
    p.y = clamp(p.y + input.y * 300 * dt, p.r, g.H - p.r);
    if (input.pressed('action')) { g.addScore(1); g.particles(p.x, p.y); g.sfx.click(); }
  },
  draw(w, ctx, g) {
    ctx.fillStyle = '#7ef0c4';
    ctx.beginPath(); ctx.arc(w.player.x, w.player.y, w.player.r, 0, Math.PI * 2); ctx.fill();
  },
  player: (w) => w.player,
});
"""

# The page the generic static scaffold writes: a card, not a game (playground._SCAFFOLD["static"]).
_SCAFFOLD_MARK = re.compile(r"Кликни ме|Работи!", re.I)


def shell_js() -> str:
    return (KIT_DIR / "web" / SHELL_NAME).read_text(encoding="utf-8")


def template_js(template_id: str) -> str:
    return (KIT_DIR / "templates" / template_id / "game.js").read_text(encoding="utf-8")


def index_html(title: str) -> str:
    page = (KIT_DIR / "templates" / "index.html").read_text(encoding="utf-8")
    return page.replace("{title}", html.escape(title or "Game", quote=True))


def pick_template(text: str) -> str | None:
    """The starter closest to the request, or None for a named classic or an unknown genre."""
    blob = text or ""
    if _CLASSIC.search(blob):
        return None
    for template_id, pattern in _PICK:
        if re.search(pattern, blob, re.I):
            return template_id
    return None


def shell_path(kind: str) -> str:
    return "src/" + SHELL_NAME if kind in {"vite", "vite-react"} else SHELL_NAME


def ensure_shell(root: Path, kind: str = "static") -> bool:
    """game-shell.js (and sfx.js, which it imports) in a web game project. Never overwrites. True if it wrote."""
    from .game_juice import ensure_sfx

    target = Path(root) / shell_path(kind)
    ensure_sfx(Path(root), kind)
    if target.exists():
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(shell_js(), encoding="utf-8")
    return True


def is_blank(root: Path) -> bool:
    """No game code yet: no index.html, or only the generic scaffold card, and no game.js."""
    root = Path(root)
    if (root / "game.js").exists():
        return False
    idx = root / "index.html"
    if not idx.exists():
        return not any(p.suffix in {".js", ".mjs", ".ts"} and p.name not in {"sfx.js", SHELL_NAME}
                       for p in root.glob("*"))
    try:
        page = idx.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return bool(_SCAFFOLD_MARK.search(page)) and "<script" not in page.lower()


def seed_game(root: Path, *, request: str = "", title: str = "") -> dict[str, str] | None:
    """Put a working game into a blank static project: shell, sounds, and the closest starter (or a blank
    game.js). Returns {"template": id or "blank", "files": ...} when it wrote, None when the project already has
    its own game."""
    root = Path(root)
    if _THREE_D.search(request or "") or not is_blank(root):
        return None
    root.mkdir(parents=True, exist_ok=True)
    template_id = pick_template(request)
    name = (title or "Game").strip()[:60] or "Game"
    ensure_shell(root, "static")
    (root / "index.html").write_text(index_html(name), encoding="utf-8")
    if template_id:
        code = template_js(template_id)
    else:
        code = BLANK_GAME_JS.replace("__TITLE__", name.replace("\\", "").replace("'", "\\'"))
    (root / "game.js").write_text(code, encoding="utf-8")
    return {"template": template_id or "blank", "files": "index.html, game.js, game-shell.js, sfx.js"}


def starter_of(root: Path) -> str:
    """Which starter game.js is (its title line), or "" for a blank or the game's own code."""
    try:
        head = (Path(root) / "game.js").read_text(encoding="utf-8", errors="replace")[:200]
    except OSError:
        return ""
    for template_id, meta in TEMPLATES.items():
        if head.startswith(f"// Starter: {meta['title']}"):
            return template_id
    return ""


def seed_note(root: Path) -> str:
    """One paragraph for the writer after playground_new, when the kit is on disk."""
    if not uses_shell(root):
        return ""
    starter = starter_of(root)
    what = f"the {TEMPLATES[starter]['title']} starter" if starter else "a blank createGame() game"
    return (
        f"\nGame kit is on disk: index.html, game.js ({what}), game-shell.js, sfx.js. It already runs and passes "
        "the playtest. Read game.js, then change it into the requested game (rules, look, numbers) with "
        "write_file / edit_file. Keep game-shell.js and createGame(); keep player: and selfTests: so the playtest "
        "can play it."
    )


def uses_shell(root: Path) -> bool:
    """The game imports game-shell.js (so the playtest can expect the __daedalus hook)."""
    for path in list(Path(root).glob("*.js")) + list(Path(root).glob("src/*.js")):
        if path.name in {SHELL_NAME, "sfx.js"}:
            continue
        try:
            if SHELL_NAME in path.read_text(encoding="utf-8", errors="replace"):
                return True
        except OSError:
            continue
    return False


BRIEF = """\
━━━ GAME KIT (a new static web game starts from working code) ━━━
A new static game project already holds a playable game: index.html, game.js, game-shell.js and sfx.js. game.js is
the starter closest to the request ({starters}) or a blank one. Read game.js first, then turn it into the requested
game with write_file (or edit_file): its rules, its look, its numbers. Do not start over from an empty page.
- game-shell.js is the frame: loop, input, title / pause / game over / win screens, score and best, sizing, touch
  buttons, and the test hook window.__daedalus. Keep it; do not rewrite or copy it into game.js.
- game.js calls createGame({{title, subtitle, controls, width, height, init, update, draw, player, selfTests}}).
  update(world, input, dt, g): input.x / input.y (-1..1), input.left/right/up/down/action, input.pressed('action')
  for one-shot presses, input.pointer {{x, y, down}}. g.addScore(n), g.lose(text), g.win(text), g.shake(), g.flash(),
  g.freeze(ms), g.particles(x, y, {{color}}), g.popup(x, y, text), g.random(), g.sfx.jump()/hit()/score()/win()/...
- Return the hero from player: (w) => w.player ({{x, y}}): the playtest holds the arrow keys and checks the hero moves.
  A game with no moving hero (a puzzle, a card game) leaves player out.
- Put 2-4 of the game's own invariants in selfTests: (w) => ({{name: true/false}}); the playtest runs them.
- A game must be winnable or have a best score to beat, and it must be possible to lose.
- Rules that get tests go in logic.mjs (pure: state in, state out) and game.js imports them.
- Look: draw the art in code in the look the plan or bible names: a palette of 3-5 colours (the starter's PALETTE),
  shapes with an outline or a shadow, a background with depth, a short effect on every event. No image files from
  the web. Sound: g.sfx.jump() / score() / hit() / lose() / win() / powerup() / explode() / click() (M mutes).
- After your last write Daedalus plays the game in Chromium (Enter, held arrows, P, a loss and a restart, a phone
  screen). If it answers PLAYTEST FAILED, fix exactly the listed items and stop; do not start a rewrite.
"""


def applies(kind: str, slug: str = "", request: str = "") -> bool:
    """The kit is the frame of this build: a static 2D web game that is new (blank or seeded) or already on the
    shell. A game with its own code (no game-shell.js) keeps its own structure; a 3D game is not built on it."""
    if (kind or "static") != "static":
        return False
    if _THREE_D.search(request or "") and not (slug and _shell_in(slug)):
        return False
    if not slug:
        return True
    try:
        from .playground import project_dir
        root = project_dir(slug)
    except Exception:
        return False
    return not root.exists() or uses_shell(root) or is_blank(root)


def _shell_in(slug: str) -> bool:
    try:
        from .playground import project_dir
        return uses_shell(project_dir(slug))
    except Exception:
        return False


def brief() -> str:
    starters = ", ".join(f"{k}: {v['title']}" for k, v in TEMPLATES.items())
    return BRIEF.format(starters=starters)
