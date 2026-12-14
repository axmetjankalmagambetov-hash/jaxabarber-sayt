/**
 * Jaxa Barber 2.0 (Obsidian Ice) — Section-2 Strictly-Vertical Macro 60 FPS Clipper Engine
 *
 * Rules:
 *  - Completely hidden & idle (0% draw cost) on Section 1 (#hero) so Hero stays clean for future changes.
 *  - Activates smoothly from Section 2 (#macro-sections -> #why-us) through #delivery using GSAP ScrollTrigger.
 *  - Strictly upright 90° vertical axis, 20 photorealistic WebP layers decoded via createImageBitmap().
 *  - Sideways left/right sequential scatter (v12) with 100% visible reassembly under closing shells,
 *    3D hologram orbital rings, vertical laser spine, crimson pulses, & dashed CAD docking connectors.
 */

const MACRO_TRACK = {
  x: [0, 0, 0, 0, 0, 0],
  y: [10, 6, 0, -6, 6, 10],
  s: [0.43, 0.50, 0.48, 0.47, 0.45, 0.43],
  rz: [90, 90, 90, 90, 90, 90],
  rx: [0, 12, -10, 12, -8, 0],
  ry: [0, -16, 18, -16, 12, 0],
  focus: [0, -175, 0, 145, 45, 0],
  axial: 1.0,
};

function clamp(x, a = 0, b = 1) {
  return x < a ? a : x > b ? b : x;
}

function smoothstep(a, b, x) {
  const t = clamp((x - a) / Math.max(1e-6, b - a), 0, 1);
  return t * t * (3 - 2 * t);
}

