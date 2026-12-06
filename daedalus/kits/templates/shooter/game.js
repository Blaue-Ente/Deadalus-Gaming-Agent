// Starter: space shooter. Move, shoot, survive the waves, beat the last one. Built on game-shell.js.
// WAVES is the level design: add waves, change what they send. Enemies telegraph their shots (they glow first).
import { createGame, circleHit, clamp } from './game-shell.js';

const TUNING = {
  shipSpeed: 380,
  fireEvery: 0.16,       // seconds between your shots
  bulletSpeed: 720,
  enemyShotSpeed: 260,
  hp: 5,
  invulnerable: 1.0,     // seconds after a hit
  breather: 2.0,         // seconds between waves
};
const PALETTE = { space: '#05060f', nebula: '#1a1040', ship: '#6ee7ff', bullet: '#fff3a0', enemy: '#ff7a59',
  tough: '#c77dff', enemyShot: '#ff4d6d' };

// Each wave: how many of each enemy, how fast they come in, how often they shoot (seconds, lower = more).
const WAVES = [
  { count: 6, tough: 0, speed: 70, shootEvery: 3.2 },
  { count: 9, tough: 2, speed: 85, shootEvery: 2.6 },
  { count: 12, tough: 4, speed: 100, shootEvery: 2.0 },
];

function spawnWave(w, g) {
  const wave = WAVES[w.wave];
  const total = wave.count + wave.tough;
  for (let i = 0; i < total; i++) {
    const tough = i < wave.tough;
    const col = i % 6;
    const row = Math.floor(i / 6);
    w.enemies.push({
      x: g.W / 2 + (col - 2.5) * 120, y: -40 - row * 70, homeY: 90 + row * 70, r: tough ? 22 : 17,
      hp: tough ? 3 : 1, tough, phase: g.random() * 6, shootIn: 1.5 + g.random() * wave.shootEvery, glow: 0,
    });
  }
}

