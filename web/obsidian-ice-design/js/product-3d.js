/**
 * Jaxa Barber — True 360° 3D Product Viewer (Front & Back Inspection)
 * Renders genuine 3D Three.js models for every shop category:
 *  - shampun: matte pump bottle with metallic collar & full 360° front+back label
 *  - parfyum: dark architectural glass flacon with inner amber liquid + front & back plaques
 *  - styling: heavy matte pomade jar with brushed lid + 360° wraparound front+back label
 *  - saqal:   apothecary amber dropper bottle with pipette + 360° front+back label
 */
import * as THREE from '../vendor/three.module.min.js';

const USAGE_COPY = {
  shampun: {
    qq: 'Íǵal shashqa az muǵdarda jaǵıp, 1 minut massaj qılıń hám jıllı suw menen juwıń.',
    uz: 'Nam soçga oz miqdorda surtib, 1 daqiqa massaj qiling va iliq suv bilan yuving.',
    ru: 'Нанесите на влажные волосы, помассируйте 1 минуту и смойте тёплой водой.',
    en: 'Massage a small amount into wet hair for 60 seconds and rinse thoroughly.',
  },
  parfyum: {
    qq: 'Moyın hám bilek noqatlarına 15–20 sm aralıqtan 2–3 ret sebiń.',
    uz: 'Böyin va bilak nuqtalariga 15–20 sm masofadan 2–3 marta seping.',
    ru: 'Распылите 2–3 раза на точки пульса с расстояния 15–20 см.',
    en: 'Apply 2–3 sprays to pulse points on neck and wrists from 15 cm.',
  },
  styling: {
    qq: 'Noqat kóleminde alıp alaqanda jılıtıń hám qurǵaq shashqa forma beriń.',
    uz: 'Nöxatdek olib kaftda isiting va quruq soçga kerakli şakl bering.',
    ru: 'Разотрите небольшое количество в ладонях и нанесите на сухие волосы.',
    en: 'Warm a small scoop between palms and work through dry hair for matte hold.',
  },
  saqal: {
    qq: 'Pipetka menen 3–5 tamshı alıp taza saqal hám terige bir tegis jaǵıń.',
    uz: 'Pipetka bilan 3–5 tomçi olib toza soqol va teriga tekis surting.',
    ru: 'Нанесите 3–5 капель пипеткой на чистую бороду и кожу лица.',
    en: 'Work 3–5 drops through clean beard and skin daily for lasting softness.',
  },
};

const BACK_TITLES = {
  qq: { ing: 'QURAMÍ / FORMULA', use: 'QOLLANÍW', origin: 'NÓKIS · JAXA BARBER ATELIER' },
  uz: { ing: 'TARKIBI / FORMULA', use: 'QÖLLANIŞ', origin: 'NUKUS · JAXA BARBER ATELIER' },
  ru: { ing: 'СОСТАВ / ФОРМУЛА', use: 'ПРИМЕНЕНИЕ', origin: 'НУКУС · JAXA BARBER ATELIER' },
  en: { ing: 'FORMULA / NOTES', use: 'DIRECTIONS', origin: 'NUKUS · JAXA BARBER ATELIER' },
};

function wrapText(ctx, text, x, y, maxWidth, lineHeight, maxLines = 3) {
  const words = String(text || '').split(/\s+/);
  let line = '';
  let lineCount = 0;
  for (let n = 0; n < words.length; n++) {
    const test = line ? `${line} ${words[n]}` : words[n];
    if (ctx.measureText(test).width > maxWidth && line) {
      ctx.fillText(line, x, y + lineCount * lineHeight);
      line = words[n];
      lineCount++;
      if (lineCount >= maxLines - 1) break;
    } else {
      line = test;
    }
  }
  if (line && lineCount < maxLines) {
    ctx.fillText(line, x, y + lineCount * lineHeight);
  }
}

