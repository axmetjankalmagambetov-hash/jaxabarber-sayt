/**
 * Jaxa Barber — Photorealistic Floating 3D Vintage Emerald & Chrome Barber Chair (Three.js PBR)
 *  - True 3D vertex-displaced Chesterfield diamond-tufted dark emerald leather (real puff + dimples + pebble grain)
 *  - High-contrast Studio Cyclorama PMREM reflection map for authentic mirror chrome & brushed brass
 *  - Cast S-curved polished chrome armrests, mounting flanges, bolts, recline lever & side pump pedal
 *  - Vintage beveled X-lattice footrest, tufted-trimmed calf pad, grooved footplate & rubber feet
 *  - Brushed spun-brass domed hydraulic base with matte rubber floor ring & soft studio contact shadow
 *  - Floats seamlessly with zero frame/box and zero text overlays; slowly auto-rotates + smooth 360° drag.
 */
import * as THREE from '../vendor/three.module.min.js';

/**
 * High-contrast procedural Studio Softbox Equirectangular Environment
 * Real mirror chrome looks photorealistic ONLY with stark dark bands next to crisp studio light ribbons.
 */
function createPhotorealStudioEnv(renderer) {
  const w = 512;
  const h = 256;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');

  // Deep studio room vertical gradient (dark obsidian floor -> subtle slate horizon -> rich dark ceiling)
  const bg = ctx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0.0, '#141923');
  bg.addColorStop(0.32, '#0c1018');
  bg.addColorStop(0.49, '#1f2633');
  bg.addColorStop(0.51, '#06080d');
  bg.addColorStop(0.75, '#090d14');
  bg.addColorStop(1.0, '#04060a');
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Subtle horizon studio sweep reflection band
  const horizon = ctx.createLinearGradient(0, h * 0.44, 0, h * 0.54);
  horizon.addColorStop(0, 'rgba(130, 165, 200, 0)');
  horizon.addColorStop(0.45, 'rgba(195, 220, 245, 0.38)');
  horizon.addColorStop(0.55, 'rgba(10, 14, 22, 0.75)');
  horizon.addColorStop(1, 'rgba(10, 14, 22, 0)');
  ctx.fillStyle = horizon;
  ctx.fillRect(0, h * 0.44, w, h * 0.12);

  // Helper to paint feathered studio softbox strip
  function softbox(x, y, bw, bh, innerCol, outerCol) {
    const cx = x + bw / 2;
    const cy = y + bh / 2;
    const grad = ctx.createRadialGradient(cx, cy, Math.min(bw, bh) * 0.12, cx, cy, Math.max(bw, bh) * 0.65);
    grad.addColorStop(0.0, innerCol);
    grad.addColorStop(0.55, outerCol);
    grad.addColorStop(1.0, 'rgba(0,0,0,0)');
    ctx.fillStyle = grad;
    ctx.fillRect(x - bw * 0.35, y - bh * 0.35, bw * 1.7, bh * 1.7);

    // Crisp specular core inside softbox
    ctx.fillStyle = innerCol;
    ctx.fillRect(x, y, bw, bh);
  }

  // Primary key overhead studio softbox (cool-neutral crisp daylight)
  softbox(65, 21, 115, 48, '#ffffff', 'rgba(225, 240, 255, 0.65)');
  // Right vertical strip softbox (creates iconic vertical chrome gleam down armrests & column)
  softbox(222, 55, 37, 105, '#f4f9ff', 'rgba(180, 222, 255, 0.45)');
  // Warm champagne-gold fill softbox on opposite side (brings brass base & emerald leather alive)
  softbox(360, 64, 65, 84, '#fff1d6', 'rgba(222, 192, 143, 0.45)');
  // Rear crisp rim light strip
  softbox(455, 36, 33, 75, '#d8f0ff', 'rgba(103, 198, 248, 0.45)');
  // Top overhead halo strip
  softbox(270, 9, 140, 26, '#ffffff', 'rgba(255, 255, 255, 0.5)');

  const envTex = new THREE.CanvasTexture(c);
  envTex.mapping = THREE.EquirectangularReflectionMapping;
  envTex.colorSpace = THREE.SRGBColorSpace;

  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();
  const rt = pmrem.fromEquirectangular(envTex);
  envTex.dispose();
  pmrem.dispose();
  return rt.texture;
}

/**
 * Analytical Chesterfield diamond heightfield [0..1] in UV space
 * Used for BOTH 3D vertex displacement AND matching albedo/roughness/AO maps!
 */
