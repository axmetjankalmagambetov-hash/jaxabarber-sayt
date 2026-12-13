/**
 * Jaxa Barber — True 3D PBR Vertical 360° Sequential Exploded-View Clipper Engine (Three.js)
 *
 * Strictly implements the owner's visual & motion choreography:
 *   1. Stands strictly VERTICAL in the center at a balanced MEDIUM viewing distance.
 *   2. Phase 1 (0% -> 35%): Strict sequential left/right staggered disassembly:
 *        - Front/upper glossy candy-red split shell -> LEFT
 *        - Rear/lower candy-red split shell -> RIGHT
 *        - Strictly ONLY 2 threaded gold bolts at top (1 top-LEFT, 1 top-RIGHT)
 *        - Gold bottom ring cap -> DOWN
 *        - Internal blue Li-ion battery, silver L-bracket, and 3D helical coil spring -> inner-RIGHT
 *   3. Phase 2 (35% -> 67%): Continuous silky true-3D 360° turntable rotation (0° -> 360°)
 *      with real PBR studio PMREM reflections, curved hollow shells, copper motor, SMD PCB, & machined teeth.
 *   4. Phase 3 (67% -> 100%): Strict reverse sequential reassembly back into the assembled vertical clipper.
 *
 * Exposes `window.JaxaVertikal3D` so both `portlash.js` (60 FPS GSAP ScrollTrigger) and
 * `tools/render_vertikal_3d_video.py` (deterministic 1080p / 9:16 60 FPS video capture) drive the exact same 3D scene.
 */
import * as THREE from '../obsidian-ice-design/vendor/three.module.js';

function clamp(v, a = 0, b = 1) {
  return v < a ? a : v > b ? b : v;
}

function smoothstep(a, b, x) {
  const t = clamp((x - a) / Math.max(1e-6, b - a));
  return t * t * (3 - 2 * t);
}