function drawBarcode(ctx, x, y, w, h, color) {
  ctx.fillStyle = color;
  let cx = x;
  const pattern = [2, 1, 3, 1, 1, 2, 1, 4, 1, 2, 1, 1, 3, 2, 1, 2, 1, 3, 1, 1, 2, 1, 2, 3, 1];
  for (let i = 0; i < pattern.length && cx < x + w; i++) {
    const bw = pattern[i] * (w / 46);
    if (i % 2 === 0) ctx.fillRect(cx, y, bw, h);
    cx += bw + 1.2;
  }
}

function createWrapLabelTexture(product, lang, accentHex) {
  const w = 1024;
  const h = 512;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');

  // Deep matte obsidian paper background
  ctx.fillStyle = '#0E131D';
  ctx.fillRect(0, 0, w, h);

  // Subtle top & bottom champagne accent lines
  ctx.fillStyle = accentHex;
  ctx.fillRect(0, 14, w, 3);
  ctx.fillRect(0, h - 17, w, 3);

  // FRONT HALF (centered at x = 256, faces +Z when cylinder rotated properly)
  const fx = 256;
  ctx.strokeStyle = 'rgba(222, 192, 143, 0.35)';
  ctx.lineWidth = 2;
  ctx.strokeRect(48, 42, 416, h - 84);

  ctx.fillStyle = accentHex;
  ctx.font = '700 18px sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('JAXA BARBER · NÓKIS', fx, 94);

  // Geometric monogram crest
  ctx.strokeStyle = accentHex;
  ctx.lineWidth = 2.5;
  ctx.beginPath();
  ctx.arc(fx, 148, 24, 0, Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = '#F1F5F9';
  ctx.font = '800 24px sans-serif';
  ctx.fillText('J', fx, 157);

  ctx.fillStyle = '#F1F5F9';
  ctx.font = '700 32px sans-serif';
  const name = product.name[lang] || product.name.qq;
  wrapText(ctx, name, fx, 224, 360, 38, 2);

  ctx.fillStyle = '#9BAAC0';
  ctx.font = '500 17px sans-serif';
  wrapText(ctx, product.notes[lang] || product.notes.qq, fx, 316, 340, 24, 2);

  // Volume pill
  ctx.fillStyle = 'rgba(103, 198, 248, 0.14)';
  ctx.fillRect(fx - 58, 386, 116, 36);
  ctx.strokeStyle = 'rgba(103, 198, 248, 0.45)';
  ctx.strokeRect(fx - 58, 386, 116, 36);
  ctx.fillStyle = '#7DD3FC';
  ctx.font = '700 18px sans-serif';
  ctx.fillText(product.volume, fx, 410);

  // BACK HALF (centered at x = 768 — real back side with formula, usage, barcode!)
  const bx = 592;
  const bw = 352;
  const copy = BACK_TITLES[lang] || BACK_TITLES.qq;
  const usage = (USAGE_COPY[product.category] || USAGE_COPY.shampun)[lang] || USAGE_COPY.shampun.qq;

  ctx.strokeStyle = 'rgba(125, 211, 252, 0.25)';
  ctx.lineWidth = 2;
  ctx.strokeRect(bx - 14, 42, bw + 28, h - 84);

  ctx.textAlign = 'left';
  ctx.fillStyle = accentHex;
  ctx.font = '700 15px sans-serif';
  ctx.fillText(copy.ing, bx + 8, 88);

  ctx.fillStyle = '#E2E8F0';
  ctx.font = '500 19px sans-serif';
  wrapText(ctx, product.notes[lang] || product.notes.qq, bx + 8, 120, bw - 16, 26, 2);

  ctx.fillStyle = '#7DD3FC';
  ctx.font = '700 15px sans-serif';
  ctx.fillText(copy.use, bx + 8, 192);

  ctx.fillStyle = '#B8C5D8';
  ctx.font = '400 17px sans-serif';
  wrapText(ctx, usage, bx + 8, 224, bw - 16, 25, 3);

  // Divider
  ctx.fillStyle = 'rgba(255,255,255,0.12)';
  ctx.fillRect(bx + 8, 326, bw - 16, 1.5);

  // Volume & Origin + Barcode
  ctx.fillStyle = '#9BAAC0';
  ctx.font = '600 14px sans-serif';
  ctx.fillText(copy.origin, bx + 8, 358);
  ctx.fillStyle = '#F1F5F9';
  ctx.font = '700 18px sans-serif';
  ctx.fillText(`e ${product.volume} · 12M`, bx + 8, 388);

  drawBarcode(ctx, bx + bw - 160, 344, 150, 56, '#E2E8F0');
  ctx.fillStyle = '#9BAAC0';
  ctx.font = '600 12px monospace';
  ctx.fillText('4 780126 094218', bx + bw - 154, 418);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function createPlaqueTexture(product, lang, isBack) {
  const w = 512;
  const h = 640;
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const ctx = c.getContext('2d');

  ctx.fillStyle = '#0D121B';
  ctx.fillRect(0, 0, w, h);
  ctx.strokeStyle = '#DEC08F';
  ctx.lineWidth = 6;
  ctx.strokeRect(18, 18, w - 36, h - 36);

  if (!isBack) {
    ctx.textAlign = 'center';
    ctx.fillStyle = '#DEC08F';
    ctx.font = '700 22px sans-serif';
    ctx.fillText('JAXA BARBER', w / 2, 92);

    ctx.fillStyle = 'rgba(222,192,143,0.4)';
    ctx.fillRect(w / 2 - 48, 114, 96, 2);

    ctx.fillStyle = '#F1F5F9';
    ctx.font = '800 40px sans-serif';
    wrapText(ctx, product.name[lang] || product.name.qq, w / 2, 232, 420, 48, 3);

    ctx.fillStyle = '#9BAAC0';
    ctx.font = '600 20px sans-serif';
    ctx.fillText('EAU DE PARFUM', w / 2, 390);

    ctx.fillStyle = '#7DD3FC';
    ctx.font = '700 24px sans-serif';
    ctx.fillText(product.volume, w / 2, 540);
  } else {
    const copy = BACK_TITLES[lang] || BACK_TITLES.qq;
    const usage = USAGE_COPY.parfyum[lang] || USAGE_COPY.parfyum.qq;
    ctx.textAlign = 'left';
    ctx.fillStyle = '#DEC08F';
    ctx.font = '700 18px sans-serif';
    ctx.fillText(copy.ing, 48, 96);

    ctx.fillStyle = '#E2E8F0';
    ctx.font = '500 24px sans-serif';
    wrapText(ctx, product.notes[lang] || product.notes.qq, 48, 138, 416, 32, 3);

    ctx.fillStyle = '#7DD3FC';
    ctx.font = '700 18px sans-serif';
    ctx.fillText(copy.use, 48, 256);

    ctx.fillStyle = '#B8C5D8';
    ctx.font = '400 22px sans-serif';
    wrapText(ctx, usage, 48, 296, 416, 30, 3);

    ctx.fillStyle = '#9BAAC0';
    ctx.font = '600 16px sans-serif';
    ctx.fillText(copy.origin, 48, 434);
    ctx.fillStyle = '#F1F5F9';
    ctx.font = '700 22px sans-serif';
    ctx.fillText(`${product.volume} · 80% VOL`, 48, 472);

    drawBarcode(ctx, 48, 504, 210, 68, '#E2E8F0');
    ctx.fillStyle = '#9BAAC0';
    ctx.font = '600 14px monospace';
    ctx.fillText('4 780126 098841', 56, 594);
  }

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

function createStudioEnv(renderer) {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const s = new THREE.Scene();
  s.background = new THREE.Color(0x0b1019);

  const panels = [
    { pos: [5, 5, 5], rot: [0, -Math.PI / 4, 0], size: [6, 6], color: 0xe6f6ff, k: 2.0 },
    { pos: [-5, 4, 3], rot: [0, Math.PI / 3, 0], size: [6, 5], color: 0xf4d8a8, k: 1.6 },
    { pos: [0, 7, 0], rot: [Math.PI / 2, 0, 0], size: [8, 8], color: 0xffffff, k: 1.2 },
    { pos: [0, 2, -6], rot: [0, 0, 0], size: [8, 5], color: 0x67c6f8, k: 1.3 },
  ];
  for (const p of panels) {
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(p.size[0], p.size[1]),
      new THREE.MeshBasicMaterial({
        color: new THREE.Color(p.color).multiplyScalar(p.k),
        side: THREE.DoubleSide,
      })
    );
    m.position.set(...p.pos);
    m.rotation.set(...p.rot);
    s.add(m);
  }
  const rt = pmrem.fromScene(s, 0.04);
  pmrem.dispose();
  return rt.texture;
}

function buildProductModel(product, lang) {
  const group = new THREE.Group();
  const isMint = product.id === 'mint-scalp-wash';
  const accentHex = isMint ? '#67C6F8' : '#DEC08F';

  const matteObsidian = new THREE.MeshStandardMaterial({
    color: isMint ? 0x13202d : 0x141821,
    roughness: 0.42,
    metalness: 0.12,
  });

  const brushedMetal = new THREE.MeshStandardMaterial({
    color: 0xd0dae6,
    roughness: 0.22,
    metalness: 0.92,
  });

  const champagneMetal = new THREE.MeshStandardMaterial({
    color: 0xdec08f,
    roughness: 0.24,
    metalness: 0.88,
  });

  const darkCapMat = new THREE.MeshStandardMaterial({
    color: 0x121620,
    roughness: 0.28,
    metalness: 0.55,
  });

  if (product.category === 'shampun') {
    // Sleek pump shampoo bottle
    const bodyPts = [
      new THREE.Vector2(0.0, -1.02),
      new THREE.Vector2(0.56, -1.02),
      new THREE.Vector2(0.58, -0.96),
      new THREE.Vector2(0.58, 0.52),
      new THREE.Vector2(0.54, 0.64),
      new THREE.Vector2(0.24, 0.72),
      new THREE.Vector2(0.22, 0.84),
      new THREE.Vector2(0.0, 0.84),
    ];
    const bottle = new THREE.Mesh(new THREE.LatheGeometry(bodyPts, 56), matteObsidian);
    group.add(bottle);

    // Metallic accent ring at shoulder (never overlapping label text) & neck collar
    const midBand = new THREE.Mesh(new THREE.CylinderGeometry(0.583, 0.583, 0.032, 56), brushedMetal);
    midBand.position.y = 0.44;
    group.add(midBand);

    const baseBand = new THREE.Mesh(new THREE.CylinderGeometry(0.583, 0.583, 0.028, 56), brushedMetal);
    baseBand.position.y = -0.88;
    group.add(baseBand);

    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.245, 0.255, 0.16, 40), brushedMetal);
    collar.position.y = 0.86;
    group.add(collar);

    const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.18, 28), brushedMetal);
    neck.position.y = 1.02;
    group.add(neck);

    const pumpHead = new THREE.Mesh(new THREE.CylinderGeometry(0.15, 0.15, 0.14, 32), brushedMetal);
    pumpHead.position.y = 1.15;
    group.add(pumpHead);

    // Curved spout pointing forward-left
    const spoutCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0.05, 1.16, 0.0),
      new THREE.Vector3(0.32, 1.16, 0.0),
      new THREE.Vector3(0.46, 1.11, 0.0),
    ]);
    const spout = new THREE.Mesh(new THREE.TubeGeometry(spoutCurve, 18, 0.036, 12, false), brushedMetal);
    group.add(spout);

    // 360° Front + Back wraparound label
    const labelTex = createWrapLabelTexture(product, lang, accentHex);
    const labelMesh = new THREE.Mesh(
      new THREE.CylinderGeometry(0.585, 0.585, 1.16, 56, 1, true),
      new THREE.MeshStandardMaterial({ map: labelTex, roughness: 0.45, metalness: 0.08 })
    );
    labelMesh.position.y = -0.22;
    labelMesh.rotation.y = -Math.PI / 2;
    group.add(labelMesh);
  } else if (product.category === 'parfyum') {
    // Architectural luxury perfume flacon (dark smoked glass + amber liquid + front & back plaques)
    const glassMat = new THREE.MeshPhysicalMaterial({
      color: 0x161d28,
      roughness: 0.08,
      metalness: 0.08,
      transmission: 0.48,
      thickness: 0.65,
      ior: 1.52,
      clearcoat: 1.0,
      clearcoatRoughness: 0.05,
    });

    const outerFlacon = new THREE.Mesh(new THREE.BoxGeometry(1.12, 1.48, 0.58), glassMat);
    outerFlacon.position.y = -0.18;
    group.add(outerFlacon);

    // Inner amber-gold fragrance liquid
    const liquidColor = product.id === 'velvet-oud-extrait' ? 0x8a531a : 0xb8863c;
    const liquid = new THREE.Mesh(
      new THREE.BoxGeometry(0.96, 1.14, 0.42),
      new THREE.MeshPhysicalMaterial({
        color: liquidColor,
        roughness: 0.14,
        metalness: 0.05,
        transparent: true,
        opacity: 0.88,
      })
    );
    liquid.position.y = -0.26;
    group.add(liquid);

    // Subtle internal atomizer dip tube
    const tube = new THREE.Mesh(
      new THREE.CylinderGeometry(0.015, 0.015, 1.22, 12),
      new THREE.MeshBasicMaterial({ color: 0xe2e8f0, transparent: true, opacity: 0.35 })
    );
    tube.position.set(0, -0.18, 0);
    group.add(tube);

    // Champagne metal collar & heavy weighted cap
    const neckCollar = new THREE.Mesh(new THREE.CylinderGeometry(0.20, 0.22, 0.16, 36), champagneMetal);
    neckCollar.position.y = 0.64;
    group.add(neckCollar);

    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.44, 8), darkCapMat);
    cap.position.y = 0.94;
    group.add(cap);

    const capTopRing = new THREE.Mesh(new THREE.CylinderGeometry(0.274, 0.274, 0.04, 8), champagneMetal);
    capTopRing.position.y = 1.14;
    group.add(capTopRing);

    // Front plaque (+Z) and Back plaque (-Z)
    const frontTex = createPlaqueTexture(product, lang, false);
    const frontPlaque = new THREE.Mesh(
      new THREE.PlaneGeometry(0.76, 0.96),
      new THREE.MeshStandardMaterial({ map: frontTex, roughness: 0.32, metalness: 0.16 })
    );
    frontPlaque.position.set(0, -0.18, 0.295);
    group.add(frontPlaque);

    const backTex = createPlaqueTexture(product, lang, true);
    const backPlaque = new THREE.Mesh(
      new THREE.PlaneGeometry(0.76, 0.96),
      new THREE.MeshStandardMaterial({ map: backTex, roughness: 0.36, metalness: 0.12 })
    );
    backPlaque.rotation.y = Math.PI;
    backPlaque.position.set(0, -0.18, -0.295);
    group.add(backPlaque);
  } else if (product.category === 'styling') {
    // Heavy Matte Clay Pomade Jar
    const jarBody = new THREE.Mesh(new THREE.CylinderGeometry(0.78, 0.74, 0.72, 56), matteObsidian);
    jarBody.position.y = -0.22;
    group.add(jarBody);

    const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.80, 0.80, 0.26, 56), darkCapMat);
    lid.position.y = 0.28;
    group.add(lid);

    const lidBevel = new THREE.Mesh(new THREE.TorusGeometry(0.79, 0.018, 12, 56), champagneMetal);
    lidBevel.rotation.x = Math.PI / 2;
    lidBevel.position.y = 0.155;
    group.add(lidBevel);

    // Top Lid Medallion
    const topCanvas = document.createElement('canvas');
    topCanvas.width = topCanvas.height = 512;
    const tCtx = topCanvas.getContext('2d');
    tCtx.fillStyle = '#111622';
    tCtx.fillRect(0, 0, 512, 512);
    tCtx.strokeStyle = '#DEC08F';
    tCtx.lineWidth = 8;
    tCtx.beginPath();
    tCtx.arc(256, 256, 224, 0, Math.PI * 2);
    tCtx.stroke();
    tCtx.fillStyle = '#DEC08F';
    tCtx.font = '700 28px sans-serif';
    tCtx.textAlign = 'center';
    tCtx.fillText('JAXA BARBER', 256, 196);
    tCtx.fillStyle = '#F1F5F9';
    tCtx.font = '800 44px sans-serif';
    tCtx.fillText('MATTE CLAY', 256, 268);
    tCtx.fillStyle = '#7DD3FC';
    tCtx.font = '600 24px sans-serif';
    tCtx.fillText(product.volume, 256, 332);
    const topTex = new THREE.CanvasTexture(topCanvas);
    topTex.colorSpace = THREE.SRGBColorSpace;

    const topDisc = new THREE.Mesh(
      new THREE.CircleGeometry(0.74, 48),
      new THREE.MeshStandardMaterial({ map: topTex, roughness: 0.34, metalness: 0.25 })
    );
    topDisc.rotation.x = -Math.PI / 2;
    topDisc.position.y = 0.415;
    group.add(topDisc);

    // 360° Front + Back wraparound side label
    const labelTex = createWrapLabelTexture(product, lang, accentHex);
    const sideLabel = new THREE.Mesh(
      new THREE.CylinderGeometry(0.784, 0.752, 0.56, 56, 1, true),
      new THREE.MeshStandardMaterial({ map: labelTex, roughness: 0.42, metalness: 0.1 })
    );
    sideLabel.position.y = -0.22;
    sideLabel.rotation.y = -Math.PI / 2;
    group.add(sideLabel);
  } else {
    // Beard Elixir Apothecary Dropper Bottle
    const pts = [
      new THREE.Vector2(0.0, -0.96),
      new THREE.Vector2(0.50, -0.96),
      new THREE.Vector2(0.52, -0.88),
      new THREE.Vector2(0.52, 0.24),
      new THREE.Vector2(0.46, 0.42),
      new THREE.Vector2(0.22, 0.56),
      new THREE.Vector2(0.22, 0.72),
      new THREE.Vector2(0.0, 0.72),
    ];
    const amberGlass = new THREE.MeshPhysicalMaterial({
      color: 0x3b2610,
      roughness: 0.12,
      metalness: 0.08,
      clearcoat: 1.0,
      clearcoatRoughness: 0.06,
    });
    const bottle = new THREE.Mesh(new THREE.LatheGeometry(pts, 48), amberGlass);
    group.add(bottle);

    // Dropper ribbed collar + champagne band + matte bulb
    const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.24, 36), darkCapMat);
    collar.position.y = 0.74;
    group.add(collar);

    const goldRing = new THREE.Mesh(new THREE.CylinderGeometry(0.255, 0.255, 0.04, 36), champagneMetal);
    goldRing.position.y = 0.64;
    group.add(goldRing);

    const bulb = new THREE.Mesh(new THREE.CapsuleGeometry(0.14, 0.24, 14, 24), matteObsidian);
    bulb.position.y = 1.04;
    group.add(bulb);

    // 360° Front + Back wraparound label
    const labelTex = createWrapLabelTexture(product, lang, accentHex);
    const label = new THREE.Mesh(
      new THREE.CylinderGeometry(0.526, 0.526, 0.96, 48, 1, true),
      new THREE.MeshStandardMaterial({ map: labelTex, roughness: 0.44, metalness: 0.08 })
    );
    label.position.y = -0.34;
    label.rotation.y = -Math.PI / 2;
    group.add(label);
  }

  return group;
}