function chesterfieldHeight(u, v, freq = 3.2) {
  // Rotate UV 45° into diamond lattice coordinates
  const du = (u + v) * freq;
  const dv = (u - v) * freq;
  const fu = du - Math.floor(du) - 0.5;
  const fv = dv - Math.floor(dv) - 0.5;

  // Distance from diamond center (pillow peak at 0, crease lines at ±0.5)
  const edgeDist = Math.max(Math.abs(fu), Math.abs(fv)) * 2.0; // 0 at peak, 1 at crease
  const pillow = Math.pow(Math.max(0, 1 - Math.pow(edgeDist, 2.35)), 0.85);

  // Distance to nearest corner (button dimple vertex)
  const cornerDx = 0.5 - Math.abs(fu);
  const cornerDy = 0.5 - Math.abs(fv);
  const cornerDist = Math.hypot(cornerDx, cornerDy);
  const dimple = Math.exp(-cornerDist * cornerDist * 42.0);

  return Math.max(0, pillow - dimple * 0.72);
}

/**
 * Generate high-res 1024px Emerald Oil-Tanned Leather maps (Color, Roughness, Pebble Bump)
 */
function createPhotorealLeatherMaps() {
  const size = 256;
  const colC = document.createElement('canvas');
  const roughC = document.createElement('canvas');
  const bumpC = document.createElement('canvas');
  colC.width = colC.height = size;
  roughC.width = roughC.height = size;
  bumpC.width = bumpC.height = size;

  const cCtx = colC.getContext('2d');
  const rCtx = roughC.getContext('2d');
  const bCtx = bumpC.getContext('2d');

  const cImg = cCtx.createImageData(size, size);
  const rImg = rCtx.createImageData(size, size);
  const bImg = bCtx.createImageData(size, size);

  // Deterministic pseudo-noise for fine organic pebble leather grain
  function hash(x, y) {
    const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
    return n - Math.floor(n);
  }

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const h = chesterfieldHeight(u, v, 3.0);

      // Fine leather pebble grain (multi-frequency)
      const g1 = hash(Math.floor(x * 0.65), Math.floor(y * 0.65));
      const g2 = hash(Math.floor(x * 1.4), Math.floor(y * 1.4));
      const grain = (g1 * 0.65 + g2 * 0.35) - 0.5;

      // Rich antique British racing / heritage emerald leather shading:
      // Warm slightly brighter emerald on worn pillow crowns, deep forest-black inside button creases
      const crown = Math.pow(h, 0.9);
      const r = Math.min(255, Math.max(0, Math.round(9 + crown * 28 + grain * 8)));
      const g = Math.min(255, Math.max(0, Math.round(22 + crown * 56 + grain * 12)));
      const b = Math.min(255, Math.max(0, Math.round(14 + crown * 32 + grain * 8)));

      // Varying leather roughness: smoother/glossier on stretched pillow peaks (0.28), matte in folds (0.76)
      const roughVal = Math.min(255, Math.max(0, Math.round((0.74 - crown * 0.42 + grain * 0.08) * 255)));

      // Combined tufting crease + fine leather pebble height
      const bumpVal = Math.min(255, Math.max(0, Math.round((h * 0.82 + 0.1 + grain * 0.14) * 255)));

      const idx = (y * size + x) * 4;
      cImg.data[idx] = r;
      cImg.data[idx + 1] = g;
      cImg.data[idx + 2] = b;
      cImg.data[idx + 3] = 255;

      rImg.data[idx] = rImg.data[idx + 1] = rImg.data[idx + 2] = roughVal;
      rImg.data[idx + 3] = 255;

      bImg.data[idx] = bImg.data[idx + 1] = bImg.data[idx + 2] = bumpVal;
      bImg.data[idx + 3] = 255;
    }
  }

  cCtx.putImageData(cImg, 0, 0);
  rCtx.putImageData(rImg, 0, 0);
  bCtx.putImageData(bImg, 0, 0);

  const colorTex = new THREE.CanvasTexture(colC);
  colorTex.colorSpace = THREE.SRGBColorSpace;
  colorTex.wrapS = colorTex.wrapT = THREE.RepeatWrapping;
  colorTex.anisotropy = 8;

  const roughTex = new THREE.CanvasTexture(roughC);
  roughTex.wrapS = roughTex.wrapT = THREE.RepeatWrapping;
  roughTex.anisotropy = 8;

  const bumpTex = new THREE.CanvasTexture(bumpC);
  bumpTex.wrapS = bumpTex.wrapT = THREE.RepeatWrapping;
  bumpTex.anisotropy = 8;

  return { colorTex, roughTex, bumpTex };
}

/**
 * Smooth oil-tanned emerald leather with fine grain (for armrests, piping, calf pad)
 */