function smoother(t) {
  t = clamp(t);
  return t * t * t * (t * (t * 6 - 15) + 10);
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

/* ---------- Procedural High-Res PBR Textures ---------- */

function createDiamondKnurlBump() {
  const size = 512;
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#383838';
  ctx.fillRect(0, 0, size, size);

  const step = 16;
  for (let y = 0; y < size; y += step) {
    for (let x = 0; x < size; x += step) {
      const cx = x + step * 0.5;
      const cy = y + step * 0.5;
      const grad = ctx.createRadialGradient(cx, cy, 0.5, cx, cy, step * 0.52);
      grad.addColorStop(0, '#ffffff');
      grad.addColorStop(0.55, '#b8b8b8');
      grad.addColorStop(1, '#1e1e1e');
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.moveTo(cx, y + 0.8);
      ctx.lineTo(x + step - 0.8, cy);
      ctx.lineTo(cx, y + step - 0.8);
      ctx.lineTo(x + 0.8, cy);
      ctx.closePath();
      ctx.fill();
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(7, 8);
  tex.anisotropy = 8;
  return tex;
}

function createCopperWireBump() {
  const w = 128, h = 256;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');
  for (let y = 0; y < h; y += 6) {
    const g = ctx.createLinearGradient(0, y, 0, y + 6);
    g.addColorStop(0, '#2a2a2a');
    g.addColorStop(0.45, '#ffffff');
    g.addColorStop(1, '#2a2a2a');
    ctx.fillStyle = g;
    ctx.fillRect(0, y, w, 6);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 4);
  return tex;
}

function createPCBTexture() {
  const w = 512, h = 1024;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');

  // Deep emerald solder mask
  ctx.fillStyle = '#155d34';
  ctx.fillRect(0, 0, w, h);

  // Subtle circuit traces
  ctx.strokeStyle = '#25874d';
  ctx.lineWidth = 4;
  for (let i = 0; i < 24; i++) {
    const x0 = 36 + (i * 19) % (w - 72);
    const y0 = 30 + (i * 41) % (h - 60);
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.lineTo(x0, y0 + 110);
    ctx.lineTo(x0 + (i % 2 ? 42 : -42), y0 + 152);
    ctx.lineTo(x0 + (i % 2 ? 42 : -42), y0 + 260);
    ctx.stroke();
  }

  // White silkscreen outlines & tiny labels
  ctx.strokeStyle = 'rgba(235,245,238,0.65)';
  ctx.lineWidth = 2.5;
  ctx.strokeRect(20, 20, w - 40, h - 40);
  ctx.strokeRect(140, 220, 232, 232);
  ctx.strokeRect(64, 540, 140, 140);
  ctx.strokeRect(308, 540, 140, 140);

  // Gold solder pads & vias
  ctx.fillStyle = '#e7c165';
  const pads = [
    [60, 80], [110, 80], [402, 80], [452, 80],
    [70, 320], [70, 360], [70, 400], [442, 320], [442, 360], [442, 400],
    [90, 760], [140, 760], [372, 760], [422, 760],
    [180, 910], [220, 910], [260, 910], [300, 910], [340, 910],
  ];
  for (const [px, py] of pads) {
    ctx.beginPath();
    ctx.arc(px, py, 10, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#0d2618';
    ctx.beginPath();
    ctx.arc(px, py, 4.5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#e7c165';
  }

  // Silver SMD pad rows
  ctx.fillStyle = '#cfd8e3';
  for (let row = 0; row < 10; row++) {
    ctx.fillRect(104, 150 + row * 24, 18, 10);
    ctx.fillRect(390, 150 + row * 24, 18, 10);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function createBatteryWrapTexture() {
  const w = 512, h = 512;
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  const ctx = c.getContext('2d');

  const g = ctx.createLinearGradient(0, 0, w, 0);
  g.addColorStop(0, '#1462c9');
  g.addColorStop(0.5, '#2587f5');
  g.addColorStop(1, '#1462c9');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);

  // Subtle dark band + technical spec print
  ctx.fillStyle = 'rgba(7, 25, 58, 0.25)';
  ctx.fillRect(0, 36, w, 18);
  ctx.fillRect(0, h - 54, w, 18);

  ctx.save();
  ctx.translate(w * 0.5, h * 0.5);
  ctx.rotate(-Math.PI / 2);
  ctx.fillStyle = 'rgba(12, 34, 72, 0.72)';
  ctx.font = '700 28px monospace';
  ctx.textAlign = 'center';
  ctx.fillText('INR18650  LI-ION  3.7V  3300mAh', 0, -10);
  ctx.font = '600 18px monospace';
  ctx.fillText('HIGH-TORQUE PRO CELL  ·  +  /  -', 0, 22);
  ctx.restore();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function createPowerIconTexture() {
  const s = 256;
  const c = document.createElement('canvas');
  c.width = c.height = s;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#e5bc63';
  ctx.fillRect(0, 0, s, s);

  ctx.strokeStyle = '#6c4d14';
  ctx.lineWidth = 14;
  ctx.lineCap = 'round';
  ctx.beginPath();
  ctx.arc(s / 2, s / 2 + 12, 54, -Math.PI * 0.25, Math.PI * 1.25);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(s / 2, s / 2 - 54);
  ctx.lineTo(s / 2, s / 2 + 6);
  ctx.stroke();

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

/* ---------- Studio PMREM Environment (Luxury Commercial Lighting) ---------- */

function buildStudioEnvironment(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x282d38);

  const addPanel = (w, h, color, pos, rot) => {
    const mat = new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide });
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat);
    mesh.position.set(...pos);
    mesh.rotation.set(...rot);
    envScene.add(mesh);
  };

  // Overhead primary softbox
  addPanel(20, 14, 0xffffff, [0, 10, 2], [Math.PI / 2, 0, 0]);
  // High front specular strip (sculpts the liquid-red highlight ridge)
  addPanel(16, 4.5, 0xfff8eb, [0, 5.5, 11], [0.28, Math.PI, 0]);
  // Left crisp cool-white vertical softbox
  addPanel(7, 18, 0xe4f0ff, [-11, 1.5, 4], [0, Math.PI / 2.2, 0]);
  // Right warm champagne-gold vertical softbox
  addPanel(7, 18, 0xffe4b5, [11, 1.5, 4], [0, -Math.PI / 2.2, 0]);
  // Rear twin rim strips (so the 180° back side looks just as dramatic as the front!)
  addPanel(10, 18, 0xffffff, [-7, 2.5, -10.5], [0, 0.35, 0]);
  addPanel(10, 18, 0xffe0b2, [7, 2.5, -10.5], [0, -0.35, 0]);
  // Subtle crimson lower studio bounce
  addPanel(22, 22, 0x5c1824, [0, -9, 0], [-Math.PI / 2, 0, 0]);

  const envRT = pmrem.fromScene(envScene, 0.035);
  pmrem.dispose();
  return envRT.texture;
}

/* ---------- Helper: True Hollow Half-Shell Profile (Upper Gloss + Lower Knurl) ---------- */

function buildSplitShellHalf(isFront, mats) {
  const grp = new THREE.Group();
  // In Three.js LatheGeometry: x = r * sin(phi), z = r * cos(phi).
  // So phiStart = -PI/2, phiLength = PI faces +Z (front half-shell),
  // and phiStart = +PI/2, phiLength = PI faces -Z (rear half-shell) with ZERO rotation.y!
  const phiStart = isFront ? -Math.PI * 0.5 : Math.PI * 0.5;
  const phiLen = Math.PI;
  const segs = 44;

  // 1. Lower Diamond-Knurled Grip Half-Cylinder (y: -2.12 -> +0.20)
  const knurlOuterPts = [
    new THREE.Vector2(0.495, -2.12),
    new THREE.Vector2(0.518, -2.06),
    new THREE.Vector2(0.532, -1.00),
    new THREE.Vector2(0.546, 0.16),
    new THREE.Vector2(0.534, 0.21),
  ];
  const knurlOuter = new THREE.Mesh(
    new THREE.LatheGeometry(knurlOuterPts, segs, phiStart, phiLen),
    mats.redKnurl
  );
  grp.add(knurlOuter);

  // 2. Upper Sculpted Glossy Candy-Red Dome Half-Shell (y: +0.20 -> +1.96)
  const upperOuterPts = [
    new THREE.Vector2(0.534, 0.20),
    new THREE.Vector2(0.562, 0.44),
    new THREE.Vector2(0.584, 0.80),
    new THREE.Vector2(0.614, 1.24),
    new THREE.Vector2(0.598, 1.60),
    new THREE.Vector2(0.522, 1.84),
    new THREE.Vector2(0.365, 1.94),
    new THREE.Vector2(0.060, 1.96),
  ];
  const upperOuter = new THREE.Mesh(
    new THREE.LatheGeometry(upperOuterPts, segs, phiStart, phiLen),
    mats.redGloss
  );
  grp.add(upperOuter);

  // 3. Inner Hollow Red Cavity Lining (real wall thickness ~0.065)
  const innerPts = [
    new THREE.Vector2(0.435, -2.10),
    new THREE.Vector2(0.460, -1.00),
    new THREE.Vector2(0.474, 0.20),
    new THREE.Vector2(0.508, 0.80),
    new THREE.Vector2(0.532, 1.24),
    new THREE.Vector2(0.512, 1.58),
    new THREE.Vector2(0.430, 1.80),
    new THREE.Vector2(0.060, 1.89),
  ];
  const innerWall = new THREE.Mesh(
    new THREE.LatheGeometry(innerPts, segs, phiStart, phiLen),
    mats.redInner
  );
  grp.add(innerWall);

  // 4. Contoured Cut-Edge Wall Caps along the exact outer/inner Lathe profile at z = 0 (no boxy overhang!)
  const rimProfileOuter = [
    [0.495, -2.12], [0.518, -2.06], [0.532, -1.00], [0.546, 0.16],
    [0.562, 0.44], [0.584, 0.80], [0.614, 1.24], [0.598, 1.60], [0.522, 1.84], [0.365, 1.94],
  ];
  const rimProfileInner = [
    [0.435, -2.10], [0.460, -1.00], [0.474, 0.20],
    [0.508, 0.80], [0.532, 1.24], [0.512, 1.58], [0.430, 1.80], [0.310, 1.88],
  ];
  for (const sideX of [-1, 1]) {
    const wallShape = new THREE.Shape();
    wallShape.moveTo(sideX * rimProfileOuter[0][0], rimProfileOuter[0][1]);
    for (let i = 1; i < rimProfileOuter.length; i++) {
      wallShape.lineTo(sideX * rimProfileOuter[i][0], rimProfileOuter[i][1]);
    }
    for (let i = rimProfileInner.length - 1; i >= 0; i--) {
      wallShape.lineTo(sideX * rimProfileInner[i][0], rimProfileInner[i][1]);
    }
    wallShape.closePath();
    const wallMesh = new THREE.Mesh(new THREE.ShapeGeometry(wallShape), mats.redInner);
    wallMesh.position.z = isFront ? 0.002 : -0.002;
    grp.add(wallMesh);
  }

  // 5. Internal Structural Ribs & Cylindrical Screw Bosses tucked cleanly INSIDE the curved cavity
  const zSign = isFront ? 1 : -1;
  const ribSpecs = [
    [-1.48, 0.64], [-0.36, 0.68], [0.68, 0.72], [1.40, 0.68],
  ];
  for (const [ry, rw] of ribSpecs) {
    const rib = new THREE.Mesh(new THREE.BoxGeometry(rw, 0.05, 0.14), mats.redInner);
    rib.position.set(0, ry, zSign * 0.28);
    grp.add(rib);
  }
  const bossCoords = [
    [-0.31, 1.50], [0.31, 1.50],
    [-0.35, -0.08], [0.35, -0.08],
    [-0.29, -1.84], [0.29, -1.84],
  ];
  for (const [bx, by] of bossCoords) {
    const boss = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.068, 0.22, 16), mats.redInner);
    boss.rotation.x = Math.PI * 0.5;
    boss.position.set(bx, by, zSign * 0.16);
    grp.add(boss);
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.23, 12), mats.darkMetal);
    hole.rotation.x = Math.PI * 0.5;
    hole.position.set(bx, by, zSign * 0.155);
    grp.add(hole);
  }

  if (isFront) {
    // 6a. Sculpted Gold Power Switch Bezel + Embossed Power Button on Front Waist
    const bezelShape = new THREE.Shape();
    bezelShape.moveTo(-0.18, 0.34);
    bezelShape.lineTo(0.18, 0.34);
    bezelShape.lineTo(0.14, -0.30);
    bezelShape.quadraticCurveTo(0, -0.38, -0.14, -0.30);
    bezelShape.closePath();

    const bezelGeo = new THREE.ExtrudeGeometry(bezelShape, {
      depth: 0.09,
      bevelEnabled: true,
      bevelSize: 0.025,
      bevelThickness: 0.025,
      bevelSegments: 4,
    });
    bezelGeo.center();
    const bezel = new THREE.Mesh(bezelGeo, mats.goldBright);
    bezel.position.set(0, -0.08, 0.545);
    grp.add(bezel);

    const switchBtn = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.30, 0.06), mats.powerBtn);
    switchBtn.position.set(0, -0.14, 0.585);
    grp.add(switchBtn);

    const switchRidge = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.065, 0.075), mats.goldBrushed);
    switchRidge.position.set(0, 0.09, 0.595);
    grp.add(switchRidge);

    // Top front hex screw dimple
    const topDimple = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.04, 18), mats.steel);
    topDimple.rotation.x = Math.PI * 0.5 - 0.35;
    topDimple.position.set(0, 1.84, 0.44);
    grp.add(topDimple);
  } else {
    // 6b. Rear Ergonomic Glossy Contoured Back + Circular Brushed-Gold Rear Emblem
    const emblemRing = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.17, 0.06, 28), mats.goldBright);
    emblemRing.rotation.x = Math.PI * 0.5;
    emblemRing.position.set(0, -0.05, -0.545);
    grp.add(emblemRing);

    const emblemInner = new THREE.Mesh(new THREE.CylinderGeometry(0.115, 0.115, 0.07, 24), mats.goldBrushed);
    emblemInner.rotation.x = Math.PI * 0.5;
    emblemInner.position.set(0, -0.05, -0.548);
    grp.add(emblemInner);
  }

  return grp;
}

