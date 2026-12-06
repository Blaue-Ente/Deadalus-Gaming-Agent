// game-shell.js: the working frame of a browser game. Placed by Daedalus; keep it, do not rewrite it.
// It owns the canvas (sharp on high-DPI, letterboxed to any window and to a phone), one fixed-step loop, keyboard,
// mouse and touch input (with on-screen buttons on phones), the title / playing / paused / over / win screens,
// score and best score, pause on P, Escape or lost focus, screen shake, particles, pop-up text, and the test hook
// window.__daedalus that Daedalus's playtest drives. Your game.js only writes the rules and the drawing:
//
//   import { createGame } from './game-shell.js';
//   createGame({
//     title: 'Lantern Fox', subtitle: 'Collect the lanterns', controls: 'Arrows/WASD move · Space jumps',
//     width: 960, height: 540,
//     init(g) { return { player: { x: 100, y: 300, vx: 0, vy: 0 } }; },   // a new world on every start
//     update(w, input, dt, g) { ... g.addScore(10); g.lose(); g.win(); },  // dt in seconds, fixed 1/60
//     draw(w, ctx, g) { ... },                                             // logical width × height
//     player: (w) => w.player,                     // {x, y}: the playtest checks that it moves on input
//     selfTests: (w) => ({ onScreen: w.player.y < 2000 }),   // your own invariants, true = pass
//   });
import { sfx } from './sfx.js';

const KEYMAP = {
  ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right',
  ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down',
  Space: 'action', KeyZ: 'action', KeyJ: 'action', Enter: 'start',
  KeyX: 'action2', KeyK: 'action2', ShiftLeft: 'action2', ShiftRight: 'action2',
};
const PHASES = ['title', 'playing', 'paused', 'over', 'win', 'error'];