function createSmoothLeatherMaps() {
  const size = 256;
  const c = document.createElement('canvas');
  const b = document.createElement('canvas');
  c.width = c.height = size;
  b.width = b.height = size;
  const cCtx = c.getContext('2d');
  const bCtx = b.getContext('2d');

  cCtx.fillStyle = '#183c26';
  cCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = '#808080';
  bCtx.fillRect(0, 0, size, size);

  for (let i = 0; i < 6000; i++) {
    const x = Math.random() * size;
    const y = Math.random() * size;
    cCtx.fillStyle = Math.random() > 0.5 ? 'rgba(42, 92, 60, 0.16)' : 'rgba(6, 18, 10, 0.18)';
    cCtx.fillRect(x, y, 2, 2);
    const v = 105 + Math.floor(Math.random() * 50);
    bCtx.fillStyle = `rgb(${v},${v},${v})`;
    bCtx.fillRect(x, y, 2, 2);
  }

  const colorTex = new THREE.CanvasTexture(c);
  colorTex.colorSpace = THREE.SRGBColorSpace;
  colorTex.wrapS = colorTex.wrapT = THREE.RepeatWrapping;

  const bumpTex = new THREE.CanvasTexture(b);
  bumpTex.wrapS = bumpTex.wrapT = THREE.RepeatWrapping;

  return { colorTex, bumpTex };
}

/**
 * Radial brushed brass texture for the spun gold hydraulic base
 */
function createBrushedBrassRoughness() {
  const size = 256;
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#383838';
  ctx.fillRect(0, 0, size, size);
  for (let y = 0; y < size; y++) {
    const v = 42 + Math.floor(Math.sin(y * 1.7) * 10 + Math.random() * 14);
    ctx.fillStyle = `rgb(${v},${v},${v})`;
    ctx.fillRect(0, y, size, 1);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 6);
  return tex;
}

function roundedBox(w, h, d, r = 0.035, segs = 4) {
  const shape = new THREE.Shape();
  const x = -w / 2 + r;
  const y = -h / 2 + r;
  const rw = w - r * 2;
  const rh = h - r * 2;
  shape.moveTo(x, y - r);
  shape.lineTo(x + rw, y - r);
  shape.quadraticCurveTo(x + rw + r, y - r, x + rw + r, y);
  shape.lineTo(x + rw + r, y + rh);
  shape.quadraticCurveTo(x + rw + r, y + rh + r, x + rw, y + rh + r);
  shape.lineTo(x, y + rh + r);
  shape.quadraticCurveTo(x - r, y + rh + r, x - r, y + rh);
  shape.lineTo(x - r, y);
  shape.quadraticCurveTo(x - r, y - r, x, y - r);

  const depth = Math.max(0.008, d - r * 2);
  const geom = new THREE.ExtrudeGeometry(shape, {
    depth,
    bevelEnabled: true,
    bevelThickness: r,
    bevelSize: r,
    bevelSegments: segs,
    curveSegments: segs * 2,
  });
  geom.center();
  return geom;
}