/* ---------- Helper: Real 3D Threaded Gold Bolt ---------- */

function buildGoldBolt(pointsRight, mats) {
  const grp = new THREE.Group();
  const dir = pointsRight ? 1 : -1;

  // Domed bolt head
  const head = new THREE.Mesh(new THREE.CylinderGeometry(0.115, 0.125, 0.075, 24), mats.goldBright);
  head.rotation.z = Math.PI * 0.5;
  head.position.set(-dir * 0.22, 0, 0);
  grp.add(head);

  const dome = new THREE.Mesh(new THREE.SphereGeometry(0.112, 20, 12, 0, Math.PI * 2, 0, Math.PI * 0.5), mats.goldBright);
  dome.rotation.z = dir * Math.PI * 0.5;
  dome.position.set(-dir * 0.25, 0, 0);
  grp.add(dome);

  // Phillips cross slot on bolt head
  const slot1 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.12, 0.025), mats.darkMetal);
  slot1.position.set(-dir * 0.31, 0, 0);
  grp.add(slot1);
  const slot2 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.025, 0.12), mats.darkMetal);
  slot2.position.set(-dir * 0.31, 0, 0);
  grp.add(slot2);

  // Cylindrical shaft + real 3D thread rings
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.058, 0.056, 0.44, 18), mats.goldBrushed);
  shaft.rotation.z = Math.PI * 0.5;
  shaft.position.set(dir * 0.02, 0, 0);
  grp.add(shaft);

  for (let i = 0; i < 8; i++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.062, 0.011, 8, 18), mats.goldBright);
    ring.rotation.y = Math.PI * 0.5;
    ring.position.set(dir * (-0.11 + i * 0.044), 0, 0);
    grp.add(ring);
  }
  return grp;
}

