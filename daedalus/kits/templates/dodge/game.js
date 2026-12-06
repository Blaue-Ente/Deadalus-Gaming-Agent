// Starter: arcade dodge. Move, dodge what falls, catch the stars; it gets faster. Built on game-shell.js.
// Change the theme, the art and the numbers in TUNING; keep the loop: telegraphed danger, a safe start,
// difficulty(t) rising and capped, feedback on every event.
import { createGame, circleHit, clamp } from './game-shell.js';

const TUNING = {
  playerSpeed: 420,      // px per second
  startFall: 170,        // falling speed at the start
  maxFall: 520,          // falling speed cap
  spawnEvery: 0.9,       // seconds between hazards at the start
  minSpawnEvery: 0.28,   // and at full difficulty
  rampSeconds: 75,       // seconds to reach full difficulty
  lives: 3,
  safeStart: 3,          // nothing falls in the first seconds
};
const PALETTE = { sky: '#0b1020', far: '#1b2547', ground: '#26345f', player: '#7ef0c4', hazard: '#ff6b6b', star: '#ffcc4d' };

const difficulty = (t) => clamp(t / TUNING.rampSeconds, 0, 1);

createGame({
  title: 'Star Dodger',
  subtitle: 'Dodge the meteors, catch the stars',
  controls: 'Arrows or A/D move · P pauses · M mutes',
  width: 960,
  height: 540,
  background: PALETTE.sky,
  tuning: TUNING,
  init(g) {
    const stars = [];
    for (let i = 0; i < 70; i++) stars.push({ x: g.random() * g.W, y: g.random() * g.H, s: 1 + g.random() * 2 });
    return {
      player: { x: g.W / 2, y: g.H - 70, r: 18, hurt: 0 },
      lives: TUNING.lives,
      hazards: [],
      pickups: [],
      spawnIn: TUNING.safeStart,
      starIn: 1.5,
      sky: stars,
    };
  },
  update(w, input, dt, g) {
    const p = w.player;
    p.x = clamp(p.x + input.x * TUNING.playerSpeed * dt, p.r, g.W - p.r);
    if (input.pointer.down) p.x += clamp(input.pointer.x - p.x, -TUNING.playerSpeed * dt, TUNING.playerSpeed * dt);
    p.hurt = Math.max(0, p.hurt - dt);
    const d = difficulty(g.time);
    const fall = TUNING.startFall + (TUNING.maxFall - TUNING.startFall) * d;

    w.spawnIn -= dt;
    if (w.spawnIn <= 0) {
      w.spawnIn = TUNING.spawnEvery - (TUNING.spawnEvery - TUNING.minSpawnEvery) * d;
      const r = 14 + g.random() * 16;
      w.hazards.push({ x: r + g.random() * (g.W - 2 * r), y: -r, r, vy: fall * (0.8 + g.random() * 0.4), warn: 0.5 });
    }
    w.starIn -= dt;
    if (w.starIn <= 0) {
      w.starIn = 1.6 + g.random() * 1.4;
      w.pickups.push({ x: 30 + g.random() * (g.W - 60), y: -12, r: 12, vy: 150 });
    }
    for (const h of w.hazards) {
      if (h.warn > 0) { h.warn -= dt; continue; }      // a half-second warning marker before it falls
      h.y += h.vy * dt;
      if (p.hurt <= 0 && circleHit({ x: p.x, y: p.y, r: p.r * 0.8 }, h)) {
        h.dead = true;
        p.hurt = 1.2;
        w.lives -= 1;
        g.shake(10, 220);
        g.flash('#ff6b6b', 120);
        g.freeze(70);
        g.particles(h.x, h.y, { color: PALETTE.hazard, count: 22 });
        g.sfx.hit();
        if (w.lives <= 0) { g.sfx.explode(); g.lose('Out of lives'); }
      }
    }
    for (const s of w.pickups) {
      s.y += s.vy * dt;
      if (circleHit(p, s)) {
        s.dead = true;
        g.addScore(10);
        g.popup(s.x, s.y - 10, '+10');
        g.particles(s.x, s.y, { color: PALETTE.star, count: 10, speed: 160 });
        g.sfx.powerup();
      }
    }
    if (g.tick % 60 === 0) g.addScore(1);       // surviving scores too
    w.hazards = w.hazards.filter((h) => !h.dead && h.y < g.H + 40);
    w.pickups = w.pickups.filter((s) => !s.dead && s.y < g.H + 30);
    for (const s of w.sky) { s.y += s.s * 12 * dt; if (s.y > g.H) s.y = 0; }
  },
  draw(w, ctx, g) {
    const grad = ctx.createLinearGradient(0, 0, 0, g.H);
    grad.addColorStop(0, PALETTE.sky);
    grad.addColorStop(1, PALETTE.far);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, g.W, g.H);
    ctx.fillStyle = '#ffffff88';
    for (const s of w.sky) ctx.fillRect(s.x, s.y, s.s, s.s);
    ctx.fillStyle = PALETTE.ground;
    ctx.fillRect(0, g.H - 40, g.W, 40);

    for (const h of w.hazards) {
      if (h.warn > 0) {                                   // telegraph: a blinking marker where it will fall
        ctx.globalAlpha = 0.4 + 0.4 * Math.sin(g.time * 30);
        ctx.fillStyle = PALETTE.hazard;
        ctx.fillRect(h.x - h.r, 2, h.r * 2, 6);
        ctx.globalAlpha = 1;
        continue;
      }
      ctx.fillStyle = PALETTE.hazard;
      ctx.beginPath(); ctx.arc(h.x, h.y, h.r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#00000066'; ctx.lineWidth = 3; ctx.stroke();
    }
    for (const s of w.pickups) {
      ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(g.time * 2);
      ctx.fillStyle = PALETTE.star;
      ctx.beginPath();
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2;
        const r = i % 2 ? s.r * 0.45 : s.r;
        ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r);
      }
      ctx.closePath(); ctx.fill(); ctx.restore();
    }
    const p = w.player;
    if (!(p.hurt > 0 && Math.floor(g.time * 12) % 2)) {   // blink while invulnerable
      ctx.fillStyle = '#00000055';
      ctx.beginPath(); ctx.ellipse(p.x, g.H - 38, p.r, 5, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = PALETTE.player;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#0b1020'; ctx.lineWidth = 3; ctx.stroke();
      ctx.fillStyle = '#0b1020';
      ctx.fillRect(p.x - 7, p.y - 5, 4, 6); ctx.fillRect(p.x + 3, p.y - 5, 4, 6);
    }
  },
  drawHud(w, ctx, g) {
    for (let i = 0; i < w.lives; i++) {
      ctx.fillStyle = PALETTE.player;
      ctx.beginPath(); ctx.arc(28 + i * 26, 64, 9, 0, Math.PI * 2); ctx.fill();
    }
  },
  player: (w) => w.player,
  state: (w) => ({ lives: w.lives, hazards: w.hazards.length }),
  selfTests: (w) => ({
    livesInRange: w.lives >= 0 && w.lives <= TUNING.lives,
    playerOnScreen: w.player.x >= 0 && w.player.x <= 960,
  }),
});