export const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);
export const lerp = (a, b, t) => a + (b - a) * t;
/** Axis-aligned boxes {x, y, w, h} overlap. */
export const overlap = (a, b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
/** Circles {x, y, r} touch. */
export const circleHit = (a, b) => (a.x - b.x) ** 2 + (a.y - b.y) ** 2 < (a.r + b.r) ** 2;

/** A seeded random generator: the same seed gives the same game (tests, replays). */
export function makeRandom(seed = 1) {
  let s = seed >>> 0 || 1;
  return () => {
    s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0;
    return s / 4294967296;
  };
}

export function createGame(cfg) {
  const W = cfg.width || 960;
  const H = cfg.height || 540;
  const STEP = 1 / 60;
  const title = cfg.title || document.title || 'Game';
  const bestKey = 'best:' + (cfg.id || title);
  const touchMode = cfg.touch || 'dpad';           // 'dpad' (arrows + A/B), 'tap' (tap = action), 'none'
  const bg = cfg.background || '#0b1020';
  const ink = cfg.ink || '#f4f1e8';
  const accent = cfg.accent || '#ffcc4d';

  // ── page and canvas ────────────────────────────────────────────────────
  const style = document.createElement('style');
  style.textContent = `html,body{margin:0;height:100%;background:${bg};overflow:hidden;touch-action:none;
    -webkit-user-select:none;user-select:none}
    #game{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);display:block;outline:none;
    image-rendering:${cfg.pixelated ? 'pixelated' : 'auto'}}
    .gs-pad{position:fixed;bottom:16px;display:none;gap:10px;z-index:5}
    .gs-pad.on{display:flex}.gs-pad button{width:58px;height:58px;border-radius:50%;border:2px solid #fff6;
    background:#0006;color:#fff;font:600 18px system-ui;touch-action:none}
    .gs-left{left:16px}.gs-right{right:16px}`;
  document.head.appendChild(style);
  let canvas = document.getElementById('game');
  if (!canvas || canvas.tagName !== 'CANVAS') {
    canvas = document.createElement('canvas');
    canvas.id = 'game';
    document.body.appendChild(canvas);
  }
  canvas.tabIndex = 0;
  const ctx = canvas.getContext('2d');
  let scale = 1;
  function fit() {
    const dpr = Math.min(window.devicePixelRatio || 1, 3);
    scale = Math.min(window.innerWidth / W, window.innerHeight / H);
    const cssW = Math.floor(W * scale);
    const cssH = Math.floor(H * scale);
    canvas.style.width = cssW + 'px';
    canvas.style.height = cssH + 'px';
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(canvas.width / W, 0, 0, canvas.height / H, 0, 0);
    ctx.imageSmoothingEnabled = !cfg.pixelated;
  }
  window.addEventListener('resize', fit);
  fit();

  // ── input ──────────────────────────────────────────────────────────────
  const held = new Set();
  const fresh = new Set();
  const pointer = { x: W / 2, y: H / 2, down: false };
  const input = {
    get left() { return held.has('left'); },
    get right() { return held.has('right'); },
    get up() { return held.has('up'); },
    get down() { return held.has('down'); },
    get action() { return held.has('action'); },
    get action2() { return held.has('action2'); },
    /** -1, 0 or 1 on each axis. */
    get x() { return (held.has('right') ? 1 : 0) - (held.has('left') ? 1 : 0); },
    get y() { return (held.has('down') ? 1 : 0) - (held.has('up') ? 1 : 0); },
    /** True only in the first step after the button went down: jumps, shots, menu picks. */
    pressed(name) { return fresh.has(name); },
    pointer,
  };
  function press(name) {
    if (!held.has(name)) fresh.add(name);
    held.add(name);
  }
  function release(name) { held.delete(name); }

  window.addEventListener('keydown', (e) => {
    const t = e.target;
    if (t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName || '')) return;
    const name = KEYMAP[e.code] || KEYMAP[e.key];
    if (e.code === 'KeyP' || e.code === 'Escape') { togglePause(); e.preventDefault(); return; }
    if (e.code === 'KeyR' && (phase === 'over' || phase === 'win')) { start(); e.preventDefault(); return; }
    if (name) {
      e.preventDefault();
      if (e.repeat) return;
      if (phase === 'title' || phase === 'over' || phase === 'win') {
        if (name === 'start' || name === 'action') { start(); return; }
      }
      if (phase === 'paused' && (name === 'start' || name === 'action')) { togglePause(); return; }
      press(name);
    }
  });
  window.addEventListener('keyup', (e) => {
    const name = KEYMAP[e.code] || KEYMAP[e.key];
    if (name) release(name);
  });
  function toLogical(e) {
    const r = canvas.getBoundingClientRect();
    return { x: ((e.clientX - r.left) / r.width) * W, y: ((e.clientY - r.top) / r.height) * H };
  }
  canvas.addEventListener('pointerdown', (e) => {
    canvas.focus();
    Object.assign(pointer, toLogical(e), { down: true });
    if (e.pointerType === 'touch') showPad();
    if (phase === 'title' || phase === 'over' || phase === 'win') { start(); return; }
    if (phase === 'paused') { togglePause(); return; }
    fresh.add('pointer');
    if (touchMode === 'tap') press('action');
  });
  canvas.addEventListener('pointermove', (e) => Object.assign(pointer, toLogical(e)));
  const pointerUp = () => { pointer.down = false; if (touchMode === 'tap') release('action'); };
  window.addEventListener('pointerup', pointerUp);
  window.addEventListener('pointercancel', pointerUp);

  // On-screen buttons for phones (dpad mode): arrows on the left, A/B on the right.
  const padL = document.createElement('div');
  const padR = document.createElement('div');
  padL.className = 'gs-pad gs-left';
  padR.className = 'gs-pad gs-right';
  const padButtons = touchMode === 'dpad'
    ? [[padL, '◀', 'left'], [padL, '▶', 'right'], [padL, '▲', 'up'], [padL, '▼', 'down'],
       [padR, 'B', 'action2'], [padR, 'A', 'action']]
    : [];
  for (const [pad, label, name] of padButtons) {
    if (name === 'down' && !cfg.padDown) continue;
    if (name === 'up' && cfg.padUp === false) continue;
    if (name === 'action2' && !cfg.padB) continue;
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.setAttribute('aria-label', name);
    const down = (e) => {
      e.preventDefault();
      if (phase === 'title' || phase === 'over' || phase === 'win') { start(); return; }
      press(name);
    };
    const up = (e) => { e.preventDefault(); release(name); };
    b.addEventListener('pointerdown', down);
    b.addEventListener('pointerup', up);
    b.addEventListener('pointerleave', up);
    b.addEventListener('pointercancel', up);
    pad.appendChild(b);
  }
  document.body.append(padL, padR);
  function showPad() {
    if (touchMode !== 'dpad') return;
    padL.classList.add('on');
    padR.classList.add('on');
  }
  if (window.matchMedia && window.matchMedia('(pointer: coarse)').matches) showPad();

  // ── game state ─────────────────────────────────────────────────────────
  let phase = 'title';
  let world = null;
  let score = 0;
  let best = 0;
  try { best = Number(localStorage.getItem(bestKey)) || 0; } catch (e) { /* private mode */ }
  let tick = 0;
  let time = 0;
  let freezeLeft = 0;
  let shakeLeft = 0;
  let shakePower = 0;
  let flashLeft = 0;
  let flashColor = '#fff';
  let errorText = '';
  let endText = '';
  const parts = [];
  const popups = [];
  let frames = 0;
  let fps = 0;
  let fpsT = performance.now();

  const g = {
    W, H, input, ctx, canvas,
    get phase() { return phase; },
    get score() { return score; },
    get best() { return best; },
    get time() { return time; },
    get tick() { return tick; },
    get world() { return world; },
    tuning: { ...(cfg.tuning || {}) },
    random: makeRandom(cfg.seed || (Date.now() & 0xffffffff)),
    sfx,
    addScore(n = 1) {
      score += n;
      if (n > 0 && Math.floor(score / 100) > Math.floor((score - n) / 100)) sfx.score();
    },
    setScore(n) { score = n; },
    /** Ends the run as a loss: game over screen, best score kept, retry with Enter, Space, R or a tap. */
    lose(text = 'Game over') { if (phase === 'playing') end('over', text); },
    /** Ends the run as a win, with its own screen and sound. */
    win(text = 'You win!') { if (phase === 'playing') end('win', text); },
    shake(power = 6, ms = 180) { shakePower = Math.max(shakePower, power); shakeLeft = Math.max(shakeLeft, ms / 1000); },
    flash(color = '#fff', ms = 90) { flashColor = color; flashLeft = ms / 1000; },
    /** Hit-stop: the world stops for a few milliseconds so a big hit lands. */
    freeze(ms = 60) { freezeLeft = Math.max(freezeLeft, ms / 1000); },
    particles(x, y, opts = {}) {
      const n = opts.count || 14;
      for (let i = 0; i < n && parts.length < 600; i++) {
        const a = Math.random() * Math.PI * 2;
        const sp = (opts.speed || 220) * (0.3 + Math.random() * 0.7);
        parts.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp, life: opts.life || 0.6,
          max: opts.life || 0.6, size: opts.size || 4, color: opts.color || accent, gravity: opts.gravity || 0 });
      }
    },
    popup(x, y, text, color = accent) { popups.push({ x, y, text: String(text), color, life: 0.8 }); },
    clamp, lerp, overlap, circleHit,
  };

  function newWorld() {
    world = cfg.init ? cfg.init(g) : {};
    if (world === undefined) world = {};
  }

  function start() {
    score = 0;
    tick = 0;
    time = 0;
    parts.length = 0;
    popups.length = 0;
    held.clear();
    fresh.clear();
    freezeLeft = shakeLeft = flashLeft = 0;
    try {
      newWorld();
    } catch (err) {
      fail(err);
      return;
    }
    phase = 'playing';
    sfx.click();
    canvas.focus();
  }

  function end(next, text) {
    phase = next;
    endText = text;
    if (score > best) {
      best = score;
      try { localStorage.setItem(bestKey, String(best)); } catch (e) { /* private mode */ }
    }
    if (next === 'win') sfx.win(); else sfx.lose();
    held.clear();
  }

  function togglePause() {
    if (phase === 'playing') { phase = 'paused'; held.clear(); }
    else if (phase === 'paused') phase = 'playing';
  }
  function autoPause() { if (phase === 'playing') { phase = 'paused'; held.clear(); } }
  window.addEventListener('blur', autoPause);
  document.addEventListener('visibilitychange', () => { if (document.hidden) autoPause(); });

  function fail(err) {
    errorText = String((err && err.message) || err).slice(0, 300);
    phase = 'error';
    console.error('game error:', err);
  }

  // ── loop ───────────────────────────────────────────────────────────────
  function step(dt) {
    if (phase !== 'playing') return;
    if (freezeLeft > 0) { freezeLeft -= dt; return; }
    tick += 1;
    time += dt;
    if (cfg.update) cfg.update(world, input, dt, g);
    fresh.clear();
  }

  function updateEffects(dt) {
    shakeLeft = Math.max(0, shakeLeft - dt);
    flashLeft = Math.max(0, flashLeft - dt);
    for (let i = parts.length - 1; i >= 0; i--) {
      const p = parts[i];
      p.life -= dt;
      if (p.life <= 0) { parts.splice(i, 1); continue; }
      p.vy += p.gravity * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
    }
    for (let i = popups.length - 1; i >= 0; i--) {
      popups[i].life -= dt;
      popups[i].y -= 40 * dt;
      if (popups[i].life <= 0) popups.splice(i, 1);
    }
  }

  function text(str, x, y, size, color = ink, align = 'center', weight = 700) {
    ctx.font = `${weight} ${size}px system-ui, -apple-system, Segoe UI, sans-serif`;
    ctx.textAlign = align;
    ctx.textBaseline = 'middle';
    ctx.lineWidth = Math.max(3, size / 7);
    ctx.strokeStyle = '#000a';
    ctx.strokeText(str, x, y);
    ctx.fillStyle = color;
    ctx.fillText(str, x, y);
  }

  function overlay(alpha = 0.55) {
    ctx.fillStyle = `rgba(0,0,0,${alpha})`;
    ctx.fillRect(0, 0, W, H);
  }

  function render() {
    ctx.save();
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
    if (shakeLeft > 0) {
      const k = shakePower * (shakeLeft > 0.05 ? 1 : shakeLeft / 0.05);
      ctx.translate((Math.random() * 2 - 1) * k, (Math.random() * 2 - 1) * k);
    }
    if (world && phase !== 'error') {
      try {
        if (cfg.draw) cfg.draw(world, ctx, g);
      } catch (err) {
        fail(err);
      }
    }
    for (const p of parts) {
      ctx.globalAlpha = Math.max(0, p.life / p.max);
      ctx.fillStyle = p.color;
      ctx.fillRect(p.x - p.size / 2, p.y - p.size / 2, p.size, p.size);
    }
    ctx.globalAlpha = 1;
    for (const p of popups) {
      ctx.globalAlpha = Math.min(1, p.life * 2);
      text(p.text, p.x, p.y, 22, p.color);
    }
    ctx.globalAlpha = 1;
    ctx.restore();
    if (flashLeft > 0) {
      ctx.globalAlpha = Math.min(0.6, flashLeft * 6);
      ctx.fillStyle = flashColor;
      ctx.fillRect(0, 0, W, H);
      ctx.globalAlpha = 1;
    }
    if (phase === 'playing' || phase === 'paused') {
      if (cfg.hud !== false) {
        text(`Score ${score}`, 20, 28, 24, ink, 'left');
        if (best > 0) text(`Best ${best}`, W - 20, 28, 20, '#ffffffb0', 'right', 600);
      }
      if (cfg.drawHud) cfg.drawHud(world, ctx, g);
    }
    if (phase === 'title') {
      if (!world) {
        try { newWorld(); } catch (err) { fail(err); }
        if (world && cfg.draw && phase === 'title') { try { cfg.draw(world, ctx, g); } catch (err) { fail(err); } }
      }
      overlay(0.62);
      text(title, W / 2, H * 0.32, Math.min(64, W / 12), accent);
      if (cfg.subtitle) text(cfg.subtitle, W / 2, H * 0.44, 24, ink, 'center', 500);
      if (cfg.controls) text(cfg.controls, W / 2, H * 0.56, 20, '#ffffffc8', 'center', 500);
      const blink = 0.8 + 0.2 * Math.sin(performance.now() / 260);
      ctx.globalAlpha = blink;
      text('Press Enter or Space — or tap — to start', W / 2, H * 0.72, 24, ink);
      ctx.globalAlpha = 1;
      if (best > 0) text(`Best ${best}`, W / 2, H * 0.84, 20, '#ffffffb0', 'center', 600);
      text('M mutes the sound', W / 2, H * 0.94, 15, '#ffffff80', 'center', 500);
    } else if (phase === 'paused') {
      overlay(0.45);
      text('Paused', W / 2, H * 0.42, 52, accent);
      text('P, Escape or tap to go on', W / 2, H * 0.56, 22, ink, 'center', 500);
    } else if (phase === 'over' || phase === 'win') {
      overlay(0.55);
      text(endText || (phase === 'win' ? 'You win!' : 'Game over'), W / 2, H * 0.34, 56, phase === 'win' ? accent : '#ff6b6b');
      text(`Score ${score} — Best ${best}`, W / 2, H * 0.5, 28, ink);
      text('Enter, Space, R or tap to play again', W / 2, H * 0.64, 22, '#ffffffc8', 'center', 500);
    } else if (phase === 'error') {
      overlay(0.75);
      text('The game hit an error', W / 2, H * 0.4, 34, '#ff6b6b');
      text(errorText, W / 2, H * 0.52, 16, ink, 'center', 500);
    }
  }

  let last = performance.now();
  let acc = 0;
  function frame(now) {
    const dt = Math.min(0.1, Math.max(0, (now - last) / 1000));
    last = now;
    acc += dt;
    let steps = 0;
    try {
      while (acc >= STEP && steps < 5) {
        step(STEP);
        acc -= STEP;
        steps += 1;
      }
    } catch (err) {
      fail(err);
    }
    if (steps === 5) acc = 0;
    updateEffects(dt);
    render();
    frames += 1;
    if (now - fpsT >= 1000) { fps = (frames * 1000) / (now - fpsT); frames = 0; fpsT = now; }
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);

  // ── test hook: Daedalus's playtest reads the game through this, never through the pixels alone ──
  function playerPos() {
    if (!cfg.player || !world) return null;
    try {
      const p = cfg.player(world);
      return p && Number.isFinite(p.x) && Number.isFinite(p.y) ? { x: p.x, y: p.y } : null;
    } catch (e) {
      return null;
    }
  }
  window.__daedalus = {
    version: 1,
    shell: true,
    getState() {
      let extra = null;
      try { extra = cfg.state && world ? cfg.state(world) : null; } catch (e) { extra = { error: String(e) }; }
      return { phase, score, best, tick, time, player: playerPos(), movesPlayer: Boolean(cfg.player),
        touch: touchMode, width: W, height: H, error: errorText || null, extra };
    },
    getStats() { return { fps, tick, particles: parts.length }; },
    /** start | pause | resume | restart | lose | win | score {n}: reach a state without playing to it. */
    sendAction(a = {}) {
      const type = typeof a === 'string' ? a : a.type;
      if (type === 'start' || type === 'restart') start();
      else if (type === 'pause' && phase === 'playing') togglePause();
      else if (type === 'resume' && phase === 'paused') togglePause();
      else if (type === 'lose') g.lose();
      else if (type === 'win') g.win();
      else if (type === 'score') g.addScore(Number(a.n) || 1);
      return this.getState();
    },
    runSelfTests() {
      const out = {};
      out.validPhase = { pass: PHASES.includes(phase), detail: phase };
      out.noError = { pass: !errorText, detail: errorText || 'no error' };
      out.canvasSized = { pass: canvas.width > 0 && canvas.height > 0, detail: `${canvas.width}x${canvas.height}` };
      const p = playerPos();
      if (cfg.player) out.playerFinite = { pass: Boolean(p), detail: p ? `${p.x.toFixed(1)},${p.y.toFixed(1)}` : 'not finite' };
      if (cfg.selfTests && world) {
        try {
          const own = cfg.selfTests(world, g) || {};
          for (const [k, v] of Object.entries(own)) {
            out[k] = typeof v === 'object' && v !== null ? { pass: Boolean(v.pass), detail: v.detail || '' }
              : { pass: Boolean(v), detail: '' };
          }
        } catch (err) {
          out.selfTests = { pass: false, detail: String((err && err.message) || err) };
        }
      }
      return out;
    },
  };
  return g;
}