function smoother(t) {
  t = clamp(t, 0, 1);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function catmull(vals, p) {
  const n = vals.length - 1;
  const f = clamp(p, 0, 1) * n;
  const i = Math.min(n - 1, Math.floor(f));
  const t = f - i;
  const v0 = vals[Math.max(0, i - 1)];
  const v1 = vals[i];
  const v2 = vals[i + 1];
  const v3 = vals[Math.min(n, i + 2)];
  const m1 = i === 0 ? 0.45 * (v2 - v1) : 0.5 * (v2 - v0);
  const m2 = i === n - 1 ? 0.45 * (v2 - v1) : 0.5 * (v3 - v1);
  const t2 = t * t;
  const t3 = t2 * t;
  return (2 * t3 - 3 * t2 + 1) * v1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * v2 + (t3 - t2) * m2;
}

function rotXYZ(x, y, z, rx, ry, rz) {
  const cx = Math.cos(rx), sx = Math.sin(rx);
  const y1 = y * cx - z * sx, z1 = y * sx + z * cx;
  const cy = Math.cos(ry), sy = Math.sin(ry);
  const x2 = x * cy + z1 * sy, z2 = -x * sy + z1 * cy;
  const cz = Math.cos(rz), sz = Math.sin(rz);
  return [x2 * cz - y1 * sz, x2 * sz + y1 * cz, z2];
}

function stepEnvelope(p, win) {
  const t0 = win[0], t1 = win[1];
  if (p <= 0.5) return smoother((p - t0) / Math.max(1e-6, t1 - t0));
  return smoother((1 - t0 - p) / Math.max(1e-6, t1 - t0));
}

function makeGlowCanvas(rgb) {
  const s = 256;
  const c = document.createElement('canvas');
  c.width = c.height = s;
  const g = c.getContext('2d');
  const r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
  r.addColorStop(0, `rgba(${rgb}, 0.20)`);
  r.addColorStop(0.5, `rgba(${rgb}, 0.07)`);
  r.addColorStop(1, `rgba(${rgb}, 0)`);
  g.fillStyle = r;
  g.fillRect(0, 0, s, s);
  return c;
}

export function initMacroClipper(canvas, { triggerSelector = '#macro-sections', onTelemetry } = {}) {
  if (!canvas) return null;
  const ctx = canvas.getContext('2d', { alpha: true });
  if (!ctx) return null;

  const isTouch = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  // 'high' smoothing is a costly filter per drawImage on phone GPUs; 'medium' looks the same at phone sizes.
  const SMOOTHING = isTouch ? 'medium' : 'high';
  let reducedMotion = Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  let W = 1, H = 1, dpr = 1, portrait = false;
  let layersMeta = null;
  let specMeta = null;
  const bitmaps = {};
  const glowCrimson = makeGlowCanvas('229, 36, 59');
  const glowIce = makeGlowCanvas('103, 198, 248');

  const playhead = { p: 0, alpha: 0 };
  let lastP = 0;
  let scrollVel = 0;
  let dirty = true;
  let idleSkip = false;
  let rafId = 0;
  let lastTickT = performance.now();
  const bootT = lastTickT;
  let stProgress = null;
  let stReveal = null;

  // Telemetry state
  let telemetryOn = false;
  let activeFrames = 0;
  let slowFrames = 0;
  let windowStart = 0;
  let prevActiveT = 0;

  function resize() {
    const rawDpr = window.devicePixelRatio || 1;
    // Phones: never upscale past the screen, cap at 1.5 (a 2.25x full-screen canvas cost ~4x the pixels per frame).
    dpr = isTouch ? Math.min(rawDpr, 1.5) : Math.min(2.25, Math.max(rawDpr, 1.75));
    const cw = window.innerWidth || 360;
    const ch = window.innerHeight || 640;
    portrait = ch > cw * 1.05;
    W = Math.max(1, Math.round(cw * dpr));
    H = Math.max(1, Math.round(ch * dpr));
    if (canvas.width !== W || canvas.height !== H) {
      canvas.width = W;
      canvas.height = H;
    }
    ctx.imageSmoothingEnabled = true;
    if ('imageSmoothingQuality' in ctx) ctx.imageSmoothingQuality = SMOOTHING;
    dirty = true;
  }

  function proj3(wx, wy, wz, cx, cy, k, scGlobal, focal) {
    const wzs = clamp(wz * scGlobal, -850, 750);
    const kp = focal / (focal - wzs);
    return [cx + wx * scGlobal * k * kp, cy + wy * scGlobal * k * kp, kp];
  }

  function poseForProgress(p, secNow, vel) {
    if (!layersMeta || !specMeta) return null;
    p = clamp(p, 0, 1);
    const DEG = Math.PI / 180;
    const sin1 = Math.sin(Math.PI * p);
    const sin2 = Math.sin(2 * Math.PI * p);
    const bell = 0.5 * (1 - Math.cos(2 * Math.PI * p));

    const liveX = reducedMotion ? 0 : Math.sin(secNow * 1.3) * 1.8 * bell;
    const liveY = reducedMotion ? 0 : Math.cos(secNow * 1.0) * 2.2 * bell;
    const velBankY = reducedMotion ? 0 : clamp(vel * 10, -6, 6);
    const velBankZ = reducedMotion ? 0 : clamp(vel * -2.2, -2, 2);
    const velBoost = reducedMotion ? 1 : 1 + clamp(Math.abs(vel) * 0.08, 0, 0.07) * bell;

    const grx = (catmull(MACRO_TRACK.rx, p) + liveX) * DEG;
    const gry = (catmull(MACRO_TRACK.ry, p) + liveY + velBankY) * DEG;
    const grz = (catmull(MACRO_TRACK.rz, p) + velBankZ) * DEG;
    const axial = MACRO_TRACK.axial * velBoost;
    const focusLx = catmull(MACRO_TRACK.focus, p);
    const foc3 = rotXYZ(focusLx, 0, 0, grx, gry, grz);

    const g = {
      x: catmull(MACRO_TRACK.x, p),
      y: catmull(MACRO_TRACK.y, p) + (reducedMotion ? 0 : Math.sin(secNow * 1.45) * 5 * bell),
      z: 70 * sin1,
      s: catmull(MACRO_TRACK.s, p),
      rx: grx,
      ry: gry,
      rz: grz,
      fx: foc3[0],
      fy: foc3[1],
      fz: foc3[2],
      axial,
      bell,
      pulse: (p * 3 + secNow * 0.55) % 1,
    };

    const glow = lerp(0.82, 0.56, bell);
    const windows = specMeta.stepWindows;
    const parts3d = specMeta.macroParts3d || specMeta.parts3d;
    const shellOpen = stepEnvelope(p, windows[2]);
    const list = layersMeta.parts;
    const items = new Array(list.length);
    const connectors = [];

    for (let i = 0; i < list.length; i++) {
      const meta = list[i];
      const pid = meta.id;
      const hx = meta.home[0], hy = meta.home[1];
      const cfg = parts3d[pid];
      const e = stepEnvelope(p, windows[cfg.step]);

      const tx = cfg.p3[0] * axial;
      const ty = cfg.p3[1] * velBoost;
      const tz = cfg.p3[2] * velBoost;

      const bladeStroke = pid === 'pichoq' ? 14 * Math.sin(6 * Math.PI * p + secNow * 2.2) * bell : 0;
      const breathZ = (22 * Math.sin(2 * Math.PI * p + cfg.step * 0.7) + (reducedMotion ? 0 : 7 * Math.sin(secNow * 1.8 + i))) * e;
      const lx = lerp(hx, tx, e);
      const ly = lerp(hy, ty + bladeStroke, e);
      const lz = lerp(0, tz + breathZ, e);

      const w3 = rotXYZ(lx, ly, lz, grx, gry, grz);
      const wx = w3[0] - g.fx;
      const wy = w3[1] - g.fy;
      const wz = w3[2] - g.fz + g.z * e;

      if (e > 0.06 && pid !== 'taroq') {
        const anc = cfg.anchor;
        const ax = anc[0] * axial;
        const aw3 = rotXYZ(lerp(hx, ax, e), lerp(hy, anc[1], e), lerp(0, anc[2], e), grx, gry, grz);
        const dist3 = Math.hypot(tx - ax, ty - anc[1]) + Math.abs(tz - anc[2]);
        if (dist3 > 60) {
          connectors.push([wx, wy, wz, aw3[0] - g.fx, aw3[1] - g.fy, aw3[2] - g.fz + g.z * e, e]);
        }
      }

      const prx = e * ((cfg.tiltX || 10) * DEG * sin2 + 0.45 * grx);
      const pry = e * ((cfg.tiltY || 12) * DEG * sin1 + 0.45 * gry);
      const prz = grz + e * (cfg.spinZ || 0) * DEG;

      const vol = cfg.vol !== undefined ? cfg.vol : 0.72;
      const uVec = rotXYZ(1, 0, 0, prx, pry, 0);
      const vVec = rotXYZ(0, 1, 0, prx, pry, 0);
      let ux0 = uVec[0], uy0 = uVec[1], vx0 = vVec[0], vy0 = vVec[1];
      const um = Math.hypot(ux0, uy0);
      if (um < vol && um > 1e-6) { ux0 *= vol / um; uy0 *= vol / um; }
      const vm = Math.hypot(vx0, vy0);
      if (vm < vol && vm > 1e-6) { vx0 *= vol / vm; vy0 *= vol / vm; }

      const sc = lerp(meta.kind === 'inner' ? 0.94 : 1, cfg.s !== undefined ? cfg.s : 1, e);
      let op = 1;
      if (meta.kind === 'inner') {
        const isFastener = pid === 'vint1' || pid === 'vint2' || pid === 'vint3' || pid === 'vint4'
          || pid === 'richag_vint' || pid === 'shayba1' || pid === 'shayba2';
        if (isFastener) {
          op = smoothstep(0, 0.04, e);
        } else if (pid === 'taroq') {
          op = smoothstep(0, 0.12, e);
        } else {
          op = smoothstep(0.02, 0.14, Math.max(e, shellOpen));
        }
      }

      const flip = 1 - smoothstep(0.06, 0.42, e);
      let sx = 1;
      if (meta.flip === 'edge') sx = clamp(2 * flip - 1, 0, 1);
      else if (meta.flip === 'face') sx = clamp(1 - 2 * flip, 0, 1);

      const cz = Math.cos(prz), sz = Math.sin(prz);
      const ux = (ux0 * cz - uy0 * sz) * sx;
      const uy = (ux0 * sz + uy0 * cz) * sx;
      const vx = vx0 * cz - vy0 * sz;
      const vy = vx0 * sz + vy0 * cz;

      const shade = clamp(1 + 0.24 * (wz / 520) * e, 0.74, 1.16);
      const sortKey = wz * (e * e) + meta.z * (1 - e * 0.65) * 28;

      items[i] = { id: pid, w: meta.w, h: meta.h, wx, wy, wz, e, ux, uy, vx, vy, sc, op, sx, shade, sort: sortKey };
    }

    items.sort((a, b) => a.sort - b.sort);

    return {
      g,
      glow,
      items,
      connectors,
      focal: specMeta.focal || 1500,
      rings: specMeta.macroRings || specMeta.rings || [],
      spineLine: specMeta.macroSpineLine || [-720, 720],
    };
  }

  function drawGuides(pose, cx, cy, k, scGlobal, front) {
    const g = pose.g;
    const bell = g.bell;
    if (bell < 0.03) return;
    const focal = pose.focal;
    const axial = g.axial;
    const DEG = Math.PI / 180;
    const steps = 80;

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.lineWidth = Math.max(1, 1.25 * k);

    for (let r = 0; r < pose.rings.length; r++) {
      const rCfg = pose.rings[r];
      const pz = (rCfg.phaseZ || 0) * DEG;
      const rzPlane = (rCfg.rotZ || 0) * DEG;
      const alpha = bell * (front ? 0.20 : 0.08);
      if (alpha < 0.01) continue;
      ctx.strokeStyle = `rgba(${rCfg.color},${alpha.toFixed(3)})`;

      const pts = new Array(steps + 1);
      for (let s = 0; s <= steps; s++) {
        const ang = (2 * Math.PI * s) / steps;
        const ox = rCfg.rx * axial * Math.cos(ang);
        const oy = rCfg.ry * Math.sin(ang);
        const oz = rCfg.rz * Math.sin(ang + pz);
        const inc = rotXYZ(ox, oy, oz, 0, 0, rzPlane);
        const w3 = rotXYZ(inc[0] * bell, inc[1] * bell, inc[2] * bell, g.rx, g.ry, g.rz);
        const pr = proj3(w3[0] - g.fx, w3[1] - g.fy, w3[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);
        pts[s] = [pr[0], pr[1], w3[2] - g.fz + g.z * bell];
      }

      ctx.beginPath();
      let pen = false;
      for (let j = 0; j < steps; j++) {
        const p0 = pts[j], p1 = pts[j + 1];
        if ((0.5 * (p0[2] + p1[2]) >= 0) !== front) { pen = false; continue; }
        if (!pen) { ctx.moveTo(p0[0], p0[1]); pen = true; }
        ctx.lineTo(p1[0], p1[1]);
      }
      ctx.stroke();
    }

    if (!front) {
      const spA = pose.spineLine[0] * axial * bell;
      const spB = pose.spineLine[1] * axial * bell;
      const wA = rotXYZ(spA, 0, 0, g.rx, g.ry, g.rz);
      const wB = rotXYZ(spB, 0, 0, g.rx, g.ry, g.rz);
      const pA = proj3(wA[0] - g.fx, wA[1] - g.fy, wA[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);
      const pB = proj3(wB[0] - g.fx, wB[1] - g.fy, wB[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);

      ctx.strokeStyle = `rgba(103,198,248,${(bell * 0.28).toFixed(3)})`;
      ctx.lineWidth = Math.max(1, 1.45 * k);
      ctx.beginPath();
      ctx.moveTo(pA[0], pA[1]);
      ctx.lineTo(pB[0], pB[1]);
      ctx.stroke();

      for (let spI = 0; spI < 3; spI++) {
        const uSp = (g.pulse + spI / 3) % 1;
        const lxSp = lerp(spB * 0.85, spA * 0.85, uSp);
        const wSp = rotXYZ(lxSp, 0, 0, g.rx, g.ry, g.rz);
        const pSp = proj3(wSp[0] - g.fx, wSp[1] - g.fy, wSp[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);
        const aSp = bell * Math.sin(Math.PI * uSp) * 0.85;
        if (aSp > 0.02) {
          ctx.fillStyle = `rgba(255,105,125,${aSp.toFixed(3)})`;
          ctx.beginPath();
          ctx.arc(pSp[0], pSp[1], Math.max(2, 4 * k * pSp[2]), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      ctx.setLineDash([4 * k, 4 * k]);
      ctx.lineWidth = Math.max(1, 1.15 * k);
      for (let cI = 0; cI < pose.connectors.length; cI++) {
        const cn = pose.connectors[cI];
        const aC = cn[6] * bell * 0.34;
        if (aC < 0.02) continue;
        const c0 = proj3(cn[0], cn[1], cn[2], cx, cy, k, scGlobal, focal);
        const c1 = proj3(cn[3], cn[4], cn[5], cx, cy, k, scGlobal, focal);
        ctx.strokeStyle = `rgba(125,211,252,${aC.toFixed(3)})`;
        ctx.beginPath();
        ctx.moveTo(c0[0], c0[1]);
        ctx.lineTo(c1[0], c1[1]);
        ctx.stroke();

        ctx.fillStyle = `rgba(229,36,59,${Math.min(1, aC + 0.2).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(c1[0], c1[1], Math.max(1.6, 2.4 * k), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.setLineDash([]);
    }
    ctx.restore();
  }

  function drawPose(pose) {
    if (!pose || !layersMeta) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.imageSmoothingEnabled = true;
    if ('imageSmoothingQuality' in ctx) ctx.imageSmoothingQuality = SMOOTHING;

    const stageW = portrait ? 960 : 1600;
    const stageH = portrait ? 1520 : 900;
    const k = Math.min(W / stageW, H / stageH);
    const g = pose.g;
    const scGlobal = portrait ? g.s * 0.88 : g.s;
    const cx = W * 0.5 + g.x * k;
    const cy = H * 0.5 + g.y * k;
    const focal = pose.focal;

    if (pose.glow > 0.02) {
      const gw = 1420 * k * scGlobal * (0.85 + 0.35 * pose.glow);
      const gh = gw * 0.86;
      ctx.save();
      ctx.globalAlpha = clamp(pose.glow * 0.72, 0, 1);
      ctx.drawImage(glowCrimson, cx - gw * 0.5, cy - gh * 0.5, gw, gh);
      ctx.globalAlpha = clamp((1.15 - pose.glow * 0.45) * 0.5, 0.14, 0.56);
      ctx.drawImage(glowIce, cx - gw * 0.44, cy - gh * 0.54, gw * 0.9, gh * 0.95);
      ctx.restore();
    }

    drawGuides(pose, cx, cy, k, scGlobal, false);

    let frontDrawn = false;
    const items = pose.items;
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (!frontDrawn && it.wz * it.e >= 0 && g.bell > 0.03) {
        drawGuides(pose, cx, cy, k, scGlobal, true);
        frontDrawn = true;
      }
      if (it.op * it.sx < 0.01) continue;
      const bmp = bitmaps[it.id];
      if (!bmp) continue;

      const pr = proj3(it.wx, it.wy, it.wz, cx, cy, k, scGlobal, focal);
      const m = k * scGlobal * pr[2] * it.sc;
      ctx.save();
      const depthAlpha = it.shade < 1 ? it.op * (0.62 + 0.38 * it.shade) : it.op;
      ctx.globalAlpha = clamp(depthAlpha, 0, 1);
      ctx.setTransform(it.ux * m, it.uy * m, it.vx * m, it.vy * m, pr[0], pr[1]);
      ctx.drawImage(bmp, -it.w * 0.5, -it.h * 0.5, it.w, it.h);
      ctx.restore();
    }

    if (!frontDrawn) drawGuides(pose, cx, cy, k, scGlobal, true);
  }

  function loadSprite(folder, part) {
    const url = `./assets/macro-clipper/qatlamlar/${folder}/${part.id}.webp`;
    if (window.createImageBitmap && window.fetch) {
      return fetch(url)
        .then((r) => r.blob())
        .then((b) => createImageBitmap(b))
        .then((bmp) => {
          bitmaps[part.id] = bmp;
          dirty = true;
        });
    }
    return new Promise((resolve, reject) => {
      const im = new Image();
      im.decoding = 'async';
      im.onload = () => { bitmaps[part.id] = im; dirty = true; resolve(); };
      im.onerror = reject;
      im.src = url;
    });
  }

  function setupScrollTrigger() {
    const triggerEl = document.querySelector(triggerSelector);
    if (!triggerEl) return;

    if (window.gsap && window.ScrollTrigger) {
      window.gsap.registerPlugin(window.ScrollTrigger);

      // Reveal ONLY starting from Section 2 (#macro-sections), strictly hidden on Section 1 (#hero)
      stReveal = window.ScrollTrigger.create({
        id: 'obsidian-macro-reveal',
        trigger: triggerEl,
        start: 'top 84%',
        end: 'top 36%',
        scrub: true,
        onUpdate(self) {
          const alpha = window.scrollY < 24 ? 0 : self.progress;
          playhead.alpha = alpha;
          canvas.style.opacity = alpha.toFixed(3);
          if (alpha <= 0.001) {
            ctx.setTransform(1, 0, 0, 1, 0, 0);
            ctx.clearRect(0, 0, W, H);
          }
          dirty = true;
        },
        onLeaveBack() {
          playhead.alpha = 0;
          canvas.style.opacity = '0';
          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.clearRect(0, 0, W, H);
        },
      });

      // Drive 0% -> 100% strictly-vertical Macro sideways scatter + visible reassembly across Section 2 -> Footer
      stProgress = window.gsap.to(playhead, {
        p: 1,
        ease: 'none',
        scrollTrigger: {
          id: 'obsidian-macro-progress',
          trigger: triggerEl,
          start: 'top 78%',
          end: 'bottom bottom',
          scrub: reducedMotion ? true : isTouch ? 0.20 : 0.34,
          onUpdate() {
            dirty = true;
          },
        },
      });

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(() => {
          window.ScrollTrigger.refresh();
          dirty = true;
        });
      }
    }
  }

  function tick(nowT) {
    const dtSec = Math.max(0.001, Math.min(0.06, (nowT - lastTickT) * 0.001));
    lastTickT = nowT;

    // 0% CPU/GPU draw cost while user is on Section 1 (#hero)
    if (playhead.alpha > 0.005) {
      const instVel = (playhead.p - lastP) / dtSec;
      lastP = playhead.p;
      scrollVel += (instVel - scrollVel) * Math.min(1, dtSec * 10);
      if (Math.abs(scrollVel) < 0.001) scrollVel = 0;

      const isExploded = playhead.p > 0.012 && playhead.p < 0.988 && !reducedMotion;
      const scrolling = Math.abs(scrollVel) > 0.002;
      // While the finger rests, the idle sway on phones runs at ~30 fps: it is slow motion, and it frees the CPU.
      idleSkip = isTouch && isExploded && !scrolling && !dirty ? !idleSkip : false;
      if ((dirty || isExploded || scrolling) && !idleSkip) {
        dirty = false;
        const t0 = performance.now();
        drawPose(poseForProgress(playhead.p, (nowT - bootT) * 0.001, scrollVel));
        const drawMs = performance.now() - t0;

        if (telemetryOn && typeof onTelemetry === 'function') {
          if (prevActiveT > 0 && nowT - prevActiveT < 120) {
            const dt = nowT - prevActiveT;
            if (!windowStart) windowStart = prevActiveT;
            activeFrames += 1;
            if (drawMs > 12 || dt > 28) slowFrames += 1;
            if (nowT - windowStart >= 450 && activeFrames >= 4) {
              const fps = Math.min(144, Math.round((activeFrames * 1000) / (nowT - windowStart)));
              const slowPct = Math.round((slowFrames / activeFrames) * 100);
              onTelemetry({ fps, slowPct, progress: playhead.p, visible: true });
              activeFrames = 0;
              slowFrames = 0;
              windowStart = nowT;
            }
          } else {
            windowStart = 0;
            activeFrames = 0;
            slowFrames = 0;
          }
          prevActiveT = nowT;
        }
      }
    } else if (telemetryOn && typeof onTelemetry === 'function' && dirty) {
      dirty = false;
      onTelemetry({ fps: 60, slowPct: 0, progress: 0, visible: false });
    }

    rafId = requestAnimationFrame(tick);
  }

  // Start hidden on Hero
  canvas.style.opacity = '0';
  resize();
  window.addEventListener('resize', resize, { passive: true });
  setupScrollTrigger();
  rafId = requestAnimationFrame(tick);

  const ultraLowRam = navigator.deviceMemory && navigator.deviceMemory <= 1 && window.innerWidth < 420;
  const folder = ultraLowRam ? '05x' : '1x';

  Promise.all([
    fetch('./assets/macro-clipper/qatlamlar/layers.json').then((r) => r.json()),
    fetch('./assets/macro-clipper/holatlar.json').then((r) => r.json()),
  ]).then(([layers, spec]) => {
    layersMeta = layers;
    specMeta = spec;
    dirty = true;
    layersMeta.parts.forEach((part) => loadSprite(folder, part));
  });

  return {
    setReducedMotion(val) {
      reducedMotion = Boolean(val);
      dirty = true;
    },
    setTelemetryVisible(val) {
      telemetryOn = Boolean(val);
      dirty = true;
    },
    refresh() {
      resize();
      if (window.ScrollTrigger) window.ScrollTrigger.refresh();
      dirty = true;
    },
    getProgress() {
      return playhead.p;
    },
    getAlpha() {
      return playhead.alpha;
    },
    dispose() {
      cancelAnimationFrame(rafId);
      window.removeEventListener('resize', resize);
      if (stReveal) stReveal.kill();
      if (stProgress) stProgress.kill();
    },
  };
}