createGame({
  title: 'Nebula Guard',
  subtitle: `Hold the line for ${WAVES.length} waves`,
  controls: 'Arrows/WASD move · Space or Z fires · P pauses',
  width: 960,
  height: 540,
  background: PALETTE.space,
  tuning: TUNING,
  padUp: true,
  padDown: true,
  init(g) {
    const stars = [];
    for (let i = 0; i < 110; i++) stars.push({ x: g.random() * g.W, y: g.random() * g.H, z: 0.3 + g.random() });
    return {
      ship: { x: g.W / 2, y: g.H - 80, r: 16, hp: TUNING.hp, hurt: 0, cool: 0 },
      bullets: [], shots: [], enemies: [],
      wave: 0, breather: 1.2, stars, announced: -1,
    };
  },
  update(w, input, dt, g) {
    const s = w.ship;
    s.x = clamp(s.x + input.x * TUNING.shipSpeed * dt, s.r, g.W - s.r);
    s.y = clamp(s.y + input.y * TUNING.shipSpeed * dt, g.H * 0.45, g.H - s.r);
    if (input.pointer.down) {
      s.x += clamp(input.pointer.x - s.x, -TUNING.shipSpeed * dt, TUNING.shipSpeed * dt);
      s.y += clamp(input.pointer.y - s.y, -TUNING.shipSpeed * dt, TUNING.shipSpeed * dt);
    }
    s.hurt = Math.max(0, s.hurt - dt);
    s.cool -= dt;
    if ((input.action || input.pointer.down) && s.cool <= 0) {
      s.cool = TUNING.fireEvery;
      w.bullets.push({ x: s.x, y: s.y - 18, r: 4 });
      g.sfx.click();
    }
    for (const b of w.bullets) b.y -= TUNING.bulletSpeed * dt;

    // waves
    if (!w.enemies.length) {
      if (w.wave >= WAVES.length) { g.win('The nebula is safe'); return; }
      if (w.announced !== w.wave) { w.announced = w.wave; g.popup(g.W / 2, g.H / 2, `Wave ${w.wave + 1}`); }
      w.breather -= dt;
      if (w.breather <= 0) { spawnWave(w, g); w.breather = TUNING.breather; w.wave += 1; }
    }
    const wave = WAVES[Math.max(0, w.wave - 1)];
    for (const e of w.enemies) {
      e.phase += dt;
      e.y += (e.homeY - e.y) * Math.min(1, dt * 1.5);
      e.x += Math.sin(e.phase * 1.3) * wave.speed * dt;
      e.shootIn -= dt;
      e.glow = e.shootIn < 0.5 ? 1 - e.shootIn / 0.5 : 0;        // telegraph: glow before the shot
      if (e.shootIn <= 0) {
        e.shootIn = wave.shootEvery * (0.7 + g.random() * 0.6);
        const a = Math.atan2(s.y - e.y, s.x - e.x);
        w.shots.push({ x: e.x, y: e.y, vx: Math.cos(a) * TUNING.enemyShotSpeed, vy: Math.sin(a) * TUNING.enemyShotSpeed, r: 6 });
      }
      for (const b of w.bullets) {
        if (!b.dead && circleHit(b, e)) {
          b.dead = true; e.hp -= 1;
          g.particles(b.x, b.y, { color: PALETTE.bullet, count: 5, speed: 120, life: 0.25 });
          if (e.hp <= 0) {
            e.dead = true;
            const pts = e.tough ? 50 : 20;
            g.addScore(pts); g.popup(e.x, e.y, `+${pts}`);
            g.particles(e.x, e.y, { color: e.tough ? PALETTE.tough : PALETTE.enemy, count: 24 });
            g.shake(e.tough ? 7 : 4, 120); g.sfx.explode();
          } else g.sfx.hit();
        }
      }
    }
    for (const sh of w.shots) {
      sh.x += sh.vx * dt; sh.y += sh.vy * dt;
      if (s.hurt <= 0 && circleHit({ x: s.x, y: s.y, r: s.r * 0.7 }, sh)) {
        sh.dead = true; s.hp -= 1; s.hurt = TUNING.invulnerable;
        g.shake(10, 220); g.flash('#ff4d6d', 120); g.freeze(70); g.sfx.hit();
        g.particles(s.x, s.y, { color: PALETTE.ship, count: 18 });
        if (s.hp <= 0) { g.sfx.explode(); g.lose('Ship destroyed'); return; }
      }
    }
    w.bullets = w.bullets.filter((b) => !b.dead && b.y > -20);
    w.shots = w.shots.filter((sh) => !sh.dead && sh.y < g.H + 20 && sh.y > -20 && sh.x > -20 && sh.x < g.W + 20);
    w.enemies = w.enemies.filter((e) => !e.dead);
    for (const st of w.stars) { st.y += st.z * 60 * dt; if (st.y > g.H) { st.y = 0; st.x = g.random() * g.W; } }
  },
  draw(w, ctx, g) {
    const grad = ctx.createRadialGradient(g.W * 0.7, g.H * 0.3, 20, g.W * 0.7, g.H * 0.3, g.W * 0.8);
    grad.addColorStop(0, PALETTE.nebula); grad.addColorStop(1, PALETTE.space);
    ctx.fillStyle = grad; ctx.fillRect(0, 0, g.W, g.H);
    for (const st of w.stars) { ctx.fillStyle = `rgba(255,255,255,${0.3 + st.z * 0.5})`; ctx.fillRect(st.x, st.y, st.z * 2, st.z * 2); }
    ctx.fillStyle = PALETTE.bullet;
    for (const b of w.bullets) ctx.fillRect(b.x - 2, b.y - 8, 4, 14);
    for (const e of w.enemies) {
      if (e.glow > 0) {
        ctx.globalAlpha = e.glow * 0.6; ctx.fillStyle = PALETTE.enemyShot;
        ctx.beginPath(); ctx.arc(e.x, e.y, e.r + 10, 0, Math.PI * 2); ctx.fill(); ctx.globalAlpha = 1;
      }
      ctx.fillStyle = e.tough ? PALETTE.tough : PALETTE.enemy;
      ctx.beginPath();
      ctx.moveTo(e.x, e.y + e.r); ctx.lineTo(e.x - e.r, e.y - e.r * 0.6); ctx.lineTo(e.x + e.r, e.y - e.r * 0.6);
      ctx.closePath(); ctx.fill();
      ctx.strokeStyle = '#00000088'; ctx.lineWidth = 2; ctx.stroke();
    }
    ctx.fillStyle = PALETTE.enemyShot;
    for (const sh of w.shots) { ctx.beginPath(); ctx.arc(sh.x, sh.y, sh.r, 0, Math.PI * 2); ctx.fill(); }
    const s = w.ship;
    if (!(s.hurt > 0 && Math.floor(g.time * 14) % 2)) {
      ctx.fillStyle = '#ffffff55';
      ctx.beginPath(); ctx.moveTo(s.x - 6, s.y + 14); ctx.lineTo(s.x, s.y + 24 + Math.random() * 8); ctx.lineTo(s.x + 6, s.y + 14); ctx.fill();
      ctx.fillStyle = PALETTE.ship;
      ctx.beginPath(); ctx.moveTo(s.x, s.y - 20); ctx.lineTo(s.x - 16, s.y + 14); ctx.lineTo(s.x + 16, s.y + 14); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = '#05060f'; ctx.lineWidth = 3; ctx.stroke();
    }
  },
  drawHud(w, ctx, g) {
    for (let i = 0; i < TUNING.hp; i++) {
      ctx.fillStyle = i < w.ship.hp ? PALETTE.ship : '#ffffff22';
      ctx.fillRect(22 + i * 22, 52, 16, 10);
    }
    ctx.fillStyle = '#ffffffb0'; ctx.font = '600 18px system-ui'; ctx.textAlign = 'right';
    ctx.fillText(`Wave ${Math.max(1, w.wave)}/${WAVES.length}`, g.W - 20, 62);
  },
  player: (w) => w.ship,
  state: (w) => ({ hp: w.ship.hp, wave: w.wave, enemies: w.enemies.length }),
  selfTests: (w) => ({
    hpInRange: w.ship.hp >= 0 && w.ship.hp <= TUNING.hp,
    waveInRange: w.wave >= 0 && w.wave <= WAVES.length,
  }),
});