/* ---------- Helper: Real 3D Helical Steel Coil Spring ---------- */

function buildHelicalSpring(mats) {
  const pts = [];
  const turns = 6.5;
  const radius = 0.21;
  const height = 0.78;
  const samples = 130;
  for (let i = 0; i <= samples; i++) {
    const t = i / samples;
    const ang = t * turns * Math.PI * 2;
    const y = (t - 0.5) * height;
    pts.push(new THREE.Vector3(Math.cos(ang) * radius, y, Math.sin(ang) * radius));
  }
  const curve = new THREE.CatmullRomCurve3(pts);
  const geo = new THREE.TubeGeometry(curve, 140, 0.026, 10, false);
  return new THREE.Mesh(geo, mats.springSteel);
}

/* ---------- Helper: Central Spine (Blade + Taper Lever + Frame + Motor + PCB) ---------- */

function buildCentralChassis(mats) {
  const grp = new THREE.Group();

  // 1. Matte-black technical internal chassis spine
  const frameGeo = new THREE.BoxGeometry(0.84, 3.62, 0.42);
  const frame = new THREE.Mesh(frameGeo, mats.chassisBlack);
  frame.position.set(0, 0.02, -0.02);
  grp.add(frame);

  // Lower battery/USB neck tail
  const tailNeck = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.26, 0.40, 20), mats.chassisBlack);
  tailNeck.position.set(0, -1.94, 0);
  grp.add(tailNeck);

  // 4 Tiny brass mounting insert nuts on chassis front corners
  for (const [nx, ny] of [[-0.34, 1.48], [0.34, 1.48], [-0.34, 0.24], [0.34, 0.24]]) {
    const nut = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.06, 14), mats.goldBrushed);
    nut.rotation.x = Math.PI * 0.5;
    nut.position.set(nx, ny, 0.20);
    grp.add(nut);
  }

  // 2. High-Torque DC Motor (Brushed Steel Housing + Open Windows with Wound Copper Coils)
  const motorGrp = new THREE.Group();
  const motorCan = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.32, 0.64, 32), mats.motorSteel);
  motorCan.position.set(0, 0.88, 0.04);
  motorGrp.add(motorCan);

  const motorTopCap = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.31, 0.14, 28), mats.darkMetal);
  motorTopCap.position.set(0, 1.24, 0.04);
  motorGrp.add(motorTopCap);

  // Copper armature windings peeking above & inside motor
  for (const cx of [-0.14, 0.14]) {
    const coil = new THREE.Mesh(new THREE.CylinderGeometry(0.115, 0.115, 0.26, 20), mats.copper);
    coil.position.set(cx, 1.26, 0.08);
    motorGrp.add(coil);
  }

  // Drive shaft + eccentric cam
  const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.56, 18), mats.steel);
  shaft.position.set(0, 1.56, 0.04);
  motorGrp.add(shaft);
  const cam = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.12, 20), mats.darkMetal);
  cam.position.set(0, 1.76, 0.04);
  motorGrp.add(cam);

  // Rear secondary copper electromagnetic stator visible cleanly on the 180° back view!
  const rearCore = new THREE.Mesh(new THREE.BoxGeometry(0.32, 1.10, 0.16), mats.darkMetal);
  rearCore.position.set(0, -0.58, -0.24);
  motorGrp.add(rearCore);
  for (const sideX of [-0.22, 0.22]) {
    const rCoil = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.96, 20), mats.copper);
    rCoil.position.set(sideX, -0.58, -0.23);
    motorGrp.add(rCoil);
  }
  const rearStrap = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.28, 0.19), mats.chassisBlack);
  rearStrap.position.set(0, -0.58, -0.24);
  motorGrp.add(rearStrap);
  grp.add(motorGrp);

  // 3. Detailed Green SMD Electronic PCB on Front (+Z)
  const pcbGrp = new THREE.Group();
  const pcbBoard = new THREE.Mesh(new THREE.BoxGeometry(0.72, 1.66, 0.06), mats.pcb);
  pcbBoard.position.set(0, -0.68, 0.23);
  pcbGrp.add(pcbBoard);

  // Raised black QFN main controller IC
  const icMain = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.26, 0.05), mats.darkMetal);
  icMain.position.set(0.02, -0.34, 0.275);
  pcbGrp.add(icMain);

  // Silver electrolytic SMD capacitors
  for (const [cx, cy] of [[-0.22, -0.96], [0.20, -0.94], [-0.18, -0.58]]) {
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.09, 18), mats.steel);
    cap.rotation.x = Math.PI * 0.5;
    cap.position.set(cx, cy, 0.285);
    pcbGrp.add(cap);
  }

  // Tiny black MOSFETs / SMD resistors
  const smdCoords = [
    [-0.20, -0.12], [0.22, -0.14], [-0.22, -0.32], [0.24, -0.44],
    [0.02, -0.74], [-0.04, -1.12], [0.16, -1.16], [-0.22, -1.24],
  ];
  for (const [sx, sy] of smdCoords) {
    const chip = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.08, 0.04), mats.darkMetal);
    chip.position.set(sx, sy, 0.27);
    pcbGrp.add(chip);
  }

  // Metallic USB-C charging port at bottom of PCB
  const usbc = new THREE.Mesh(new THREE.BoxGeometry(0.20, 0.16, 0.09), mats.steel);
  usbc.position.set(0, -1.48, 0.25);
  pcbGrp.add(usbc);
  grp.add(pcbGrp);

  // 4. Precision Machined Gold Fade Blade Assembly (y: +1.92 -> +2.56)
  const bladeGrp = new THREE.Group();
  // Dark blade carrier block
  const carrier = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.28, 0.42), mats.chassisBlack);
  carrier.position.set(0, 1.98, 0.02);
  bladeGrp.add(carrier);

  // Main brushed-gold fixed fade blade backing plate (visible cleanly from BOTH front and 180° back!)
  const fixedPlate = new THREE.Mesh(new THREE.BoxGeometry(1.12, 0.42, 0.12), mats.goldBrushed);
  fixedPlate.position.set(0, 2.18, -0.14);
  fixedPlate.rotation.x = 0.24;
  bladeGrp.add(fixedPlate);

  // 2 silver phillips screws on the back of the gold fade blade (visible on 180° rear view!)
  for (const sx of [-0.30, 0.30]) {
    const bScrew = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.085, 0.05, 20), mats.steel);
    bScrew.rotation.x = Math.PI * 0.5 + 0.24;
    bScrew.position.set(sx, 2.12, -0.22);
    bladeGrp.add(bScrew);
  }

  // 25 Machined 3D Gold Cutting Teeth along top edge
  const teethCount = 25;
  const toothGeo = new THREE.BoxGeometry(0.026, 0.24, 0.09);
  for (let i = 0; i < teethCount; i++) {
    const tx = -0.52 + (i / (teethCount - 1)) * 1.04;
    const tooth = new THREE.Mesh(toothGeo, mats.goldBright);
    tooth.position.set(tx, 2.46, -0.07);
    tooth.rotation.x = 0.24;
    bladeGrp.add(tooth);
  }

  // Oscillating moving cutter blade (dark titanium/gold-tipped teeth in front)
  const cutterBar = new THREE.Mesh(new THREE.BoxGeometry(0.96, 0.16, 0.07), mats.darkMetal);
  cutterBar.position.set(0, 2.28, 0.01);
  cutterBar.rotation.x = 0.24;
  bladeGrp.add(cutterBar);
  for (let i = 0; i < 21; i++) {
    const tx = -0.46 + (i / 20) * 0.92;
    const ct = new THREE.Mesh(new THREE.BoxGeometry(0.022, 0.18, 0.05), mats.goldBrushed);
    ct.position.set(tx, 2.42, 0.03);
    ct.rotation.x = 0.24;
    bladeGrp.add(ct);
  }

  // Gold cheek wings flanking blade sides
  for (const sx of [-0.54, 0.54]) {
    const cheek = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.44, 0.32), mats.goldBright);
    cheek.position.set(sx, 2.14, 0.0);
    bladeGrp.add(cheek);
  }
  grp.add(bladeGrp);

  // 5. Sculpted Gold Side Taper Adjustment Lever (LEFT side of top chassis, -X)
  const leverGrp = new THREE.Group();
  const leverShape = new THREE.Shape();
  leverShape.moveTo(0.0, 0.16);
  leverShape.lineTo(-0.18, 0.12);
  leverShape.lineTo(-0.34, -0.45);
  leverShape.lineTo(-0.36, -0.96);
  leverShape.lineTo(-0.14, -0.98);
  leverShape.lineTo(-0.12, -0.48);
  leverShape.lineTo(0.05, -0.04);
  leverShape.closePath();

  const leverGeo = new THREE.ExtrudeGeometry(leverShape, {
    depth: 0.16,
    bevelEnabled: true,
    bevelSize: 0.025,
    bevelThickness: 0.025,
    bevelSegments: 4,
  });
  leverGeo.center();
  const leverMesh = new THREE.Mesh(leverGeo, mats.goldBright);
  leverGrp.add(leverMesh);

  const pivotPin = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.22, 18), mats.steel);
  pivotPin.rotation.z = Math.PI * 0.5;
  pivotPin.position.set(0.14, 0.44, 0);
  leverGrp.add(pivotPin);

  leverGrp.position.set(-0.62, 1.32, 0.02);
  grp.add(leverGrp);

  return grp;
}

