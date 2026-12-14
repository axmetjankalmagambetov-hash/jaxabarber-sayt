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
  // A real 3D photo studio (dark room + glowing softboxes) baked into a PMREM map:
  // chrome and leather then reflect believable, curved light panels instead of a flat painted strip.
  const room = new THREE.Scene();
  const box = new THREE.Mesh(
    new THREE.BoxGeometry(12, 7, 12),
    new THREE.MeshBasicMaterial({ color: 0x0d1016, side: THREE.BackSide })
  );
  box.position.y = 2.5;
  room.add(box);

  const floor = new THREE.Mesh(
    new THREE.PlaneGeometry(12, 12),
    new THREE.MeshBasicMaterial({ color: 0x15181e })
  );
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.95;
  room.add(floor);

  function panel(w, h, intensity, color, pos, lookAt = [0, 0, 0]) {
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity), side: THREE.DoubleSide })
    );
    m.position.set(...pos);
    m.lookAt(...lookAt);
    room.add(m);
  }

  // Big overhead key softbox, two tall strip lights and a warm fill: the classic product-shot rig.
  panel(4.2, 2.4, 6.0, 0xffffff, [0.6, 5.2, 1.6]);
  panel(1.1, 4.6, 9.0, 0xf2f7ff, [4.6, 1.6, 2.2]);
  panel(1.1, 4.6, 6.0, 0xeaf4ff, [-4.8, 1.4, -1.4]);
  panel(1.0, 4.0, 4.0, 0xffffff, [-1.2, 1.4, 5.6]);
  panel(2.2, 2.6, 2.4, 0xffe6c2, [-3.6, 1.0, 3.8]);
  panel(5.0, 0.35, 3.0, 0xffffff, [0, 2.6, -5.8]);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const rt = pmrem.fromScene(room, 0.02);
  pmrem.dispose();
  room.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) o.material.dispose();
  });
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
  const size = 512;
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

  // Smooth, tileable value noise (bilinear) instead of blocky hash: real leather grain is soft and organic.
  function hash(x, y) {
    const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
    return n - Math.floor(n);
  }
  function vnoise(x, y, period) {
    const xi = Math.floor(x);
    const yi = Math.floor(y);
    const fx = x - xi;
    const fy = y - yi;
    const sx = fx * fx * (3 - 2 * fx);
    const sy = fy * fy * (3 - 2 * fy);
    const w = (a) => ((a % period) + period) % period;
    const a = hash(w(xi), w(yi));
    const b = hash(w(xi + 1), w(yi));
    const c = hash(w(xi), w(yi + 1));
    const d = hash(w(xi + 1), w(yi + 1));
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy;
  }

  for (let y = 0; y < size; y++) {
    const v = y / size;
    for (let x = 0; x < size; x++) {
      const u = x / size;
      const h = chesterfieldHeight(u, v, 3.0);

      // Pebble grain (fine) + hide mottling (large, gentle colour variation like real dyed leather)
      const fine = vnoise(u * 96, v * 96, 96) * 0.6 + vnoise(u * 192, v * 192, 192) * 0.4 - 0.5;
      const mottle = vnoise(u * 6, v * 6, 6) - 0.5;

      // Deep bottle-green; crowns catch a little light, creases go almost black
      const crown = Math.pow(h, 0.9);
      const tone = 1 + mottle * 0.22 + fine * 0.1;
      const r = Math.min(255, Math.max(0, Math.round((10 + crown * 20) * tone)));
      const g = Math.min(255, Math.max(0, Math.round((30 + crown * 46) * tone)));
      const b = Math.min(255, Math.max(0, Math.round((20 + crown * 26) * tone)));

      // Stretched crowns are glossier, folds and grain valleys are matte
      const roughVal = Math.min(255, Math.max(0, Math.round((0.62 - crown * 0.26 + fine * 0.22) * 255)));

      // Tufting relief + pebble grain height
      const bumpVal = Math.min(255, Math.max(0, Math.round((h * 0.78 + 0.1 + fine * 0.2) * 255)));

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
    bumpScale: 0.024,
    metalness: 0.0,
    sheen: 0.3,
    sheenColor: new THREE.Color(0x2f6145),
    sheenRoughness: 0.6,
    clearcoat: 0.12,
    clearcoatRoughness: 0.5,
  });

  const smoothLeatherMat = new THREE.MeshPhysicalMaterial({
    map: smoothMaps.colorTex,
    bumpMap: smoothMaps.bumpTex,
    bumpScale: 0.01,
    roughness: 0.5,
    metalness: 0.0,
    sheen: 0.3,
    sheenColor: new THREE.Color(0x2f6145),
    sheenRoughness: 0.6,
    clearcoat: 0.1,
    clearcoatRoughness: 0.5,
  });

  const buttonLeatherMat = new THREE.MeshPhysicalMaterial({
    color: 0x153521,
    roughness: 0.26,
    metalness: 0.04,
    clearcoat: 0.36,
    clearcoatRoughness: 0.28,
  });

  const mirrorChromeMat = new THREE.MeshPhysicalMaterial({
    color: 0xffffff,
    metalness: 1.0,
    roughness: 0.045,
  });

  const castChromeMat = new THREE.MeshPhysicalMaterial({
    color: 0xf2f4f6,
    metalness: 1.0,
    roughness: 0.16,
  });

  const spunBrassMat = new THREE.MeshPhysicalMaterial({
    color: 0xc99a4b,
    metalness: 1.0,
    roughnessMap: brassRoughTex,
    roughness: 0.9,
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

  const isPhone = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  // Phones: 1.5x pixels is visually the same on a small screen and keeps the frame rate steady.
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isPhone ? 1.5 : 2));
  // Neutral tone mapping keeps the leather green true instead of ACES' washed, yellowish look.
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 1.18;
  // Real soft shadows: the chair shades itself (seat under the arms, column under the seat).
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.setClearColor(0x000000, 0);

  const canvas = renderer.domElement;
  canvas.className = 'hero-chair-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  container.innerHTML = '';
  container.appendChild(canvas);

  const scene = new THREE.Scene();
  scene.environment = createPhotorealStudioEnv(renderer);
  scene.environmentIntensity = 1.0;

  const camera = new THREE.PerspectiveCamera(33, 1, 0.1, 50);
  camera.position.set(0, 0.36, 4.78);
  camera.lookAt(0, -0.01, 0);

  // Photoreal Studio 3-Point Rig (Daylight Key + Warm Brass Rim + Subtle Cool Back Fill)
  scene.add(new THREE.HemisphereLight(0xf2f7ff, 0x0e131b, 0.65));

  const keyLight = new THREE.DirectionalLight(0xfffaf2, 2.1);
  keyLight.position.set(2.6, 5.4, 3.2);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(isPhone ? 1024 : 2048, isPhone ? 1024 : 2048);
  keyLight.shadow.camera.left = -1.4;
  keyLight.shadow.camera.right = 1.4;
  keyLight.shadow.camera.top = 1.4;
  keyLight.shadow.camera.bottom = -1.4;
  keyLight.shadow.camera.near = 2;
  keyLight.shadow.camera.far = 12;
  keyLight.shadow.bias = -0.0004;
  keyLight.shadow.normalBias = 0.02;
  keyLight.shadow.radius = 4;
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
  chair.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true;
      o.receiveShadow = true;
    }
  });

  // Invisible floor that only shows the chair's real cast shadow
  const shadowCatcher = new THREE.Mesh(
    new THREE.PlaneGeometry(6, 6),
    new THREE.ShadowMaterial({ opacity: 0.42 })
  );
  shadowCatcher.rotation.x = -Math.PI / 2;
  shadowCatcher.position.y = -0.93;
  shadowCatcher.receiveShadow = true;
  scene.add(shadowCatcher);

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

  // Interaction: a slow spin that never stops; a finger turns it freely, and on release it
  // glides (inertia) back into the same slow spin. Nothing waits for a timer, so it never looks frozen.
  const AUTO_SPEED = 0.32; // rad/s
  let yaw = 0.56;
  let yawSpeed = AUTO_SPEED;
  const REST_PITCH = 0.05;
  let pitch = REST_PITCH;
  let pitchTarget = REST_PITCH;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let lastMoveTime = 0;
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
    lastMoveTime = performance.now();
    container.classList.add('is-dragging');
    try {
      container.setPointerCapture(e.pointerId);
    } catch {
      /* noop */
    }
  });

  container.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const now = performance.now();
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastY = e.clientY;
    // Pulling down tips the chair towards you, pulling up tips it back (limited, springs back on release)
    pitchTarget = THREE.MathUtils.clamp(pitchTarget + dy * 0.006, -0.3, 0.55);
    const dt = Math.max(8, now - lastMoveTime) / 1000;
    lastX = e.clientX;
    lastMoveTime = now;
    const deltaYaw = dx * 0.012;
    yaw += deltaYaw;
    // Remember the finger's speed so the chair keeps spinning that way after release
    yawSpeed = THREE.MathUtils.clamp(deltaYaw / dt, -9, 9);
  });

  function endDrag() {
    if (!dragging) return;
    dragging = false;
    container.classList.remove('is-dragging');
    pitchTarget = REST_PITCH;
    // A tap or a held finger leaves no speed: just continue the slow spin
    if (performance.now() - lastMoveTime > 120) yawSpeed = AUTO_SPEED;
  }

  container.addEventListener('pointerup', endDrag);
  container.addEventListener('pointercancel', endDrag);
  container.addEventListener('pointerleave', endDrag);

  let prevTime = performance.now();
  function animate(now) {
    const dt = Math.min(0.05, (now - prevTime) / 1000);
    prevTime = now;

    if (!inView) return;

    if (!dragging) {
      // Ease the flick speed back to the slow spin (about 1.5 s)
      const target = reducedMotion ? 0 : AUTO_SPEED;
      yawSpeed += (target - yawSpeed) * (1 - Math.exp(-2.2 * dt));
      yaw += yawSpeed * dt;
    }

    // Soft follow while dragging, gentle spring back to rest after release
    pitch += (pitchTarget - pitch) * (1 - Math.exp((dragging ? -14 : -4) * dt));
    pivot.rotation.y = yaw;
    pivot.rotation.x = pitch;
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
      yaw = 0.56;
      yawSpeed = AUTO_SPEED;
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