function disposeObjectTree(obj) {
  obj.traverse((child) => {
    if (child.isMesh) {
      if (child.geometry) child.geometry.dispose();
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const m of mats) {
        if (!m) continue;
        for (const v of Object.values(m)) {
          if (v && v.isTexture) v.dispose();
        }
        m.dispose();
      }
    }
  });
}

export function createProduct3DViewer(stageEl) {
  if (!stageEl) return null;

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
  renderer.toneMappingExposure = 1.15;
  renderer.setClearColor(0x000000, 0);

  const canvas = renderer.domElement;
  canvas.className = 'product-3d-canvas';
  stageEl.innerHTML = '';
  stageEl.appendChild(canvas);

  const scene = new THREE.Scene();
  scene.environment = createStudioEnv(renderer);
  scene.environmentIntensity = 1.15;

  const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 40);
  camera.position.set(0, 0.14, 4.45);
  camera.lookAt(0, 0.04, 0);

  scene.add(new THREE.HemisphereLight(0xd9f0ff, 0x151b26, 0.8));
  const key = new THREE.DirectionalLight(0xffffff, 2.2);
  key.position.set(3, 4, 4);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0xdec08f, 1.8);
  rim.position.set(-3.5, 2.5, -3.5);
  scene.add(rim);

  const pivot = new THREE.Group();
  scene.add(pivot);

  let currentModel = null;
  let active = false;
  let autoSpin = false;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let targetYaw = 0;
  let currentYaw = 0;
  let targetPitch = 0.08;
  let currentPitch = 0.08;

  function resize() {
    const r = stageEl.getBoundingClientRect();
    const w = Math.max(200, Math.round(r.width));
    const h = Math.max(220, Math.round(r.height));
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  }

  // Drag rotation
  stageEl.addEventListener('pointerdown', (e) => {
    autoSpin = false;
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    stageEl.classList.add('is-dragging');
    try {
      stageEl.setPointerCapture(e.pointerId);
    } catch {
      /* noop */
    }
  });

  stageEl.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    const dx = e.clientX - lastX;
    const dy = e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    targetYaw += dx * 0.014;
    targetPitch = THREE.MathUtils.clamp(targetPitch + dy * 0.009, -0.55, 0.55);
  });

  function stopDrag() {
    dragging = false;
    stageEl.classList.remove('is-dragging');
  }
  stageEl.addEventListener('pointerup', stopDrag);
  stageEl.addEventListener('pointercancel', stopDrag);

  let prev = performance.now();
  function animate(now) {
    if (!active) return;
    const dt = Math.min(0.05, (now - prev) / 1000);
    prev = now;

    if (autoSpin && !dragging) {
      targetYaw += dt * 0.85;
    }
    const k = 1 - Math.exp(-12 * dt);
    currentYaw = THREE.MathUtils.lerp(currentYaw, targetYaw, k);
    currentPitch = THREE.MathUtils.lerp(currentPitch, targetPitch, k);
    pivot.rotation.y = currentYaw;
    pivot.rotation.x = currentPitch;
    renderer.render(scene, camera);
  }

  renderer.setAnimationLoop(animate);

  return {
    showProduct(product, lang) {
      if (currentModel) {
        pivot.remove(currentModel);
        disposeObjectTree(currentModel);
      }
      currentModel = buildProductModel(product, lang);
      pivot.add(currentModel);
      targetYaw = 0;
      currentYaw = 0;
      targetPitch = 0.08;
      currentPitch = 0.08;
      autoSpin = false;
      active = true;
      prev = performance.now();
      requestAnimationFrame(() => {
        resize();
        renderer.render(scene, camera);
      });
    },
    setAngle(mode) {
      if (mode === 'auto') {
        autoSpin = true;
      } else if (mode === 'back') {
        autoSpin = false;
        targetYaw = Math.PI;
        targetPitch = 0.06;
      } else {
        autoSpin = false;
        targetYaw = 0;
        targetPitch = 0.08;
      }
    },
    hide() {
      active = false;
      autoSpin = false;
    },
    resize,
  };
}