/* ---------- Assemble Full 3D Vertical Clipper ---------- */

function buildClipper3D() {
  const assembly = new THREE.Group();

  const knurlBump = createDiamondKnurlBump();
  const copperBump = createCopperWireBump();
  const pcbTex = createPCBTexture();
  const battTex = createBatteryWrapTexture();
  const powerTex = createPowerIconTexture();

  const mats = {
    redGloss: new THREE.MeshPhysicalMaterial({
      color: 0xb60e20,
      metalness: 0.52,
      roughness: 0.18,
      clearcoat: 1.0,
      clearcoatRoughness: 0.08,
      side: THREE.DoubleSide,
    }),
    redInner: new THREE.MeshStandardMaterial({
      color: 0x730a18,
      metalness: 0.36,
      roughness: 0.42,
      side: THREE.DoubleSide,
    }),
    redKnurl: new THREE.MeshStandardMaterial({
      color: 0xa60c1d,
      metalness: 0.58,
      roughness: 0.30,
      bumpMap: knurlBump,
      bumpScale: 0.055,
      side: THREE.DoubleSide,
    }),
    goldBright: new THREE.MeshPhysicalMaterial({
      color: 0xf7d278,
      metalness: 0.90,
      roughness: 0.18,
      clearcoat: 0.35,
      clearcoatRoughness: 0.15,
    }),
    goldBrushed: new THREE.MeshStandardMaterial({
      color: 0xdab052,
      metalness: 0.86,
      roughness: 0.28,
    }),
    powerBtn: new THREE.MeshStandardMaterial({
      map: powerTex,
      metalness: 0.78,
      roughness: 0.26,
    }),
    chassisBlack: new THREE.MeshStandardMaterial({
      color: 0x161920,
      metalness: 0.24,
      roughness: 0.55,
    }),
    darkMetal: new THREE.MeshStandardMaterial({
      color: 0x222630,
      metalness: 0.78,
      roughness: 0.32,
    }),
    motorSteel: new THREE.MeshStandardMaterial({
      color: 0xd0d7e2,
      metalness: 0.92,
      roughness: 0.20,
    }),
    steel: new THREE.MeshStandardMaterial({
      color: 0xe0e6ef,
      metalness: 0.95,
      roughness: 0.16,
    }),
    springSteel: new THREE.MeshStandardMaterial({
      color: 0xe6ecf5,
      metalness: 0.96,
      roughness: 0.12,
    }),
    copper: new THREE.MeshStandardMaterial({
      color: 0xd86f32,
      metalness: 0.90,
      roughness: 0.24,
      bumpMap: copperBump,
      bumpScale: 0.035,
    }),
    pcb: new THREE.MeshStandardMaterial({
      map: pcbTex,
      metalness: 0.18,
      roughness: 0.36,
    }),
    battery: new THREE.MeshPhysicalMaterial({
      map: battTex,
      metalness: 0.14,
      roughness: 0.28,
      clearcoat: 0.45,
      clearcoatRoughness: 0.22,
    }),
  };

  // Register parts with exact sequential open windows & left/right exploded positions
  const parts = {};
  const addPart = (id, obj, home, exploded, win, extra = {}) => {
    obj.position.set(...home);
    assembly.add(obj);
    parts[id] = { id, obj, home, exploded, win, ...extra };
  };

  // 1. Upper/Front Glossy Red Split Shell -> glides LEFT (-X) FIRST
  const frontShell = buildSplitShellHalf(true, mats);
  addPart('ustki_qopqoq', frontShell, [0, 0, 0], [-2.18, 0, 0.22], [0.03, 0.14]);

  // 2. Lower/Rear Candy-Red Split Shell -> glides RIGHT (+X) SECOND
  const rearShell = buildSplitShellHalf(false, mats);
  addPart('ostki_qopqoq', rearShell, [0, 0, 0], [2.18, 0, -0.22], [0.08, 0.19]);

  // 3. STRICTLY ONLY 2 Gold Bolts at Top (1 top-LEFT, 1 top-RIGHT)
  const boltLeft = buildGoldBolt(true, mats);
  addPart('bolt_chap', boltLeft, [-0.46, 2.02, 0.08], [-2.08, 2.34, 0.18], [0.13, 0.23], {
    spinX: -Math.PI * 4,
    reveal: true,
  });

  const boltRight = buildGoldBolt(false, mats);
  addPart('bolt_ong', boltRight, [0.46, 2.02, -0.08], [2.08, 2.34, -0.18], [0.16, 0.26], {
    spinX: Math.PI * 4,
    reveal: true,
  });

  // 4. Gold Bottom Cylindrical End Cap -> drops smoothly DOWN
  const capGrp = new THREE.Group();
  const capPts = [
    new THREE.Vector2(0.0, -0.17),
    new THREE.Vector2(0.45, -0.17),
    new THREE.Vector2(0.515, -0.12),
    new THREE.Vector2(0.515, 0.14),
    new THREE.Vector2(0.46, 0.17),
    new THREE.Vector2(0.39, 0.17),
    new THREE.Vector2(0.39, -0.06),
    new THREE.Vector2(0.0, -0.06),
  ];
  capGrp.add(new THREE.Mesh(new THREE.LatheGeometry(capPts, 44), mats.goldBright));
  addPart('pastki_qopqoq', capGrp, [0, -2.26, 0], [0, -2.74, 0], [0.18, 0.28]);

  // 5. Blue Cylindrical 18650 Li-ion Battery -> glides INNER-RIGHT
  const battGrp = new THREE.Group();
  battGrp.add(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 1.46, 32), mats.battery));
  const bTop = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.13, 0.06, 20), mats.steel);
  bTop.position.set(0, 0.75, 0);
  battGrp.add(bTop);
  const bRing = new THREE.Mesh(new THREE.CylinderGeometry(0.242, 0.242, 0.04, 32), mats.steel);
  bRing.position.set(0, -0.73, 0);
  battGrp.add(bRing);
  addPart('batareya', battGrp, [0.06, -0.32, -0.04], [1.14, -0.26, -0.08], [0.21, 0.31], { reveal: true });

  // 6. Silver L-Bracket -> glides UPPER-INNER-RIGHT
  const brkGrp = new THREE.Group();
  const brkVert = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.68, 0.14), mats.motorSteel);
  brkVert.position.set(0.08, 0.08, 0);
  brkGrp.add(brkVert);
  const brkFoot = new THREE.Mesh(new THREE.BoxGeometry(0.34, 0.12, 0.14), mats.motorSteel);
  brkFoot.position.set(-0.02, -0.22, 0);
  brkGrp.add(brkFoot);
  for (const hy of [0.24, -0.04]) {
    const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.16, 12), mats.darkMetal);
    hole.rotation.x = Math.PI * 0.5;
    hole.position.set(0.08, hy, 0);
    brkGrp.add(hole);
  }
  addPart('kronshteyn', brkGrp, [0.12, 0.96, -0.02], [1.14, 0.98, -0.06], [0.24, 0.33], { reveal: true });

  // 7. Real 3D Helical Steel Coil Spring -> glides LOWER-INNER-RIGHT
  const springMesh = buildHelicalSpring(mats);
  addPart('prujina', springMesh, [0.08, -1.42, -0.04], [1.14, -1.52, -0.08], [0.26, 0.35], { reveal: true });

  // 8. Central Vertical Chassis (Gold Blade + Taper Lever + Motor + Green PCB) -> anchored CENTER
  const spine = buildCentralChassis(mats);
  addPart('markaz_shassi', spine, [0, 0, 0], [-0.10, 0, 0], [0.03, 0.25]);

  return { assembly, parts };
}

