/* Jaxa Barber — 3-Mode Non-360 Scroll-Harmonized 3D Clipper Engine ("Portlash v7")
   Live instant switcher between 3 world-class scroll-harmonized 3D choreographies:
     1) "sway"    — S-Yo'lak 3D Parallaks (weaves into the open column opposite alternating cards,
                    +-34 deg pendulum bank, never flips upside-down!)
     2) "macro"   — 3D Macro Kamera Fokus (cinema zoom & pan: Blade -> Motor/PCB -> Battery/Grip -> Full)
     3) "cascade" — Vertikal Lift Kaskad (1:1 vertical downward stretch & stack along scroll direction)
   Includes smooth damped scroll-velocity 3D bank inertia, precision cutting-blade micro-stroke,
   3D holographic laser docking beams, and 1.75x+ supersampled HD 1x rendering.
*/
(function () {
  "use strict";

  var canvas = document.getElementById("clipper-canvas");
  if (!canvas) return;
  var ctx = canvas.getContext("2d", { alpha: false });

  var html = document.documentElement;
  var hudState = document.getElementById("hud-state");
  var hudDots = [].slice.call(document.querySelectorAll("[data-jump-sec]"));
  var fpsBox = document.getElementById("fps-badge");

  var reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var isTouch = window.matchMedia && window.matchMedia("(pointer: coarse)").matches;

  var MODE_TRACKS = {
    sway: {
      x: [345, -265, 245, -245, 265, 330],
      y: [14, -8, 12, -12, 10, 14],
      s: [0.40, 0.36, 0.34, 0.34, 0.37, 0.40],
      rz: [90, 54, 116, 56, 112, 90],
      rx: [0, 22, -18, 24, -16, 0],
      ry: [0, -34, 36, -36, 28, 0],
      focus: [0, 0, 0, 0, 0, 0],
      axial: 1.0
    },
    macro: {
      x: [0, 0, 0, 0, 0, 0],
      y: [10, 6, 0, -6, 6, 10],
      s: [0.43, 0.50, 0.48, 0.47, 0.45, 0.43],
      rz: [90, 90, 90, 90, 90, 90],
      rx: [0, 12, -10, 12, -8, 0],
      ry: [0, -16, 18, -16, 12, 0],
      focus: [0, -175, 0, 145, 45, 0],
      axial: 1.0
    },
    cascade: {
      x: [345, -270, 270, -265, 280, 330],
      y: [-10, -4, 4, 8, 14, 16],
      s: [0.40, 0.35, 0.315, 0.315, 0.36, 0.40],
      rz: [90, 80, 99, 82, 96, 90],
      rx: [0, 18, -16, 20, -14, 0],
      ry: [0, -34, 36, -36, 26, 0],
      focus: [0, -220, -40, 190, 70, 0],
      axial: 1.14
    }
  };

  var W = 1,
    H = 1,
    dpr = 1,
    portrait = false;
  var layersMeta = null,
    specMeta = null;
  var bitmaps = {};

  var currentMode = "macro";
  var prevMode = "macro";
  var modeBlend = 1;

  var v360Meta = null;
  var v360Bitmaps = {};
  var V360_ANGLES = [0, 30, 60, 90, 180, 270, 300, 330, 360];

  var playhead = { p: 0 };
  var lastP = 0,
    scrollVel = 0;
  var dirty = true;
  var activeIdx = -1;
  var glowSpriteCrimson = null;
  var glowSpriteIce = null;
  var bootT = performance.now();

  function clamp(x, a, b) {
    return x < a ? a : x > b ? b : x;
  }

  function smoothstep(a, b, x) {
    var t = clamp((x - a) / Math.max(1e-6, b - a), 0, 1);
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
    var n = vals.length - 1;
    var f = clamp(p, 0, 1) * n;
    var i = Math.min(n - 1, Math.floor(f));
    var t = f - i;
    var v0 = vals[Math.max(0, i - 1)];
    var v1 = vals[i];
    var v2 = vals[i + 1];
    var v3 = vals[Math.min(n, i + 2)];
    var m1 = i === 0 ? 0.45 * (v2 - v1) : 0.5 * (v2 - v0);
    var m2 = i === n - 1 ? 0.45 * (v2 - v1) : 0.5 * (v3 - v1);
    var t2 = t * t,
      t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * v1 + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * v2 + (t3 - t2) * m2;
  }

  function rotXYZ(x, y, z, rx, ry, rz) {
    var cx = Math.cos(rx),
      sx = Math.sin(rx);
    var y1 = y * cx - z * sx,
      z1 = y * sx + z * cx;
    var cy = Math.cos(ry),
      sy = Math.sin(ry);
    var x2 = x * cy + z1 * sy,
      z2 = -x * sy + z1 * cy;
    var cz = Math.cos(rz),
      sz = Math.sin(rz);
    return [x2 * cz - y1 * sz, x2 * sz + y1 * cz, z2];
  }

  function stepEnvelope(p, win) {
    var t0 = win[0],
      t1 = win[1];
    if (p <= 0.5) return smoother((p - t0) / Math.max(1e-6, t1 - t0));
    return smoother((1 - t0 - p) / Math.max(1e-6, t1 - t0));
  }

  /* ---------- Vertikal 360° Pro: Photorealistic + Macro Zoom + Kaskad Guides & Velocity Inertia ---------- */
  var V360_MACRO_ZOOM = [1.0, 1.14, 1.10, 0.98, 1.09, 1.0];
  var V360_MACRO_PANY = [0, 44, -18, 0, 18, 0];
  var V360_RINGS = [
    { rx: 285, ry: 88, rz: 285, rotZ: -12, color: "103,198,248" },
    { rx: 235, ry: 96, rz: 235, rotZ: 16, color: "229,36,59" }
  ];

  function v360PartSep(p, win) {
    var t0 = win[0],
      t1 = win[1];
    if (p <= 0.35) return smoother((p - t0) / Math.max(1e-6, t1 - t0));
    if (p <= 0.67) return 1;
    var mirrorP = clamp(1.02 - p, 0, 0.35);
    return smoother((mirrorP - t0) / Math.max(1e-6, t1 - t0));
  }

  function v360AnglePair(deg) {
    var d = ((deg % 360) + 360) % 360;
    for (var i = 0; i < V360_ANGLES.length - 1; i++) {
      var a0 = V360_ANGLES[i],
        a1 = V360_ANGLES[i + 1];
      if (d >= a0 && d <= a1) {
        return [a0 % 360, a1 % 360, (d - a0) / Math.max(1e-6, a1 - a0), a1 - a0];
      }
    }
    return [0, 0, 0, 30];
  }

  function drawV360Guides(cx0, cy0, scale, focal, bell, grx, gry, grz, pulse, connectors, front) {
    if (bell < 0.03) return;
    var DEG = Math.PI / 180;
    var steps = 76;

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);

    function projV(x, y, z) {
      var w3 = rotXYZ(x, y, z, grx, gry, grz);
      var persp = focal / Math.max(360, focal - w3[2]);
      return [cx0 + w3[0] * scale * persp, cy0 + (w3[1] * persp + w3[2] * 0.045) * scale, w3[2], persp];
    }

    /* 1. Two 3D Hologram Orbital Rings (rear half behind parts, front half wrapping in front!) */
    ctx.lineWidth = Math.max(1, 1.35 * dpr);
    for (var r = 0; r < V360_RINGS.length; r++) {
      var rc = V360_RINGS[r];
      var alpha = bell * (front ? 0.34 : 0.14);
      if (alpha < 0.01) continue;
      ctx.strokeStyle = "rgba(" + rc.color + "," + alpha.toFixed(3) + ")";
      var rPlane = rc.rotZ * DEG;
      var pts = new Array(steps + 1);
      for (var s = 0; s <= steps; s++) {
        var ang = (2 * Math.PI * s) / steps;
        var ox = rc.rx * Math.cos(ang) * bell;
        var oy = rc.ry * Math.sin(ang) * bell;
        var oz = rc.rz * Math.sin(ang) * bell;
        var tilted = rotXYZ(ox, oy, oz, 0, 0, rPlane);
        pts[s] = projV(tilted[0], tilted[1], tilted[2]);
      }
      ctx.beginPath();
      var pen = false;
      for (var j = 0; j < steps; j++) {
        var p0 = pts[j],
          p1 = pts[j + 1];
        if ((0.5 * (p0[2] + p1[2]) >= 0) !== front) {
          pen = false;
          continue;
        }
        if (!pen) {
          ctx.moveTo(p0[0], p0[1]);
          pen = true;
        }
        ctx.lineTo(p1[0], p1[1]);
      }
      ctx.stroke();
    }

    /* 2. Back-pass CAD Vertical Laser Spine, Flowing Energy Pulses, & Dashed Docking Connectors */
    if (!front) {
      var spTop = projV(0, -310 * bell, 0);
      var spBot = projV(0, 315 * bell, 0);
      ctx.strokeStyle = "rgba(103,198,248," + (bell * 0.38).toFixed(3) + ")";
      ctx.lineWidth = Math.max(1, 1.5 * dpr);
      ctx.beginPath();
      ctx.moveTo(spTop[0], spTop[1]);
      ctx.lineTo(spBot[0], spBot[1]);
      ctx.stroke();

      /* 3 glowing crimson energy pulses travelling vertically from bottom cap up to gold fade blade */
      for (var pi = 0; pi < 3; pi++) {
        var uP = (pulse + pi / 3) % 1;
        var py = lerp(300, -295, uP) * bell;
        var pp = projV(0, py, 0);
        var pa = bell * Math.sin(Math.PI * uP) * 0.90;
        if (pa > 0.02) {
          ctx.fillStyle = "rgba(255,105,125," + pa.toFixed(3) + ")";
          ctx.beginPath();
          ctx.arc(pp[0], pp[1], Math.max(2, 3.8 * dpr * pp[3]), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      /* Dashed ice-blue docking connector lines + crimson anchor dots */
      ctx.setLineDash([4.5 * dpr, 4.5 * dpr]);
      ctx.lineWidth = Math.max(1, 1.15 * dpr);
      for (var ci = 0; ci < connectors.length; ci++) {
        var cn = connectors[ci];
        var ca = cn.sep * bell * 0.46;
        if (ca < 0.02) continue;
        ctx.strokeStyle = "rgba(125,211,252," + ca.toFixed(3) + ")";
        ctx.beginPath();
        ctx.moveTo(cn.x0, cn.y0);
        ctx.lineTo(cn.x1, cn.y1);
        ctx.stroke();

        ctx.fillStyle = "rgba(229,36,59," + Math.min(1, ca + 0.24).toFixed(3) + ")";
        ctx.beginPath();
        ctx.arc(cn.x1, cn.y1, Math.max(1.8, 2.5 * dpr), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.setLineDash([]);
    }

    ctx.restore();
  }

  function drawVertikal360(p, secNow, vel) {
    if (!v360Meta) return;
    p = clamp(p, 0, 1);
    secNow = secNow || 0;
    vel = vel || 0;

    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = true;
    if ("imageSmoothingQuality" in ctx) ctx.imageSmoothingQuality = "high";

    var fadeTheme = html.getAttribute("data-theme") === "fade";
    ctx.fillStyle = fadeTheme ? "#0a0a0b" : "#090c12";
    ctx.fillRect(0, 0, W, H);

    var openEnv = smoothstep(0.03, 0.28, p) * (1 - smoothstep(0.72, 0.97, p));
    var bell = 0.5 * (1 - Math.cos(2 * Math.PI * p));

    /* Balanced MEDIUM viewing distance + smooth Macro zoom & subtle vertical focus pan */
    var baseScale = portrait
      ? Math.min((W * 0.84) / 535, (H * 0.48) / 565)
      : Math.min((H * 0.57) / 565, (W * 0.46) / 560);
    var macroZoom = catmull(V360_MACRO_ZOOM, p);
    var macroPanY = catmull(V360_MACRO_PANY, p);
    var frameScale = baseScale * macroZoom;

    /* Flexible scroll-velocity aerodynamic bank & cascade stretch (from Macro + Kaskad!) */
    var DEG = Math.PI / 180;
    var velBankY = reducedMotion ? 0 : clamp(vel * 14, -10, 10);
    var velBankZ = reducedMotion ? 0 : clamp(vel * -5.5, -4.5, 4.5);
    var velStretch = reducedMotion ? 1 : 1 + clamp(Math.abs(vel) * 0.08, 0, 0.08) * openEnv;
    var livePitch = reducedMotion ? 0 : Math.sin(secNow * 1.35) * 2.2 * openEnv;
    var liveYaw = reducedMotion ? 0 : Math.cos(secNow * 1.05) * 2.6 * openEnv;
    var liveFloatY = reducedMotion ? 0 : Math.sin(secNow * 1.5) * 5.5 * openEnv;

    var cx0 = W * 0.5;
    var cy0 = H * 0.5 + (macroPanY + liveFloatY) * frameScale;

    /* Ambient studio dual glow (crimson + obsidian ice) */
    var glowR = Math.min(W, H) * 0.44 * (0.94 + 0.12 * openEnv);
    ctx.save();
    ctx.globalAlpha = fadeTheme ? 0.58 : 0.45;
    ctx.drawImage(glowSpriteCrimson, cx0 - glowR, cy0 - glowR, glowR * 2, glowR * 2);
    if (!fadeTheme) {
      ctx.globalAlpha = 0.28 + 0.14 * openEnv;
      ctx.drawImage(glowSpriteIce, cx0 - glowR * 0.86, cy0 - glowR * 0.92, glowR * 1.72, glowR * 1.84);
    }
    ctx.restore();

    /* Silky FULL 360° turntable rotation during p = 0.35 -> 0.67 (steady middle, soft start/end) */
    var rawRot = p <= 0.35 ? 0 : p >= 0.67 ? 1 : clamp((p - 0.35) / 0.32, 0, 1);
    var rotT = 0.55 * smoother(rawRot) + 0.45 * smoothstep(0, 1, rawRot);
    var thetaDeg = (rotT * 360) % 360;

    var grx = (Math.sin(rotT * Math.PI) * 5.5 + livePitch) * DEG;
    var gry = (thetaDeg + liveYaw + velBankY * openEnv) * DEG;
    var grz = (velBankZ * openEnv) * DEG;

    var stackOn = p > 0.02 && p < 0.98;
    var assembledAlpha = clamp(1 - smoothstep(0.02, 0.042, p) + smoothstep(0.958, 0.98, p), 0, 1);

    /* Multi-angle sprite blend across 0° -> 30° -> 60° -> 90° -> 180° -> 270° -> 300° -> 330° -> 360° */
    var viewDeg = ((thetaDeg + liveYaw * 0.5) % 360 + 360) % 360;
    var pair = v360AnglePair(viewDeg);
    var ang0 = String(pair[0]),
      ang1 = String(pair[1]),
      uRaw = pair[2],
      span = pair[3];
    var uS = span >= 80 ? smoothstep(0.32, 0.68, uRaw) : uRaw * uRaw * (3 - 2 * uRaw);

    var focal = 1650;
    var parts = v360Meta.parts;
    var keys = Object.keys(parts);
    var drawList = [];
    var connectors = [];
    var pulse = (p * 3.2 + (reducedMotion ? 0 : secNow * 0.52)) % 1;

    for (var i = 0; i < keys.length; i++) {
      var pid = keys[i];
      var meta = parts[pid];
      var sep = v360PartSep(p, meta.win);

      /* Kaskad elastic stretch along X/Y + gentle living breathZ */
      var breathZ = reducedMotion ? 0 : (14 * Math.sin(2 * Math.PI * p + i * 0.7) + 5 * Math.sin(secNow * 1.8 + i)) * sep;
      var kaskadY = (meta.side === "left" ? -12 : meta.side === "right" ? 12 : 0) * Math.sin(Math.PI * p) * sep * (velStretch - 0.92) * 3.2;

      var lx = lerp(meta.home[0], meta.exploded[0] * velStretch, sep);
      var ly = lerp(meta.home[1], meta.exploded[1] + kaskadY, sep);
      var lz = lerp(meta.home[2], meta.exploded[2] + breathZ, sep);

      var w3 = rotXYZ(lx, ly, lz, grx, gry, grz);
      var persp = focal / Math.max(360, focal - w3[2]);
      var sx = cx0 + w3[0] * frameScale * persp;
      var sy = cy0 + (w3[1] * persp + w3[2] * 0.045) * frameScale;

      var vis = stackOn ? 1 : 0;
      if (pid === "batareya" || pid === "prujina" || pid === "kronshteyn") {
        vis = stackOn ? smoothstep(0.02, 0.22, sep) : 0;
      } else if (pid === "bolt_chap" || pid === "bolt_ong") {
        vis = stackOn ? smoothstep(0, 0.18, sep) : 0;
      }
      if (vis <= 0.01) continue;

      /* Record CAD dashed connector from this floating part back to its exact home anchor on the spine */
      if (pid !== "markaz_shassi" && sep > 0.08) {
        var h3 = rotXYZ(meta.home[0], meta.home[1], meta.home[2], grx, gry, grz);
        var hp = focal / Math.max(360, focal - h3[2]);
        connectors.push({
          x0: sx,
          y0: sy,
          x1: cx0 + h3[0] * frameScale * hp,
          y1: cy0 + (h3[1] * hp + h3[2] * 0.045) * frameScale,
          sep: sep
        });
      }

      var b0 = v360Bitmaps[pid + "_" + ang0];
      var b1 = v360Bitmaps[pid + "_" + ang1] || b0;
      if (!b0) continue;

      var v0 = meta.views[ang0],
        v1 = meta.views[ang1] || v0;
      var tw = lerp(v0.w, v1.w, uS) * frameScale * persp;
      var th = lerp(v0.h, v1.h, uS) * frameScale * persp;
      var depthFade = clamp(0.84 + (w3[2] / 380) * 0.20, 0.76, 1);

      /* Subtle flexible part micro-tilt (Z roll + bolt spin feel) */
      var tiltZ = grz + (meta.side === "left" ? -0.025 : meta.side === "right" ? 0.025 : 0) * sep * (velBankZ * 0.15 + Math.sin(secNow * 1.4 + i) * 0.35);

      drawList.push({
        rz: w3[2],
        sx: sx,
        sy: sy,
        tw: tw,
        th: th,
        b0: b0,
        b1: b1,
        vis: vis * depthFade,
        tiltZ: reducedMotion ? 0 : tiltZ
      });
    }

    drawList.sort(function (a, b) {
      return a.rz - b.rz;
    });

    /* Back-pass 3D Hologram Rings, Vertical Laser Spine, Energy Pulses, & Dashed Docking Connectors */
    drawV360Guides(cx0, cy0, frameScale, focal, openEnv, grx, gry, grz, pulse, connectors, false);

    var frontRingDrawn = false;
    for (var j = 0; j < drawList.length; j++) {
      var d = drawList[j];
      if (!frontRingDrawn && d.rz >= 0 && openEnv > 0.03) {
        drawV360Guides(cx0, cy0, frameScale, focal, openEnv, grx, gry, grz, pulse, connectors, true);
        frontRingDrawn = true;
      }
      ctx.save();
      ctx.translate(d.sx, d.sy);
      if (Math.abs(d.tiltZ) > 0.0005) ctx.rotate(d.tiltZ);
      if (uS <= 0.01 || d.b0 === d.b1) {
        ctx.globalAlpha = clamp(d.vis, 0, 1);
        ctx.drawImage(d.b0, -d.tw * 0.5, -d.th * 0.5, d.tw, d.th);
      } else if (uS >= 0.99) {
        ctx.globalAlpha = clamp(d.vis, 0, 1);
        ctx.drawImage(d.b1, -d.tw * 0.5, -d.th * 0.5, d.tw, d.th);
      } else {
        ctx.globalAlpha = clamp(d.vis * (1 - 0.32 * uS), 0, 1);
        ctx.drawImage(d.b0, -d.tw * 0.5, -d.th * 0.5, d.tw, d.th);
        ctx.globalAlpha = clamp(d.vis * uS, 0, 1);
        ctx.drawImage(d.b1, -d.tw * 0.5, -d.th * 0.5, d.tw, d.th);
      }
      ctx.restore();
    }

    if (!frontRingDrawn && openEnv > 0.03) {
      drawV360Guides(cx0, cy0, frameScale, focal, openEnv, grx, gry, grz, pulse, connectors, true);
    }

    /* Solid vertical assembled clipper at rest / end */
    if (assembledAlpha > 0.01 && v360Bitmaps.assembled) {
      var am = v360Meta.assembled;
      var aw = am.w * frameScale;
      var ah = am.h * frameScale;
      ctx.save();
      ctx.globalAlpha = clamp(assembledAlpha, 0, 1);
      ctx.translate(cx0 + am.cx * frameScale, cy0 + am.cy * frameScale);
      if (!reducedMotion && Math.abs(grz) > 0.0005) ctx.rotate(grz);
      ctx.drawImage(v360Bitmaps.assembled, -aw * 0.5, -ah * 0.5, aw, ah);
      ctx.restore();
    }
    ctx.globalAlpha = 1;
  }

  function loadV360Bitmap(folder, key, filename) {
    var url = "./vertikal360/qatlamlar/" + folder + "/" + filename + "?v=8";
    if (window.createImageBitmap && window.fetch) {
      return fetch(url)
        .then(function (r) {
          return r.blob();
        })
        .then(function (b) {
          return createImageBitmap(b);
        })
        .then(function (bmp) {
          v360Bitmaps[key] = bmp;
          dirty = true;
        });
    }
    return new Promise(function (resolve, reject) {
      var im = new Image();
      im.decoding = "async";
      im.onload = function () {
        v360Bitmaps[key] = im;
        dirty = true;
        resolve();
      };
      im.onerror = reject;
      im.src = url;
    });
  }

  function makeGlowCanvas(rgb) {
    var s = 256;
    var c = document.createElement("canvas");
    c.width = c.height = s;
    var g = c.getContext("2d");
    var r = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
    r.addColorStop(0, "rgba(" + rgb + ", 0.22)");
    r.addColorStop(0.5, "rgba(" + rgb + ", 0.08)");
    r.addColorStop(1, "rgba(" + rgb + ", 0)");
    g.fillStyle = r;
    g.fillRect(0, 0, s, s);
    return c;
  }

  function evalTrack(mode, p) {
    var trk = MODE_TRACKS[mode] || MODE_TRACKS.sway;
    return {
      x: catmull(trk.x, p),
      y: catmull(trk.y, p),
      s: catmull(trk.s, p),
      rz: catmull(trk.rz, p),
      rx: catmull(trk.rx, p),
      ry: catmull(trk.ry, p),
      focus: catmull(trk.focus, p),
      axial: trk.axial
    };
  }

  /* ---------- v7 Multi-Mode Scroll-Harmonized 3D Pose ---------- */
  function poseForProgress(p, secNow, vel) {
    if (!layersMeta || !specMeta) return null;
    p = clamp(p, 0, 1);
    var DEG = Math.PI / 180;
    var sin1 = Math.sin(Math.PI * p);
    var sin2 = Math.sin(2 * Math.PI * p);
    var bell = 0.5 * (1 - Math.cos(2 * Math.PI * p));

    var camCur = evalTrack(currentMode, p);
    if (modeBlend < 0.999) {
      var camPrev = evalTrack(prevMode, p);
      var mb = smoother(modeBlend);
      camCur = {
        x: lerp(camPrev.x, camCur.x, mb),
        y: lerp(camPrev.y, camCur.y, mb),
        s: lerp(camPrev.s, camCur.s, mb),
        rz: lerp(camPrev.rz, camCur.rz, mb),
        rx: lerp(camPrev.rx, camCur.rx, mb),
        ry: lerp(camPrev.ry, camCur.ry, mb),
        focus: lerp(camPrev.focus, camCur.focus, mb),
        axial: lerp(camPrev.axial, camCur.axial, mb)
      };
    }

    var liveX = reducedMotion ? 0 : Math.sin(secNow * 1.3) * 2.1 * bell;
    var liveY = reducedMotion ? 0 : Math.cos(secNow * 1.0) * 2.8 * bell;
    /* Velocity-reactive 3D aerodynamic bank (kept extra tight on Z in strict-vertical macro!) */
    var isMacro = currentMode === "macro";
    var velBankY = reducedMotion ? 0 : clamp(vel * (isMacro ? 10 : 16), isMacro ? -6 : -9, isMacro ? 6 : 9);
    var velBankZ = reducedMotion ? 0 : clamp(vel * (isMacro ? -2.2 : -7), isMacro ? -2 : -5, isMacro ? 2 : 5);
    var velBoost = reducedMotion ? 1 : 1 + clamp(Math.abs(vel) * 0.08, 0, 0.07) * bell;

    var grx = (camCur.rx + liveX) * DEG;
    var gry = (camCur.ry + liveY + velBankY) * DEG;
    var grz = (camCur.rz + velBankZ) * DEG;
    var axial = camCur.axial * velBoost;

    var foc3 = rotXYZ(camCur.focus, 0, 0, grx, gry, grz);

    var g = {
      x: camCur.x,
      y: camCur.y + (reducedMotion ? 0 : Math.sin(secNow * 1.45) * 6 * bell),
      z: 70 * sin1,
      s: camCur.s,
      rx: grx,
      ry: gry,
      rz: grz,
      fx: foc3[0],
      fy: foc3[1],
      fz: foc3[2],
      axial: axial,
      bell: bell,
      pulse: (p * 3 + secNow * 0.55) % 1
    };

    var glow = lerp(0.95, 0.65, bell);
    var windows = specMeta.stepWindows;
    var parts3d = isMacro && specMeta.macroParts3d ? specMeta.macroParts3d : specMeta.parts3d;
    var shellOpen = stepEnvelope(p, windows[2]);
    var list = layersMeta.parts;
    var items = new Array(list.length);
    var connectors = [];

    for (var i = 0; i < list.length; i++) {
      var meta = list[i];
      var pid = meta.id;
      var hx = meta.home[0],
        hy = meta.home[1];
      var cfg = parts3d[pid];
      var e = stepEnvelope(p, windows[cfg.step]);

      var tx = cfg.p3[0] * axial,
        ty = cfg.p3[1] * velBoost,
        tz = cfg.p3[2] * velBoost;

      var bladeStroke = pid === "pichoq" ? (14 * Math.sin(6 * Math.PI * p + secNow * 2.2)) * bell : 0;
      var breathZ = (22 * Math.sin(2 * Math.PI * p + cfg.step * 0.7) + (reducedMotion ? 0 : 7 * Math.sin(secNow * 1.8 + i))) * e;
      var lx = lerp(hx, tx, e);
      var ly = lerp(hy, ty + bladeStroke, e);
      var lz = lerp(0, tz + breathZ, e);

      var w3 = rotXYZ(lx, ly, lz, grx, gry, grz);
      var wx = w3[0] - g.fx,
        wy = w3[1] - g.fy,
        wz = w3[2] - g.fz + g.z * e;

      if (e > 0.06 && pid !== "taroq") {
        var anc = cfg.anchor;
        var ax = anc[0] * axial;
        var aw3 = rotXYZ(lerp(hx, ax, e), lerp(hy, anc[1], e), lerp(0, anc[2], e), grx, gry, grz);
        var dist3 = Math.hypot(tx - ax, ty - anc[1]) + Math.abs(tz - anc[2]);
        if (dist3 > 60) {
          connectors.push([wx, wy, wz, aw3[0] - g.fx, aw3[1] - g.fy, aw3[2] - g.fz + g.z * e, e]);
        }
      }

      var prx = e * ((cfg.tiltX || 10) * DEG * sin2 + 0.45 * grx);
      var pry = e * ((cfg.tiltY || 12) * DEG * sin1 + 0.45 * gry);
      var prz = grz + e * (cfg.spinZ || 0) * DEG;

      var vol = cfg.vol !== undefined ? cfg.vol : 0.66;
      var uVec = rotXYZ(1, 0, 0, prx, pry, 0);
      var vVec = rotXYZ(0, 1, 0, prx, pry, 0);
      var ux0 = uVec[0],
        uy0 = uVec[1];
      var vx0 = vVec[0],
        vy0 = vVec[1];
      var um = Math.hypot(ux0, uy0);
      if (um < vol && um > 1e-6) {
        ux0 *= vol / um;
        uy0 *= vol / um;
      }
      var vm = Math.hypot(vx0, vy0);
      if (vm < vol && vm > 1e-6) {
        vx0 *= vol / vm;
        vy0 *= vol / vm;
      }

      var sc = lerp(meta.kind === "inner" ? 0.94 : 1, cfg.s !== undefined ? cfg.s : 1, e);
      var op = 1;
      if (meta.kind === "inner") {
        if (isMacro) {
          /* In vertical Macro: keep inner core visible while reassembling until outer shells actually close over it;
             keep screws & washers visible all the way until seated flush in their holes! */
          var isFastener = pid === "vint1" || pid === "vint2" || pid === "vint3" || pid === "vint4"
            || pid === "richag_vint" || pid === "shayba1" || pid === "shayba2";
          if (isFastener) {
            op = smoothstep(0, 0.04, e);
          } else if (pid === "taroq") {
            op = smoothstep(0, 0.12, e);
          } else {
            op = smoothstep(0.02, 0.14, Math.max(e, shellOpen));
          }
        } else {
          op = smoothstep(0, 0.16, e);
        }
      }
      var flip = 1 - smoothstep(0.06, 0.42, e);

      var sx = 1;
      if (meta.flip === "edge") sx = clamp(2 * flip - 1, 0, 1);
      else if (meta.flip === "face") sx = clamp(1 - 2 * flip, 0, 1);

      var cz = Math.cos(prz),
        sz = Math.sin(prz);
      var ux = (ux0 * cz - uy0 * sz) * sx;
      var uy = (ux0 * sz + uy0 * cz) * sx;
      var vx = vx0 * cz - vy0 * sz;
      var vy = vx0 * sz + vy0 * cz;

      var shade = clamp(1 + 0.24 * (wz / 520) * e, 0.74, 1.16);
      var sortKey = wz * (e * e) + meta.z * (1 - e * 0.65) * 28;

      items[i] = {
        id: pid,
        w: meta.w,
        h: meta.h,
        wx: wx,
        wy: wy,
        wz: wz,
        e: e,
        ux: ux,
        uy: uy,
        vx: vx,
        vy: vy,
        sc: sc,
        op: op,
        sx: sx,
        shade: shade,
        sort: sortKey
      };
    }

    items.sort(function (a, b) {
      return a.sort - b.sort;
    });

    return {
      g: g,
      glow: glow,
      items: items,
      connectors: connectors,
      focal: specMeta.focal || 1500,
      rings: (isMacro && specMeta.macroRings) || specMeta.rings || [],
      spineLine: (isMacro && specMeta.macroSpineLine) || specMeta.spineLine || [-1060, 1040]
    };
  }

  function proj3(wx, wy, wz, cx, cy, k, scGlobal, focal) {
    var wzs = clamp(wz * scGlobal, -850, 750);
    var kp = focal / (focal - wzs);
    return [cx + wx * scGlobal * k * kp, cy + wy * scGlobal * k * kp, kp];
  }

  function resizeCanvas() {
    var rawDpr = window.devicePixelRatio || 1;
    dpr = Math.min(2.25, Math.max(rawDpr, isTouch ? 1.5 : 1.75));
    var cw = window.innerWidth || 360;
    var ch = window.innerHeight || 640;
    portrait = ch > cw * 1.05;
    W = Math.max(1, Math.round(cw * dpr));
    H = Math.max(1, Math.round(ch * dpr));
    if (canvas.width !== W || canvas.height !== H) {
      canvas.width = W;
      canvas.height = H;
    }
    ctx.imageSmoothingEnabled = true;
    if ("imageSmoothingQuality" in ctx) {
      ctx.imageSmoothingQuality = "high";
    }
    dirty = true;
  }

  function drawHologramGuides(pose, cx, cy, k, scGlobal, front) {
    var g = pose.g;
    var bell = g.bell;
    if (bell < 0.03) return;
    var focal = pose.focal;
    var axial = g.axial;
    var DEG = Math.PI / 180;
    var steps = 84;

    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.lineWidth = Math.max(1, 1.25 * k);

    for (var r = 0; r < pose.rings.length; r++) {
      var rCfg = pose.rings[r];
      var pz = (rCfg.phaseZ || 0) * DEG;
      var rzPlane = (rCfg.rotZ || 0) * DEG;
      var alpha = bell * (front ? 0.17 : 0.06);
      if (alpha < 0.01) continue;
      ctx.strokeStyle = "rgba(" + rCfg.color + "," + alpha.toFixed(3) + ")";

      var pts = new Array(steps + 1);
      for (var s = 0; s <= steps; s++) {
        var ang = (2 * Math.PI * s) / steps;
        var ox = rCfg.rx * axial * Math.cos(ang);
        var oy = rCfg.ry * Math.sin(ang);
        var oz = rCfg.rz * Math.sin(ang + pz);
        var inc = rotXYZ(ox, oy, oz, 0, 0, rzPlane);
        var w3 = rotXYZ(inc[0] * bell, inc[1] * bell, inc[2] * bell, g.rx, g.ry, g.rz);
        var wx = w3[0] - g.fx,
          wy = w3[1] - g.fy,
          wz = w3[2] - g.fz + g.z * bell;
        var pr = proj3(wx, wy, wz, cx, cy, k, scGlobal, focal);
        pts[s] = [pr[0], pr[1], wz];
      }

      ctx.beginPath();
      var penDown = false;
      for (var j = 0; j < steps; j++) {
        var p0 = pts[j],
          p1 = pts[j + 1];
        if ((0.5 * (p0[2] + p1[2]) >= 0) !== front) {
          penDown = false;
          continue;
        }
        if (!penDown) {
          ctx.moveTo(p0[0], p0[1]);
          penDown = true;
        }
        ctx.lineTo(p1[0], p1[1]);
      }
      ctx.stroke();
    }

    if (!front) {
      var spA = pose.spineLine[0] * axial * bell,
        spB = pose.spineLine[1] * axial * bell;
      var wA = rotXYZ(spA, 0, 0, g.rx, g.ry, g.rz);
      var wB = rotXYZ(spB, 0, 0, g.rx, g.ry, g.rz);
      var pA = proj3(wA[0] - g.fx, wA[1] - g.fy, wA[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);
      var pB = proj3(wB[0] - g.fx, wB[1] - g.fy, wB[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);

      ctx.strokeStyle = "rgba(103,198,248," + (bell * 0.28).toFixed(3) + ")";
      ctx.lineWidth = Math.max(1, 1.5 * k);
      ctx.beginPath();
      ctx.moveTo(pA[0], pA[1]);
      ctx.lineTo(pB[0], pB[1]);
      ctx.stroke();

      for (var spI = 0; spI < 3; spI++) {
        var uSp = (g.pulse + spI / 3) % 1;
        var lxSp = lerp(650 * axial, -980 * axial, uSp) * bell;
        var wSp = rotXYZ(lxSp, 0, 0, g.rx, g.ry, g.rz);
        var pSp = proj3(wSp[0] - g.fx, wSp[1] - g.fy, wSp[2] - g.fz + g.z * bell, cx, cy, k, scGlobal, focal);
        var aSp = bell * Math.sin(Math.PI * uSp) * 0.88;
        if (aSp > 0.02) {
          ctx.fillStyle = "rgba(255,105,125," + aSp.toFixed(3) + ")";
          ctx.beginPath();
          ctx.arc(pSp[0], pSp[1], Math.max(2, 4.2 * k * pSp[2]), 0, Math.PI * 2);
          ctx.fill();
        }
      }

      ctx.setLineDash([4 * k, 4 * k]);
      ctx.lineWidth = Math.max(1, 1.15 * k);
      for (var cI = 0; cI < pose.connectors.length; cI++) {
        var cn = pose.connectors[cI];
        var aC = cn[6] * bell * 0.32;
        if (aC < 0.02) continue;
        var c0 = proj3(cn[0], cn[1], cn[2], cx, cy, k, scGlobal, focal);
        var c1 = proj3(cn[3], cn[4], cn[5], cx, cy, k, scGlobal, focal);
        ctx.strokeStyle = "rgba(125,211,252," + aC.toFixed(3) + ")";
        ctx.beginPath();
        ctx.moveTo(c0[0], c0[1]);
        ctx.lineTo(c1[0], c1[1]);
        ctx.stroke();

        ctx.fillStyle = "rgba(229,36,59," + Math.min(1, aC + 0.18).toFixed(3) + ")";
        ctx.beginPath();
        ctx.arc(c1[0], c1[1], Math.max(1.5, 2.4 * k), 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.setLineDash([]);
    }

    ctx.restore();
  }

  function drawPose(pose) {
    if (!pose || !layersMeta) return;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.imageSmoothingEnabled = true;
    if ("imageSmoothingQuality" in ctx) {
      ctx.imageSmoothingQuality = "high";
    }

    var fadeTheme = html.getAttribute("data-theme") === "fade";
    ctx.fillStyle = fadeTheme ? "#0a0a0b" : "#090c12";
    ctx.fillRect(0, 0, W, H);

    var stageW = portrait ? 960 : 1600;
    var stageH = portrait ? 1520 : 900;
    var k = Math.min(W / stageW, H / stageH);

    var g = pose.g;
    var gx = g.x;
    var gy = g.y;
    var scGlobal = g.s;

    if (portrait) {
      gx = gx * 0.22;
      gy = gy * 0.55;
      scGlobal = g.s * 0.98;
    }

    var cx = W * 0.5 + gx * k;
    var cy = H * 0.5 + gy * k;
    var focal = pose.focal;

    if (pose.glow > 0.02) {
      var gw = 1460 * k * scGlobal * (0.85 + 0.35 * pose.glow);
      var gh = gw * 0.86;
      ctx.save();
      ctx.globalAlpha = clamp(pose.glow * 0.9, 0, 1);
      ctx.drawImage(glowSpriteCrimson, cx - gw * 0.5, cy - gh * 0.5, gw, gh);
      if (!fadeTheme) {
        ctx.globalAlpha = clamp((1.15 - pose.glow * 0.45) * 0.58, 0.15, 0.68);
        ctx.drawImage(glowSpriteIce, cx - gw * 0.44, cy - gh * 0.54, gw * 0.9, gh * 0.95);
      }
      ctx.restore();
    }

    drawHologramGuides(pose, cx, cy, k, scGlobal, false);

    var frontDrawn = false;
    var items = pose.items;
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (!frontDrawn && it.wz * it.e >= 0 && g.bell > 0.03) {
        drawHologramGuides(pose, cx, cy, k, scGlobal, true);
        frontDrawn = true;
      }

      if (it.op * it.sx < 0.01) continue;
      var bmp = bitmaps[it.id];
      if (!bmp) continue;

      var pr = proj3(it.wx, it.wy, it.wz, cx, cy, k, scGlobal, focal);
      var m = k * scGlobal * pr[2] * it.sc;

      ctx.save();
      var depthAlpha = it.shade < 1 ? it.op * (0.58 + 0.42 * it.shade) : it.op;
      ctx.globalAlpha = clamp(depthAlpha, 0, 1);
      ctx.setTransform(it.ux * m, it.uy * m, it.vx * m, it.vy * m, pr[0], pr[1]);
      ctx.drawImage(bmp, -it.w * 0.5, -it.h * 0.5, it.w, it.h);
      ctx.restore();
    }

    if (!frontDrawn) {
      drawHologramGuides(pose, cx, cy, k, scGlobal, true);
    }
  }

  function updateHud(p) {
    if (!specMeta || !specMeta.modes) return;
    var mInfo = specMeta.modes[currentMode] || specMeta.modes.sway;
    var ms = mInfo.milestones;
    var best = 0;
    var bestDist = 9;
    for (var i = 0; i < ms.length; i++) {
      var d = Math.abs(p - ms[i].at);
      if (d < bestDist) {
        bestDist = d;
        best = i;
      }
    }
    if (best !== activeIdx) {
      activeIdx = best;
      for (var j = 0; j < hudDots.length; j++) {
        hudDots[j].classList.toggle("is-active", j === activeIdx);
      }
    }
    if (hudState) {
      hudState.textContent = Math.round(p * 100) + "% · " + ms[best].title;
    }
  }

  function loadSprite(folder, part) {
    var url = "./qatlamlar/" + folder + "/" + part.id + ".webp?v=7";
    if (window.createImageBitmap && window.fetch) {
      return fetch(url)
        .then(function (r) {
          return r.blob();
        })
        .then(function (b) {
          return createImageBitmap(b);
        })
        .then(function (bmp) {
          bitmaps[part.id] = bmp;
          dirty = true;
        });
    }
    return new Promise(function (resolve, reject) {
      var im = new Image();
      im.decoding = "async";
      im.onload = function () {
        bitmaps[part.id] = im;
        dirty = true;
        resolve();
      };
      im.onerror = reject;
      im.src = url;
    });
  }

  var fpsOn = /[?&]fps=1/.test(location.search);
  var activeFrames = 0,
    slowFrames = 0,
    windowStart = 0,
    prevActiveT = 0,
    lastTickT = performance.now();

  function setFpsVisible(on) {
    fpsOn = on;
    if (fpsBox) {
      fpsBox.hidden = !on;
      if (on && activeFrames === 0) {
        fpsBox.textContent = "60 FPS · 0% kechikish · " + currentMode;
      }
    }
    var btn = document.getElementById("btn-fps");
    if (btn) btn.setAttribute("aria-pressed", on ? "true" : "false");
  }

  function tick(nowT) {
    var dtSec = Math.max(0.001, Math.min(0.06, (nowT - lastTickT) * 0.001));
    lastTickT = nowT;

    var instVel = (playhead.p - lastP) / dtSec;
    lastP = playhead.p;
    scrollVel += (instVel - scrollVel) * Math.min(1, dtSec * 10);
    if (Math.abs(scrollVel) < 0.001) scrollVel = 0;

    if (modeBlend < 1) {
      modeBlend = Math.min(1, modeBlend + dtSec * 2.4);
      dirty = true;
    }

    var isExploded = playhead.p > 0.012 && playhead.p < 0.988 && !reducedMotion;
    if (dirty || isExploded || Math.abs(scrollVel) > 0.002) {
      dirty = false;
      var t0 = performance.now();
      if (currentMode === "vertikal360") {
        drawVertikal360(playhead.p, (nowT - bootT) * 0.001, scrollVel);
      } else {
        drawPose(poseForProgress(playhead.p, (nowT - bootT) * 0.001, scrollVel));
      }
      var drawMs = performance.now() - t0;
      updateHud(playhead.p);

      if (fpsOn && fpsBox) {
        if (prevActiveT > 0 && nowT - prevActiveT < 120) {
          var dt = nowT - prevActiveT;
          if (!windowStart) windowStart = prevActiveT;
          activeFrames++;
          if (drawMs > 12 || dt > 28) slowFrames++;
          if (nowT - windowStart >= 450 && activeFrames >= 4) {
            var fps = Math.min(144, Math.round((activeFrames * 1000) / (nowT - windowStart)));
            var slowPct = Math.round((slowFrames / activeFrames) * 100);
            fpsBox.textContent = fps + " FPS · " + slowPct + "% kechikish · " + currentMode;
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
    requestAnimationFrame(tick);
  }

  /* ---------- UI Controls (3 Motion Choreographies + Theme + X-Ray + Video Modal) ---------- */
  function wireControls() {
    setFpsVisible(fpsOn);

    document.querySelectorAll("[data-motion-mode]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var next = btn.getAttribute("data-motion-mode");
        if ((next !== "vertikal360" && !MODE_TRACKS[next]) || next === currentMode) return;
        prevMode = currentMode;
        currentMode = next;
        modeBlend = next === "vertikal360" || prevMode === "vertikal360" ? 1 : 0;
        activeIdx = -1;
        document.querySelectorAll("[data-motion-mode]").forEach(function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        dirty = true;
      });
    });

    document.querySelectorAll("[data-set-mode]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-set-mode");
        document.querySelectorAll("[data-set-mode]").forEach(function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        if (mode === "obsidian") {
          html.setAttribute("data-theme", "obsidian");
          html.setAttribute("data-xray", "0");
        } else if (mode === "fade") {
          html.setAttribute("data-theme", "fade");
          html.setAttribute("data-xray", "0");
        } else if (mode === "xray") {
          html.setAttribute("data-xray", "1");
        }
        dirty = true;
      });
    });

    var exitXray = document.getElementById("btn-exit-xray");
    if (exitXray) {
      exitXray.addEventListener("click", function () {
        var first = document.querySelector('[data-set-mode="obsidian"]');
        if (first) first.click();
      });
    }

    var fpsBtn = document.getElementById("btn-fps");
    if (fpsBtn) {
      fpsBtn.addEventListener("click", function () {
        setFpsVisible(!fpsOn);
      });
    }

    hudDots.forEach(function (dot) {
      dot.addEventListener("click", function () {
        var sel = dot.getAttribute("data-jump-sec");
        var target = document.querySelector(sel);
        if (target) target.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth" });
      });
    });

    var modal = document.getElementById("video-modal");
    var player = document.getElementById("video-player");
    var openBtns = document.querySelectorAll("[data-open-video]");
    var closeBtn = document.getElementById("btn-close-video");

    function openVideo(src) {
      if (!modal || !player) return;
      var defaultMap = {
        vertikal360: "./video/vertikal-360-1080p.mp4?v=10",
        sway: "./video/usul1-syolak-1080p.mp4?v=7",
        macro: "./video/usul2-macro-1080p.mp4?v=12",
        cascade: "./video/usul3-vertikal-1080p.mp4?v=7"
      };
      var chosen = src || defaultMap[currentMode] || defaultMap.macro;
      player.src = chosen;
      document.querySelectorAll("[data-switch-video]").forEach(function (t) {
        t.setAttribute("aria-pressed", t.getAttribute("data-switch-video") === chosen ? "true" : "false");
      });
      modal.hidden = false;
      player.play().catch(function () {});
    }

    function closeVideo() {
      if (!modal || !player) return;
      player.pause();
      modal.hidden = true;
    }

    openBtns.forEach(function (b) {
      b.addEventListener("click", function () {
        openVideo(b.getAttribute("data-video-src") || "");
      });
    });

    if (closeBtn) closeBtn.addEventListener("click", closeVideo);
    if (modal) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal) closeVideo();
      });
    }
    window.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && modal && !modal.hidden) closeVideo();
    });

    document.querySelectorAll("[data-switch-video]").forEach(function (tab) {
      tab.addEventListener("click", function () {
        document.querySelectorAll("[data-switch-video]").forEach(function (t) {
          t.setAttribute("aria-pressed", t === tab ? "true" : "false");
        });
        if (player) {
          player.src = tab.getAttribute("data-switch-video");
          player.play().catch(function () {});
        }
      });
    });
  }

  function setupScrollTrigger() {
    if (window.gsap && window.ScrollTrigger) {
      window.gsap.registerPlugin(window.ScrollTrigger);
      window.gsap.to(playhead, {
        p: 1,
        ease: "none",
        scrollTrigger: {
          id: "clipper-portlash-v7",
          trigger: ".page",
          start: "top top",
          end: "bottom bottom",
          scrub: reducedMotion ? true : isTouch ? 0.20 : 0.34,
          onUpdate: function () {
            dirty = true;
          }
        }
      });

      if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(function () {
          window.ScrollTrigger.refresh();
          dirty = true;
        });
      }
    } else {
      window.addEventListener(
        "scroll",
        function () {
          var maxS = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
          playhead.p = clamp(window.pageYOffset / maxS, 0, 1);
          dirty = true;
        },
        { passive: true }
      );
    }
  }

  function boot() {
    glowSpriteCrimson = makeGlowCanvas("229, 36, 59");
    glowSpriteIce = makeGlowCanvas("103, 198, 248");
    wireControls();
    resizeCanvas();
    window.addEventListener("resize", resizeCanvas);
    setupScrollTrigger();
    requestAnimationFrame(tick);

    var ultraLowRam = navigator.deviceMemory && navigator.deviceMemory <= 1 && window.innerWidth < 420;
    var folder = ultraLowRam ? "05x" : "1x";

    Promise.all([
      fetch("./vertikal360/qatlamlar/manifest.json?v=8").then(function (r) {
        return r.json();
      }),
      fetch("./qatlamlar/layers.json?v=7").then(function (r) {
        return r.json();
      }),
      fetch("./holatlar.json?v=11").then(function (r) {
        return r.json();
      })
    ]).then(function (res) {
      v360Meta = res[0];
      layersMeta = res[1];
      specMeta = res[2];
      dirty = true;
      /* Load assembled + 0° first for instant first paint, then remaining 360° angles */
      loadV360Bitmap(folder, "assembled", v360Meta.assembled.file);
      Object.keys(v360Meta.parts).forEach(function (pid) {
        var views = v360Meta.parts[pid].views;
        loadV360Bitmap(folder, pid + "_0", views["0"].file);
        Object.keys(views).forEach(function (ang) {
          if (ang !== "0") loadV360Bitmap(folder, pid + "_" + ang, views[ang].file);
        });
      });
      layersMeta.parts.forEach(function (part) {
        loadSprite(folder, part);
      });
    });
  }

  boot();
})();