function buildPhotorealBarberChair() {
  const root = new THREE.Group();
  const { colorTex, roughTex, bumpTex } = createPhotorealLeatherMaps();
  const smoothMaps = createSmoothLeatherMaps();
  const brassRoughTex = createBrushedBrassRoughness();

  // Photorealistic Materials
  const tuftedLeatherMat = new THREE.MeshPhysicalMaterial({
    map: colorTex,
    roughnessMap: roughTex,
    roughness: 1.0,
    bumpMap: bumpTex,
    bumpScale: 0.016,
    metalness: 0.02,
    sheen: 0.55,
    sheenColor: new THREE.Color(0x3a7a52),
    sheenRoughness: 0.45,
    clearcoat: 0.22,
    clearcoatRoughness: 0.36,
  });

  const smoothLeatherMat = new THREE.MeshPhysicalMaterial({
    map: smoothMaps.colorTex,
    bumpMap: smoothMaps.bumpTex,
    bumpScale: 0.008,
    roughness: 0.36,
    metalness: 0.03,
    sheen: 0.45,
    sheenColor: new THREE.Color(0x3b7852),
    sheenRoughness: 0.46,
    clearcoat: 0.18,
    clearcoatRoughness: 0.38,
  });

  const buttonLeatherMat = new THREE.MeshPhysicalMaterial({
    color: 0x153521,
    roughness: 0.26,
    metalness: 0.04,
    clearcoat: 0.36,
    clearcoatRoughness: 0.28,
  });

  const mirrorChromeMat = new THREE.MeshPhysicalMaterial({
    color: 0xf4f8fc,
    metalness: 1.0,
    roughness: 0.075,
    clearcoat: 0.4,
    clearcoatRoughness: 0.06,
  });

  const castChromeMat = new THREE.MeshPhysicalMaterial({
    color: 0xe6edf4,
    metalness: 0.96,
    roughness: 0.14,
  });

  const spunBrassMat = new THREE.MeshPhysicalMaterial({
    color: 0xd8b062,
    metalness: 0.94,
    roughnessMap: brassRoughTex,
    roughness: 0.78,
    clearcoat: 0.32,
    clearcoatRoughness: 0.16,
  });

  const darkCastIronMat = new THREE.MeshStandardMaterial({
    color: 0x141820,
    metalness: 0.72,
    roughness: 0.46,
  });

  const rubberMat = new THREE.MeshStandardMaterial({
    color: 0x0b0e12,
    metalness: 0.04,
    roughness: 0.9,
  });

  // 1. SPUN BRUSHED-BRASS DOMED HYDRAULIC BASE + RUBBER FLOOR GASKET
  const basePts = [
    new THREE.Vector2(0.0, 0.014),
    new THREE.Vector2(0.615, 0.014),
    new THREE.Vector2(0.61, 0.044),
    new THREE.Vector2(0.54, 0.078),
    new THREE.Vector2(0.41, 0.118),
    new THREE.Vector2(0.27, 0.152),
    new THREE.Vector2(0.225, 0.176),
    new THREE.Vector2(0.21, 0.205),
    new THREE.Vector2(0.165, 0.222),
    new THREE.Vector2(0.0, 0.222),
  ];
  const brassBase = new THREE.Mesh(new THREE.LatheGeometry(basePts, 72), spunBrassMat);
  root.add(brassBase);

  // Machined chrome collar ring between brass dome & hydraulic cylinder
  const baseCollar = new THREE.Mesh(new THREE.TorusGeometry(0.185, 0.018, 16, 56), mirrorChromeMat);
  baseCollar.rotation.x = Math.PI / 2;
  baseCollar.position.y = 0.215;
  root.add(baseCollar);

  // Heavy matte black floor gasket
  const rubberRim = new THREE.Mesh(new THREE.TorusGeometry(0.628, 0.025, 16, 72), rubberMat);
  rubberRim.rotation.x = Math.PI / 2;
  rubberRim.position.y = 0.022;
  root.add(rubberRim);

  // 2. POLISHED CHROME HYDRAULIC PUMP COLUMN & SIDE FOOT PEDAL
  const lowerCol = new THREE.Mesh(new THREE.CylinderGeometry(0.152, 0.164, 0.39, 56), mirrorChromeMat);
  lowerCol.position.y = 0.41;
  root.add(lowerCol);

  const pistonSeal = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 0.024, 48), darkCastIronMat);
  pistonSeal.position.y = 0.605;
  root.add(pistonSeal);

  const upperPiston = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.21, 44), mirrorChromeMat);
  upperPiston.position.y = 0.70;
  root.add(upperPiston);

  // Side Hydraulic Pump Pedal Loop
  const pedalCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.14, 0.46, -0.05),
    new THREE.Vector3(-0.42, 0.44, -0.06),
    new THREE.Vector3(-0.49, 0.44, 0.02),
    new THREE.Vector3(-0.42, 0.44, 0.10),
    new THREE.Vector3(-0.14, 0.46, 0.08),
  ]);
  const pedalLoop = new THREE.Mesh(new THREE.TubeGeometry(pedalCurve, 36, 0.014, 14, false), mirrorChromeMat);
  root.add(pedalLoop);

  // 3. UPPER SEAT CHASSIS — ROUND CHROME SKIRT + 3D VERTEX-TUFTED EMERALD SEAT
  const upper = new THREE.Group();
  upper.position.set(0, 0.79, 0.02);
  root.add(upper);

  // Stepped mirror-chrome seat skirt
  const skirtPts = [
    new THREE.Vector2(0.0, -0.02),
    new THREE.Vector2(0.43, -0.02),
    new THREE.Vector2(0.555, 0.008),
    new THREE.Vector2(0.582, 0.032),
    new THREE.Vector2(0.582, 0.148),
    new THREE.Vector2(0.598, 0.162),
    new THREE.Vector2(0.592, 0.184),
    new THREE.Vector2(0.552, 0.184),
    new THREE.Vector2(0.552, 0.15),
    new THREE.Vector2(0.0, 0.15),
  ];
  const chromeSkirt = new THREE.Mesh(new THREE.LatheGeometry(skirtPts, 72), mirrorChromeMat);
  upper.add(chromeSkirt);

  // Plump Round Seat Side Band (smooth stitched emerald leather skirt)
  const seatSidePts = [
    new THREE.Vector2(0.545, 0.155),
    new THREE.Vector2(0.568, 0.215),
    new THREE.Vector2(0.556, 0.292),
    new THREE.Vector2(0.528, 0.322),
  ];
  const seatSide = new THREE.Mesh(new THREE.LatheGeometry(seatSidePts, 72), smoothLeatherMat);
  upper.add(seatSide);

  // High-resolution 3D Vertex-Displaced Chesterfield Seat Top Cushion
  const seatTopGeo = new THREE.SphereGeometry(0.535, 56, 32, 0, Math.PI * 2, 0, Math.PI * 0.48);
  seatTopGeo.scale(1.0, 0.125, 1.0);
  const stPos = seatTopGeo.attributes.position;
  const stUv = seatTopGeo.attributes.uv;
  for (let i = 0; i < stPos.count; i++) {
    const px = stPos.getX(i);
    const py = stPos.getY(i);
    const pz = stPos.getZ(i);
    const u = px * 0.92 + 0.5;
    const v = pz * 0.92 + 0.5;
    stUv.setXY(i, u, v);
    const radialFade = Math.max(0, 1 - Math.pow(Math.hypot(px, pz) / 0.535, 4));
    const tuft = chesterfieldHeight(u, v, 3.0);
    stPos.setY(i, py + tuft * 0.036 * radialFade);
  }
  seatTopGeo.computeVertexNormals();
  const seatTop = new THREE.Mesh(seatTopGeo, tuftedLeatherMat);
  seatTop.position.y = 0.304;
  upper.add(seatTop);

  // Stitched emerald piping cord circling seat perimeter
  const seatPiping = new THREE.Mesh(new THREE.TorusGeometry(0.534, 0.015, 14, 72), smoothLeatherMat);
  seatPiping.rotation.x = Math.PI / 2;
  seatPiping.position.y = 0.318;
  upper.add(seatPiping);

  // Recessed leather tuft buttons on seat top
  const seatBtnCoords = [
    [0, 0],
    [0.24, 0], [-0.24, 0], [0, 0.24], [0, -0.24],
    [0.22, 0.22], [-0.22, 0.22], [0.22, -0.22], [-0.22, -0.22],
  ];
  for (const [bx, bz] of seatBtnCoords) {
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.018, 14, 12), buttonLeatherMat);
    btn.scale.set(1, 0.52, 1);
    const rNorm = Math.hypot(bx, bz) / 0.535;
    const baseH = Math.sqrt(Math.max(0.01, 1 - rNorm * rNorm)) * 0.066;
    btn.position.set(bx, 0.308 + baseH, bz);
    upper.add(btn);
  }

  // 4. ICONIC ROUND 3D VERTEX-TUFTED EMERALD BACKREST + POLISHED CHROME HALO
  const backGroup = new THREE.Group();
  backGroup.position.set(0, 0.89, -0.44);
  backGroup.rotation.x = -0.15;
  upper.add(backGroup);

  // Thick polished chrome outer halo ring
  const backRim = new THREE.Mesh(new THREE.TorusGeometry(0.47, 0.044, 22, 72), mirrorChromeMat);
  backRim.scale.set(1.02, 1.07, 1.15);
  backRim.position.z = -0.018;
  backGroup.add(backRim);

  // Rear satin-polished chrome dome shell (clean unbroken mirror dome from 180° back)
  const rearDome = new THREE.Mesh(
    new THREE.SphereGeometry(0.472, 48, 28, 0, Math.PI * 2, 0, Math.PI * 0.5),
    castChromeMat
  );
  rearDome.rotation.x = -Math.PI / 2;
  rearDome.scale.set(1.01, 0.30, 1.06);
  rearDome.position.z = -0.022;
  backGroup.add(rearDome);

  // High-resolution 3D Vertex-Displaced Chesterfield Backrest Cushion
  const backCushionGeo = new THREE.SphereGeometry(0.456, 64, 42, 0, Math.PI * 2, 0, Math.PI * 0.52);
  backCushionGeo.rotateX(Math.PI / 2);
  backCushionGeo.scale(1.0, 1.05, 0.30);
  const bPos = backCushionGeo.attributes.position;
  const bUv = backCushionGeo.attributes.uv;
  for (let i = 0; i < bPos.count; i++) {
    const px = bPos.getX(i);
    const py = bPos.getY(i);
    const pz = bPos.getZ(i);
    const u = px * 1.08 + 0.5;
    const v = py * 1.04 + 0.5;
    bUv.setXY(i, u, v);
    const rFade = Math.max(0, 1 - Math.pow(Math.hypot(px, py / 1.05) / 0.456, 3.6));
    const tuft = chesterfieldHeight(u, v, 3.0);
    bPos.setZ(i, pz + tuft * 0.048 * rFade);
  }
  backCushionGeo.computeVertexNormals();
  const backCushion = new THREE.Mesh(backCushionGeo, tuftedLeatherMat);
  backGroup.add(backCushion);

  // Stitched leather perimeter piping bead
  const backPiping = new THREE.Mesh(new THREE.TorusGeometry(0.446, 0.015, 14, 72), smoothLeatherMat);
  backPiping.scale.set(1.0, 1.05, 1.0);
  backPiping.position.z = 0.022;
  backGroup.add(backPiping);

  // Physical recessed emerald leather tuft buttons aligned with the 3D dimples
  const backBtnCoords = [
    [0, 0.02],
    [0, 0.28], [0, -0.24],
    [0.23, 0.15], [-0.23, 0.15],
    [0.23, -0.11], [-0.23, -0.11],
    [0.14, 0.02], [-0.14, 0.02],
  ];
  for (const [bx, by] of backBtnCoords) {
    const r2 = bx * bx + (by / 1.05) * (by / 1.05);
    const bz = Math.max(0.045, Math.sqrt(Math.max(0.01, 0.456 * 0.456 - r2)) * 0.30);
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.019, 14, 12), buttonLeatherMat);
    btn.scale.set(1, 1, 0.52);
    btn.position.set(bx, by, bz - 0.004);
    backGroup.add(btn);
  }

  // Twin curved cast-chrome backrest support arms + mounting flanges
  for (const side of [-1, 1]) {
    const spineCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(side * 0.45, 0.12, -0.34),
      new THREE.Vector3(side * 0.505, 0.39, -0.44),
      new THREE.Vector3(side * 0.475, 0.72, -0.46),
    ]);
    const spine = new THREE.Mesh(new THREE.TubeGeometry(spineCurve, 28, 0.025, 14, false), mirrorChromeMat);
    upper.add(spine);
  }

  // 5. SCULPTED CAST-CHROME S-CURVED ARMRESTS + PADDED EMERALD ARM PADS + RECLINE LEVER
  for (const side of [-1, 1]) {
    const topArmCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(side * 0.48, 0.62, -0.42),
      new THREE.Vector3(side * 0.55, 0.635, -0.10),
      new THREE.Vector3(side * 0.54, 0.615, 0.28),
      new THREE.Vector3(side * 0.52, 0.595, 0.42),
    ]);
    const topArm = new THREE.Mesh(new THREE.TubeGeometry(topArmCurve, 32, 0.028, 16, false), mirrorChromeMat);
    upper.add(topArm);

    // Classic S-curved cast vertical support
    const frontSCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(side * 0.52, 0.595, 0.38),
      new THREE.Vector3(side * 0.54, 0.44, 0.35),
      new THREE.Vector3(side * 0.57, 0.26, 0.44),
      new THREE.Vector3(side * 0.50, 0.08, 0.48),
      new THREE.Vector3(side * 0.40, -0.02, 0.52),
    ]);
    const frontS = new THREE.Mesh(new THREE.TubeGeometry(frontSCurve, 36, 0.027, 16, false), mirrorChromeMat);
    upper.add(frontS);

    const rearBrace = new THREE.CatmullRomCurve3([
      new THREE.Vector3(side * 0.52, 0.60, -0.26),
      new THREE.Vector3(side * 0.54, 0.42, -0.34),
      new THREE.Vector3(side * 0.56, 0.16, -0.22),
    ]);
    const rearArm = new THREE.Mesh(new THREE.TubeGeometry(rearBrace, 28, 0.023, 14, false), castChromeMat);
    upper.add(rearArm);

    // Slim oil-tanned emerald padded arm pad with chrome base plate
    const padBase = new THREE.Mesh(roundedBox(0.11, 0.016, 0.64, 0.006, 2), castChromeMat);
    padBase.position.set(side * 0.545, 0.632, 0.04);
    padBase.rotation.x = 0.03;
    upper.add(padBase);

    const armPad = new THREE.Mesh(roundedBox(0.118, 0.05, 0.66, 0.022, 4), smoothLeatherMat);
    armPad.position.set(side * 0.545, 0.656, 0.04);
    armPad.rotation.x = 0.03;
    upper.add(armPad);

    // Machined chrome pivot caps
    const boltPositions = [
      [side * 0.57, 0.26, 0.44],
      [side * 0.555, 0.42, -0.34],
    ];
    for (const [rx, ry, rz] of boltPositions) {
      const boss = new THREE.Mesh(new THREE.CylinderGeometry(0.026, 0.028, 0.026, 18), mirrorChromeMat);
      boss.rotation.z = Math.PI / 2;
      boss.position.set(rx, ry, rz);
      upper.add(boss);
    }
  }

  // Polished Chrome Recline Lever with sculpted tapered handle
  const leverCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.56, 0.06, 0.04),
    new THREE.Vector3(-0.62, 0.06, 0.12),
    new THREE.Vector3(-0.63, 0.24, 0.18),
    new THREE.Vector3(-0.63, 0.44, 0.20),
  ]);
  const leverRod = new THREE.Mesh(new THREE.TubeGeometry(leverCurve, 28, 0.014, 14, false), mirrorChromeMat);
  upper.add(leverRod);

  const leverHandle = new THREE.Mesh(new THREE.CylinderGeometry(0.024, 0.017, 0.115, 22), mirrorChromeMat);
  leverHandle.position.set(-0.63, 0.465, 0.20);
  upper.add(leverHandle);

  // 6. VINTAGE DECORATIVE X-LATTICE CHROME FOOTREST + CALF PAD + RIBBED FOOTPLATE
  const footGroup = new THREE.Group();
  footGroup.position.set(0, -0.02, 0.52);
  footGroup.rotation.x = -0.14;
  upper.add(footGroup);

  for (const side of [-1, 1]) {
    const sideRail = new THREE.Mesh(roundedBox(0.052, 0.72, 0.046, 0.016, 3), mirrorChromeMat);
    sideRail.position.set(side * 0.36, -0.34, 0.0);
    footGroup.add(sideRail);
  }

  const barYs = [-0.01, -0.12, -0.52, -0.64];
  for (const by of barYs) {
    const bar = new THREE.Mesh(roundedBox(0.74, 0.032, 0.036, 0.01, 2), mirrorChromeMat);
    bar.position.set(0, by, 0);
    footGroup.add(bar);
  }

  // Beveled X-lattice filigree bands
  const latticeBands = [-0.065, -0.58];
  for (const bandY of latticeBands) {
    for (let i = -3; i <= 3; i++) {
      const lx = i * 0.095;
      const diag1 = new THREE.Mesh(roundedBox(0.018, 0.116, 0.024, 0.004, 2), castChromeMat);
      diag1.position.set(lx, bandY, 0);
      diag1.rotation.z = 0.72;
      footGroup.add(diag1);

      const diag2 = new THREE.Mesh(roundedBox(0.018, 0.116, 0.024, 0.004, 2), castChromeMat);
      diag2.position.set(lx, bandY, 0);
      diag2.rotation.z = -0.72;
      footGroup.add(diag2);
    }
  }

  // Padded Emerald Calf Rest + chrome trim surround
  const calfFrame = new THREE.Mesh(roundedBox(0.585, 0.362, 0.032, 0.016, 3), castChromeMat);
  calfFrame.position.set(0, -0.32, -0.016);
  footGroup.add(calfFrame);

  const calfPad = new THREE.Mesh(roundedBox(0.555, 0.335, 0.072, 0.028, 4), smoothLeatherMat);
  calfPad.position.set(0, -0.32, 0.016);
  footGroup.add(calfPad);

  // Flip-Up Ribbed Cast-Chrome Footplate
  const plateGroup = new THREE.Group();
  plateGroup.position.set(0, -0.66, 0.02);
  plateGroup.rotation.x = 0.14;
  footGroup.add(plateGroup);

  const footPlate = new THREE.Mesh(roundedBox(0.70, 0.038, 0.34, 0.014, 3), mirrorChromeMat);
  footPlate.position.set(0, 0, 0.17);
  plateGroup.add(footPlate);

  for (let i = -6; i <= 6; i++) {
    const rib = new THREE.Mesh(new THREE.BoxGeometry(0.018, 0.011, 0.25), i % 2 === 0 ? castChromeMat : darkCastIronMat);
    rib.position.set(i * 0.048, 0.022, 0.17);
    plateGroup.add(rib);
  }

  for (const side of [-1, 1]) {
    const peg = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.016, 0.15, 16), mirrorChromeMat);
    peg.position.set(side * 0.25, -0.085, 0.27);
    plateGroup.add(peg);

    const rubberFoot = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.034, 0.026, 20), rubberMat);
    rubberFoot.position.set(side * 0.25, -0.165, 0.27);
    plateGroup.add(rubberFoot);
  }

  root.position.y = -0.92;
  return root;
}

