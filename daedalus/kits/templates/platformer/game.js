// Starter: side-view platformer. Run, jump, collect, reach the flag. Built on game-shell.js.
// The feel lives in TUNING (coyote time, jump buffer, variable jump height). The level is a list of rectangles in
// LEVEL: change it, add more, but keep every gap jumpable (a full jump covers about 210 px with these numbers)
// and the flag reachable.
import { createGame, overlap, clamp } from './game-shell.js';

const TUNING = {
  runSpeed: 300,
  accel: 2400,
  friction: 2200,
  gravity: 2100,
  jumpSpeed: 760,
  jumpCut: 0.45,         // releasing jump early cuts the rise: short taps make short hops
  coyote: 0.1,           // seconds you can still jump after leaving a ledge
  jumpBuffer: 0.12,      // a jump pressed just before landing still happens
  maxFallSpeed: 1100,
  lives: 3,
};
const PALETTE = { sky1: '#1a1446', sky2: '#4b2a6b', hills: '#2b2257', ground: '#3a2f6e', top: '#8f7cf0',
  hero: '#ffb35c', spike: '#ff5d73', coin: '#ffe066', flag: '#7ef0c4' };

// x, y, w, h in world pixels. The view is 960×540; the level is wider and the camera follows.
const LEVEL = {
  width: 3200,
  solids: [
    [0, 480, 700, 60], [780, 480, 420, 60], [1290, 480, 300, 60], [1680, 480, 700, 60], [2480, 480, 720, 60],
    [380, 380, 140, 20], [560, 300, 140, 20], [960, 360, 140, 20], [1380, 340, 120, 20], [1850, 380, 140, 20],
    [2050, 290, 140, 20], [2260, 220, 140, 20], [2700, 380, 160, 20],
  ],
  spikes: [[900, 456, 60], [1760, 456, 60], [2560, 456, 90]],
  coins: [[440, 340], [620, 260], [1020, 320], [1440, 300], [1900, 340], [2110, 250], [2320, 180], [2770, 340], [3000, 440]],
  flag: [3100, 400],
  start: [80, 400],
};

function rect(a) { return { x: a[0], y: a[1], w: a[2], h: a[3] }; }