/* ---------- Sequential Disassembly -> Full 360° Smooth 3D Spin -> Reverse Reassembly ---------- */

function partSepProgress(p, win) {
  const t0 = win[0], t1 = win[1];
  if (p <= 0.35) return smoother((p - t0) / Math.max(1e-6, t1 - t0));
  if (p <= 0.67) return 1.0;
  const mirrorP = clamp(1.02 - p, 0, 0.35);
  return smoother((mirrorP - t0) / Math.max(1e-6, t1 - t0));
}

export function createVertikal3DEngine(canvas) {
  const renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    powerPreference: 'high-performance',
    preserveDrawingBuffer: true, // allows deterministic frame capture for 60fps MP4 rendering
  });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.22;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x090c12);
  scene.environment = buildStudioEnvironment(renderer);
  scene.environmentIntensity = 1.15;

  // Balanced MEDIUM viewing distance camera (fov 32° = clean commercial studio telephoto look, zero wide-angle distortion)
  const camera = new THREE.PerspectiveCamera(32, 16 / 9, 0.1, 100);
  camera.position.set(0, 0.08, 13.8);
  camera.lookAt(0, 0.02, 0);

  // Studio 3-point + crimson rim lighting
  scene.add(new THREE.HemisphereLight(0xf6f8ff, 0x261218, 0.55));

  const keyLight = new THREE.DirectionalLight(0xfff7ea, 2.35);
  keyLight.position.set(4.5, 6.5, 7.5);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xd9ecff, 1.35);
  fillLight.position.set(-6.5, 2.0, 5.0);
  scene.add(fillLight);

  const backRim = new THREE.DirectionalLight(0xffeedd, 1.75);
  backRim.position.set(0.5, 4.0, -8.5);
  scene.add(backRim);

  const crimsonRim = new THREE.PointLight(0xe5243b, 3.2, 18, 1.6);
  crimsonRim.position.set(-2.2, -1.6, -4.2);
  scene.add(crimsonRim);

  const { assembly, parts } = buildClipper3D();
  scene.add(assembly);

  let lastProgress = -1;
  let lastTheme = '';

  function setSize(cssW, cssH, dprOverride) {
    const w = Math.max(1, Math.round(cssW));
    const h = Math.max(1, Math.round(cssH));
    const dpr = dprOverride || Math.min(window.devicePixelRatio || 1, 2);
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);

    camera.aspect = w / h;
    // Balanced MEDIUM viewing distance on BOTH desktop (16:9) & portrait phone (9:16):
    // Clipper vertical height is ~5.2 units; spans ~55% of viewport height on desktop and ~46% on phone
    // while keeping full exploded left/right width (~5.6 units) cleanly inside phone width!
    const portrait = h > w * 1.05;
    if (portrait) {
      const fovRad = (camera.fov * Math.PI) / 180;
      const distForWidth = (6.6 / (2 * Math.tan(fovRad / 2))) / Math.max(0.42, camera.aspect);
      const distForHeight = 11.4 / (2 * Math.tan(fovRad / 2));
      camera.position.z = Math.max(distForHeight, distForWidth);
    } else {
      camera.position.z = 15.2;
    }
    camera.updateProjectionMatrix();
    lastProgress = -1;
  }

  function setTheme(theme) {
    if (theme === lastTheme) return;
    lastTheme = theme;
    scene.background = new THREE.Color(theme === 'fade' ? 0x0a0a0b : 0x090c12);
    lastProgress = -1;
  }

  function renderAt(p, force = false) {
    p = clamp(p, 0, 1);
    if (!force && Math.abs(p - lastProgress) < 1e-5) return;
    lastProgress = p;

    // 1. Sequential staggered disassembly (0->0.35), hold open during 360° (0.35->0.67), reverse reassembly (0.67->1.0)
    const keys = Object.keys(parts);
    for (let i = 0; i < keys.length; i++) {
      const pt = parts[keys[i]];
      const sep = partSepProgress(p, pt.win);

      pt.obj.position.set(
        lerp(pt.home[0], pt.exploded[0], sep),
        lerp(pt.home[1], pt.exploded[1], sep),
        lerp(pt.home[2], pt.exploded[2], sep)
      );

      if (pt.spinX) {
        pt.obj.rotation.x = pt.spinX * sep;
      }

      // Hide strictly internal parts & bolts when fully sealed inside the closed housing
      if (pt.reveal) {
        pt.obj.visible = sep > 0.015;
        const sc = smoothstep(0.015, 0.16, sep);
        pt.obj.scale.setScalar(0.65 + 0.35 * sc);
      }
    }

    // 2. Silky FULL 360° true-3D Y-axis turntable rotation (p = 0.35 -> 0.67)
    // Gentle ease-in/out with steady luxurious turntable speed through 90° -> 180° -> 270°
    const rawRot = p <= 0.35 ? 0 : p >= 0.67 ? 1 : clamp((p - 0.35) / 0.32);
    const rotT = 0.55 * smoother(rawRot) + 0.45 * smoothstep(0, 1, rawRot);
    assembly.rotation.y = rotT * Math.PI * 2;
    // Gentle studio elevation tilt during the 360° sweep (reveals 3D top blade teeth & hollow shells)
    assembly.rotation.x = Math.sin(rotT * Math.PI) * 0.10;
    assembly.rotation.z = 0;

    // Subtle 5% pull-back while fully exploded so the spread feels effortlessly balanced
    const openEnv = smoothstep(0.05, 0.30, p) * (1 - smoothstep(0.70, 0.95, p));
    assembly.scale.setScalar(1 - 0.05 * openEnv);

    renderer.render(scene, camera);
  }

  function dispose() {
    renderer.dispose();
  }

  return { setSize, setTheme, renderAt, dispose };
}

window.JaxaVertikal3D = { createVertikal3DEngine };