export function initHeroChair3D(container) {
  if (!container) return null;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      antialias: true,
      alpha: true,
      powerPreference: 'high-performance',
    });
  } catch {
    return null;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  renderer.setClearColor(0x000000, 0);

  const canvas = renderer.domElement;
  canvas.className = 'hero-chair-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  container.innerHTML = '';
  container.appendChild(canvas);

  const scene = new THREE.Scene();
  scene.environment = createPhotorealStudioEnv(renderer);
  scene.environmentIntensity = 1.25;

  const camera = new THREE.PerspectiveCamera(33, 1, 0.1, 50);
  camera.position.set(0, 0.36, 4.78);
  camera.lookAt(0, -0.01, 0);

  // Photoreal Studio 3-Point Rig (Daylight Key + Warm Brass Rim + Subtle Cool Back Fill)
  scene.add(new THREE.HemisphereLight(0xf2f7ff, 0x0e131b, 0.65));

  const keyLight = new THREE.DirectionalLight(0xfffaf2, 2.35);
  keyLight.position.set(3.5, 5.2, 4.4);
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0xdec08f, 1.85);
  rimLight.position.set(-4.4, 2.6, -3.2);
  scene.add(rimLight);

  const coolEdge = new THREE.DirectionalLight(0x88d4fc, 1.15);
  coolEdge.position.set(3.2, 1.8, -4.0);
  scene.add(coolEdge);

  const pivot = new THREE.Group();
  const chair = buildPhotorealBarberChair();
  pivot.add(chair);
  pivot.rotation.y = 0.56;
  pivot.rotation.x = 0.05;
  scene.add(pivot);

  // Soft natural floating studio contact shadow (no hard circle line)
  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = shadowCanvas.height = 256;
  const sCtx = shadowCanvas.getContext('2d');
  const sGrad = sCtx.createRadialGradient(128, 128, 8, 128, 128, 124);
  sGrad.addColorStop(0.0, 'rgba(0, 0, 0, 0.72)');
  sGrad.addColorStop(0.45, 'rgba(0, 0, 0, 0.34)');
  sGrad.addColorStop(0.78, 'rgba(0, 0, 0, 0.08)');
  sGrad.addColorStop(1.0, 'rgba(0, 0, 0, 0)');
  sCtx.fillStyle = sGrad;
  sCtx.fillRect(0, 0, 256, 256);
  const shadowTex = new THREE.CanvasTexture(shadowCanvas);
  const shadowPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(2.65, 2.65),
    new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false })
  );
  shadowPlane.rotation.x = -Math.PI / 2;
  shadowPlane.position.y = -0.925;
  scene.add(shadowPlane);

  // Interaction State (silky slow auto-rotation + smooth 360° inertial drag)
  let targetYaw = 0.56;
  let currentYaw = 0.56;
  let targetPitch = 0.05;
  let currentPitch = 0.05;
  let velYaw = 0;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let lastInteractTime = 0;
  let reducedMotion = Boolean(
    window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  );
  let inView = true;

  function resize() {
    const rect = container.getBoundingClientRect();
    const w = Math.max(220, Math.round(rect.width));
    const h = Math.max(240, Math.round(rect.height));
    camera.aspect = w / h;
    camera.position.z = w < 380 ? 5.15 : 4.72;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  }

  resize();
  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(resize) : null;
  if (ro) ro.observe(container);
  window.addEventListener('resize', resize);

  const io =
    typeof IntersectionObserver !== 'undefined'
      ? new IntersectionObserver(
          (entries) => {
            inView = entries[0] ? entries[0].isIntersecting : true;
          },
          { threshold: 0.01 }
        )
      : null;
  if (io) io.observe(container);

  container.addEventListener('pointerdown', (e) => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    velYaw = 0;
    lastInteractTime = performance.now();
    container.classList.add('is-dragging');
    try {
      container.setPointerCapture(e.pointerId);
    } catch {
      /* noop */
    }
  });

  container.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    const deltaYaw = dx * 0.011;
    targetYaw += deltaYaw;
    velYaw = deltaYaw;
    targetPitch = THREE.MathUtils.clamp(targetPitch + dy * 0.0055, -0.22, 0.34);
    lastInteractTime = performance.now();
  });

  function endDrag() {
    if (!dragging) return;
    dragging = false;
    container.classList.remove('is-dragging');
    lastInteractTime = performance.now();
  }

  container.addEventListener('pointerup', endDrag);
  container.addEventListener('pointercancel', endDrag);

  let prevTime = performance.now();
  function animate(now) {
    const dt = Math.min(0.05, (now - prevTime) / 1000);
    prevTime = now;

    if (!inView) return;

    if (!dragging) {
      if (Math.abs(velYaw) > 0.0002) {
        targetYaw += velYaw;
        velYaw *= Math.pow(0.04, dt);
      }
      if (!reducedMotion && now - lastInteractTime > 1200) {
        targetYaw += dt * 0.28;
        targetPitch = THREE.MathUtils.lerp(targetPitch, 0.05, dt * 0.8);
      }
    }

    const smooth = 1 - Math.exp(-10 * dt);
    currentYaw = THREE.MathUtils.lerp(currentYaw, targetYaw, smooth);
    currentPitch = THREE.MathUtils.lerp(currentPitch, targetPitch, smooth);

    pivot.rotation.y = currentYaw;
    pivot.rotation.x = currentPitch;
    if (!reducedMotion) {
      pivot.position.y = Math.sin(now * 0.0013) * 0.026;
    }

    renderer.render(scene, camera);
  }

  renderer.setAnimationLoop(animate);

  return {
    setReducedMotion(val) {
      reducedMotion = Boolean(val);
    },
    resetView() {
      targetYaw = 0.56;
      targetPitch = 0.05;
      velYaw = 0;
    },
    dispose() {
      renderer.setAnimationLoop(null);
      if (ro) ro.disconnect();
      if (io) io.disconnect();
      window.removeEventListener('resize', resize);
      renderer.dispose();
    },
  };
}