createGame({
  title: 'Lantern Hopper',
  subtitle: 'Collect the lights and reach the flag',
  controls: 'Arrows/WASD move · Space, W or Up jumps · P pauses',
  width: 960,
  height: 540,
  background: PALETTE.sky1,
  tuning: TUNING,
  init() {
    return {
      p: { x: LEVEL.start[0], y: LEVEL.start[1], w: 30, h: 40, vx: 0, vy: 0, onGround: false, coyote: 0, buffer: 0,
        face: 1, squash: 0 },
      solids: LEVEL.solids.map(rect),
      spikes: LEVEL.spikes.map(([x, y, w]) => ({ x, y, w, h: 24 })),
      coins: LEVEL.coins.map(([x, y]) => ({ x: x - 10, y: y - 10, w: 20, h: 20, got: false })),
      flag: { x: LEVEL.flag[0], y: LEVEL.flag[1], w: 20, h: 80 },
      checkpoint: [...LEVEL.start],
      lives: TUNING.lives,
      camX: 0,
      safe: 1.0,
    };
  },
  update(w, input, dt, g) {
    const p = w.p;
    w.safe = Math.max(0, w.safe - dt);
    // run
    const want = input.x * TUNING.runSpeed;
    if (input.x) { p.vx += clamp(want - p.vx, -TUNING.accel * dt, TUNING.accel * dt); p.face = input.x; }
    else p.vx -= clamp(p.vx, -TUNING.friction * dt, TUNING.friction * dt);
    // jump: coyote time + buffer + variable height
    p.coyote = p.onGround ? TUNING.coyote : Math.max(0, p.coyote - dt);
    if (input.pressed('action') || input.pressed('up')) p.buffer = TUNING.jumpBuffer;
    else p.buffer = Math.max(0, p.buffer - dt);
    if (p.buffer > 0 && p.coyote > 0) {
      p.vy = -TUNING.jumpSpeed; p.buffer = 0; p.coyote = 0; p.onGround = false; p.squash = -0.25;
      g.sfx.jump();
    }
    if (!(input.action || input.up) && p.vy < 0) p.vy *= 1 - (1 - TUNING.jumpCut) * Math.min(1, dt * 20);
    p.vy = Math.min(TUNING.maxFallSpeed, p.vy + TUNING.gravity * dt);
    // move and collide, one axis at a time
    p.x += p.vx * dt;
    for (const s of w.solids) {
      if (overlap(p, s)) { p.x = p.vx > 0 ? s.x - p.w : s.x + s.w; p.vx = 0; }
    }
    p.x = clamp(p.x, 0, LEVEL.width - p.w);
    const wasGround = p.onGround;
    p.onGround = false;
    p.y += p.vy * dt;
    for (const s of w.solids) {
      if (!overlap(p, s)) continue;
      if (p.vy > 0) { p.y = s.y - p.h; p.vy = 0; p.onGround = true; }
      else if (p.vy < 0) { p.y = s.y + s.h; p.vy = 0; }
    }
    if (p.onGround && !wasGround) { p.squash = 0.2; g.particles(p.x + p.w / 2, p.y + p.h, { count: 6, speed: 90, color: '#ffffff88', life: 0.3 }); }
    p.squash *= 0.85;
    // coins
    for (const c of w.coins) {
      if (!c.got && overlap(p, c)) {
        c.got = true; g.addScore(10); g.sfx.score();
        g.popup(c.x + 10, c.y, '+10', PALETTE.coin);
        g.particles(c.x + 10, c.y + 10, { color: PALETTE.coin, count: 12, speed: 150 });
      }
    }
    // checkpoint: the left end of the ground piece you stand on (never a spot next to a spike)
    if (p.onGround) {
      const under = w.solids.find((s) => s.h >= 40 && Math.abs(s.y - (p.y + p.h)) < 1 && p.x + p.w > s.x && p.x < s.x + s.w);
      if (under) w.checkpoint = [under.x + 12, under.y - p.h];
    }
    // hurt: spikes or falling out of the world
    const hitSpike = w.safe <= 0 && w.spikes.some((s) => overlap({ x: p.x + 4, y: p.y + 4, w: p.w - 8, h: p.h - 4 }, s));
    if (hitSpike || p.y > 700) {
      w.lives -= 1;
      g.shake(10, 220); g.flash('#ff5d73', 110); g.sfx.hit();
      g.particles(p.x + p.w / 2, Math.min(p.y, 520), { color: PALETTE.hero, count: 20 });
      if (w.lives <= 0) { g.lose('Out of lives'); return; }
      [p.x, p.y] = w.checkpoint; p.vx = 0; p.vy = 0; w.safe = 1.0;
    }
    // goal
    if (overlap(p, w.flag)) {
      const all = w.coins.every((c) => c.got);
      g.addScore(100 + (all ? 100 : 0));
      g.win(all ? 'All lights found!' : 'Flag reached!');
    }
    // camera: ahead of the hero, smooth, inside the level
    const target = clamp(p.x - g.W * 0.4 + p.face * 60, 0, LEVEL.width - g.W);
    w.camX += (target - w.camX) * Math.min(1, dt * 6);
  },
  draw(w, ctx, g) {
    const sky = ctx.createLinearGradient(0, 0, 0, g.H);
    sky.addColorStop(0, PALETTE.sky1); sky.addColorStop(1, PALETTE.sky2);
    ctx.fillStyle = sky; ctx.fillRect(0, 0, g.W, g.H);
    // parallax hills
    ctx.fillStyle = PALETTE.hills;
    for (let i = -1; i < 8; i++) {
      const x = i * 300 - ((w.camX * 0.3) % 300);
      ctx.beginPath(); ctx.ellipse(x + 150, 470, 200, 120, 0, Math.PI, 0); ctx.fill();
    }
    ctx.save();
    ctx.translate(-Math.round(w.camX), 0);
    for (const s of w.solids) {
      ctx.fillStyle = PALETTE.ground; ctx.fillRect(s.x, s.y, s.w, s.h);
      ctx.fillStyle = PALETTE.top; ctx.fillRect(s.x, s.y, s.w, 6);
    }
    ctx.fillStyle = PALETTE.spike;
    for (const s of w.spikes) {
      ctx.beginPath();
      for (let x = s.x; x < s.x + s.w; x += 15) { ctx.moveTo(x, s.y + s.h); ctx.lineTo(x + 7.5, s.y); ctx.lineTo(x + 15, s.y + s.h); }
      ctx.fill();
    }
    for (const c of w.coins) {
      if (c.got) continue;
      const bob = Math.sin(g.time * 4 + c.x) * 4;
      ctx.fillStyle = PALETTE.coin;
      ctx.beginPath(); ctx.arc(c.x + 10, c.y + 10 + bob, 9, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#ffffffaa'; ctx.fillRect(c.x + 6, c.y + 5 + bob, 3, 6);
    }
    ctx.fillStyle = '#ddd'; ctx.fillRect(w.flag.x, w.flag.y, 5, w.flag.h);
    ctx.fillStyle = PALETTE.flag;
    ctx.beginPath(); ctx.moveTo(w.flag.x + 5, w.flag.y); ctx.lineTo(w.flag.x + 45, w.flag.y + 14); ctx.lineTo(w.flag.x + 5, w.flag.y + 28); ctx.fill();
    const p = w.p;
    if (!(w.safe > 0 && Math.floor(g.time * 14) % 2)) {
      const sx = 1 + p.squash, sy = 1 - p.squash;
      ctx.save();
      ctx.translate(p.x + p.w / 2, p.y + p.h);
      ctx.scale(p.face * sx, sy);
      ctx.fillStyle = PALETTE.hero; ctx.fillRect(-p.w / 2, -p.h, p.w, p.h);
      ctx.strokeStyle = '#2a1a10'; ctx.lineWidth = 3; ctx.strokeRect(-p.w / 2, -p.h, p.w, p.h);
      ctx.fillStyle = '#2a1a10'; ctx.fillRect(4, -p.h + 10, 5, 6);
      ctx.restore();
    }
    ctx.restore();
  },
  drawHud(w, ctx) {
    ctx.fillStyle = PALETTE.hero;
    for (let i = 0; i < w.lives; i++) ctx.fillRect(22 + i * 24, 54, 16, 16);
    const got = w.coins.filter((c) => c.got).length;
    ctx.fillStyle = PALETTE.coin;
    ctx.font = '600 18px system-ui'; ctx.textAlign = 'left';
    ctx.fillText(`Lights ${got}/${w.coins.length}`, 22, 92);
  },
  player: (w) => w.p,
  state: (w) => ({ lives: w.lives, coins: w.coins.filter((c) => c.got).length, onGround: w.p.onGround }),
  selfTests: (w) => ({
    insideLevel: w.p.x >= 0 && w.p.x <= LEVEL.width,
    flagReachable: w.flag.x < LEVEL.width && w.flag.y > 0,
    livesInRange: w.lives >= 0 && w.lives <= TUNING.lives,
  }),
});
