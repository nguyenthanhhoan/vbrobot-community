"use strict";
/* Illustrative browser simulation of the seven synthetic SDK profiles.
   Independent JavaScript model: it mirrors the SDK limits and the latched-STOP
   rule for teaching, but it is not the SDK and never talks to hardware. */
(function () {
  const dataNode = document.getElementById("profiles-data");
  if (!dataNode) return;
  const PROFILES = JSON.parse(dataNode.textContent);
  const BY_NAME = Object.fromEntries(PROFILES.map(p => [p.name, p]));
  const LANG = document.documentElement.lang === "vi" ? "vi" : "en";
  const T = {
    vi: { ready: "SẴN SÀNG", running: "ĐANG CHẠY", paused: "TẠM DỪNG", stopped: "STOP ĐÃ KHOÁ",
          rejected: "Lệnh bị từ chối", started: "Bắt đầu phiên mô phỏng", pausedLog: "Tạm dừng",
          stopLog: "STOP được khoá — không thể chạy tiếp trong phiên này", newSession: "Phiên mới, mọi khớp về 0",
          violation: "plan_motion vượt max_velocity", recording: "Đang ghi clip…", recorded: "Tải clip",
          noRecord: "Trình duyệt không hỗ trợ ghi clip", tick: "tick", near: "gần giới hạn" },
    en: { ready: "READY", running: "RUNNING", paused: "PAUSED", stopped: "STOP LATCHED",
          rejected: "Motion rejected", started: "Simulation session started", pausedLog: "Paused",
          stopLog: "STOP latched — motion cannot resume in this session", newSession: "New session, all joints at 0",
          violation: "plan_motion exceeds max_velocity", recording: "Recording clip…", recorded: "Download clip",
          noRecord: "Clip recording is not supported by this browser", tick: "tick", near: "near limit" }
  }[LANG];
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const S = Math.sin, C = Math.cos, PI = Math.PI;
  const pos = x => Math.max(0, x);
  const ramp = t => t >= 2 ? 1 : 0.5 - 0.5 * C(PI * t / 2); // smooth start from the zero pose

  /* Joint trajectories in simulation seconds. Every amplitude × frequency is kept
     below the profile max_velocity and every value stays inside its limits. */
  const MOTION = {
    "industrial-6": t => { const r = ramp(t); return [
      1.1 * S(0.45 * t), r * (0.55 + 0.35 * S(0.7 * t)), r * (1.15 + 0.4 * S(0.7 * t + 1)),
      0.8 * S(0.4 * t), r * (0.55 + 0.4 * S(0.7 * t + 2)), 1.4 * S(0.6 * t)]; },
    "linear-3": t => { const r = ramp(t); return [
      0.8 * S(0.45 * t), 0.7 * S(0.3 * t) * r, r * (-0.15 + 0.3 * S(0.6 * t - 0.3))]; },
    "mobile": t => { // wheel angles = integral of wheel velocity; base drives forward then back
      const base = 1.25 * (1 - C(PI * t / 25)) * 25 / PI, turn = 0.45 * (1 - C(0.35 * t)) / 0.35;
      return [base - turn, base + turn].map(v => 0.5 * v); },
    "quadruped": t => { const r = ramp(t), w = 1.5, out = [];
      [["fl", 0], ["fr", PI], ["rl", PI], ["rr", 0]].forEach(([leg, off]) => {
        const p = w * t + off, front = leg[0] === "f" ? 1 : -1;
        out.push(r * 0.12 * S(p + PI / 2), r * 0.38 * S(p), r * front * (0.55 + 0.35 * pos(C(p))));
      });
      return out; },
    "humanoid": t => { const r = ramp(t), w = 1.4, out = [r * 0.35 * S(0.3 * t)];
      [0, PI].forEach(off => { const p = w * t + off;
        out.push(r * -0.42 * S(p), r * (0.45 + 0.2 * S(p)), r * 0.45 * S(p),
                 r * (0.1 + 0.55 * pos(S(p + 1.3))), r * 0.2 * S(p - 0.4));
      });
      return out; },
    "humanoid-26": t => fullGait(t, false),
    "humanoid-42": t => fullGait(t, true)
  };

  /* Full-size humanoid walking gait (humanoid-26 / humanoid-42 joint order):
     head 2, waist 2, arms (5 or 7 each), legs (6 each), hands (6 each, 42 only). */
  function fullGait(t, dexterous) {
    const r = ramp(t), w = 2.2, out = [r * 0.4 * S(0.35 * t), r * -0.12, r * 0.12 * S(w * t), r * 0.06];
    const arm = off => { const p = w * t + off;          // arm swings opposite to the same-side leg
      const a = [r * 0.45 * S(p + PI), r * 0.14, 0, r * (0.5 + 0.2 * S(p)), r * 0.2 * S(0.6 * t)];
      return dexterous ? a.concat([r * 0.25 * S(p), r * 0.5 * S(0.8 * t + off)]) : a; };
    const leg = off => { const p = w * t + off;
      return [0, r * 0.06 * S(p), r * (-0.15 - 0.45 * S(p)), r * (0.15 + 0.7 * pos(S(p + 1.3))),
              r * (-0.1 + 0.25 * S(p - 0.4)), r * -0.06 * S(p)]; };
    const hand = off => { const g = 0.9 * t + off;       // cycling power grasp, finger by finger
      return [r * (0.6 + 0.4 * S(g)), r * (0.8 + 0.6 * S(g))].concat(
        [0, 1, 2, 3].map(k => r * (0.8 + 0.7 * S(g - 0.35 * k)))); };
    out.push(...arm(0), ...arm(PI), ...leg(0), ...leg(PI));
    if (dexterous) out.push(...hand(0), ...hand(PI));
    return out;
  }

  function velocities(name, t) {
    const h = 0.01, a = MOTION[name](Math.max(0, t - h)), b = MOTION[name](t + h);
    return a.map((v, i) => (b[i] - v) / (t < h ? t + h : 2 * h));
  }

  function palette() {
    const css = getComputedStyle(document.documentElement);
    const get = k => css.getPropertyValue(k).trim();
    return { bg: get("--sim-bg"), grid: get("--sim-grid"), link: get("--sim-link"), back: get("--sim-back"),
             joint: get("--sim-joint"), accent: get("--sim-accent"), text: get("--sim-text"),
             muted: get("--sim-muted"), stop: get("--sim-stop"), floor: get("--sim-floor") };
  }
  let COLORS = palette();
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { COLORS = palette(); });

  /* ---------- drawing helpers (logical 640×400 canvas) ---------- */
  function seg(ctx, a, b, width, color) {
    ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
  }
  function dot(ctx, p, r, color, ring) {
    ctx.fillStyle = color; ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, 2 * PI); ctx.fill();
    if (ring) { ctx.strokeStyle = ring; ctx.lineWidth = 2; ctx.stroke(); }
  }
  function rrect(ctx, x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function floorLine(ctx, y, scroll) {
    ctx.strokeStyle = COLORS.floor; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(640, y); ctx.stroke();
    ctx.strokeStyle = COLORS.grid; ctx.lineWidth = 1;
    for (let x = -((scroll % 40) + 40) % 40; x < 660; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, y + 4); ctx.lineTo(x - 14, y + 18); ctx.stroke();
    }
  }
  function backdrop(ctx) {
    ctx.fillStyle = COLORS.bg; ctx.fillRect(0, 0, 640, 400);
    ctx.strokeStyle = COLORS.grid; ctx.lineWidth = 1; ctx.globalAlpha = 0.45;
    for (let x = 0; x <= 640; x += 32) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 400); ctx.stroke(); }
    for (let y = 0; y <= 400; y += 32) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(640, y); ctx.stroke(); }
    ctx.globalAlpha = 1;
  }

  const DRAW = {
    "industrial-6"(ctx, q) {
      const g = 340, base = [320, g - 70], k = C(q[0]);
      floorLine(ctx, g, 0);
      ctx.fillStyle = COLORS.back; rrect(ctx, 280, g - 40, 80, 40, 6); ctx.fill();
      ctx.strokeStyle = COLORS.muted; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.ellipse(320, g - 40, 58, 12, 0, 0, 2 * PI); ctx.stroke();
      dot(ctx, [320 + 58 * C(q[0] + PI / 2), g - 40 + 12 * S(q[0] + PI / 2)], 5, COLORS.accent);
      seg(ctx, [320, g - 40], base, 26, COLORS.back);
      const pt = (p, len, a) => [p[0] + len * S(a) * k, p[1] - len * C(a)];
      const a1 = q[1], a2 = a1 + q[2], a3 = a2 + q[4];
      const elbow = pt(base, 100, a1), wrist = pt(elbow, 88, a2), tool = pt(wrist, 28, a3);
      seg(ctx, base, elbow, 20, COLORS.link); seg(ctx, elbow, wrist, 15, COLORS.link);
      const mid = [(elbow[0] + wrist[0]) / 2, (elbow[1] + wrist[1]) / 2];
      ctx.save(); ctx.translate(mid[0], mid[1]); ctx.rotate(Math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0]));
      ctx.strokeStyle = COLORS.accent; ctx.lineWidth = 3; ctx.beginPath();
      ctx.ellipse(0, 0, 4, 9, 0, q[3], q[3] + PI); ctx.stroke(); ctx.restore();
      seg(ctx, wrist, tool, 10, COLORS.link);
      const spread = 6 + 6 * Math.abs(C(q[5])), n = [C(a3) * k, S(a3)], len = Math.hypot(n[0], n[1]) || 1;
      const nx = n[0] / len, ny = n[1] / len, ux = S(a3) * k, uy = -C(a3);
      [-1, 1].forEach(s => seg(ctx, [tool[0] + s * spread * nx, tool[1] + s * spread * ny],
        [tool[0] + s * spread * nx + 16 * ux, tool[1] + s * spread * ny + 16 * uy], 4, COLORS.joint));
      [base, elbow, wrist].forEach(p => dot(ctx, p, 9, COLORS.joint, COLORS.bg));
      ctx.fillStyle = COLORS.accent; ctx.globalAlpha = 0.85; rrect(ctx, 470, g - 26, 44, 26, 4); ctx.fill();
      rrect(ctx, 120, g - 26, 44, 26, 4); ctx.fill(); ctx.globalAlpha = 1;
    },
    "linear-3"(ctx, q, sim) {
      const s = 88, cx = 320, cy = 205;
      const P = (x, y, z) => [cx + (x - y) * s * 0.9, cy + (x + y) * s * 0.42 - z * s];
      const bed = -0.95, top = 0.95;
      const quad = (pts, fill, stroke) => { ctx.beginPath(); pts.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]));
        ctx.closePath(); if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.stroke(); } };
      quad([P(-1.15, -1.15, bed), P(1.15, -1.15, bed), P(1.15, 1.15, bed), P(-1.15, 1.15, bed)], COLORS.grid, COLORS.floor);
      ctx.fillStyle = COLORS.accent; ctx.globalAlpha = 0.55;
      [[-0.6, 0.5], [0.55, -0.55], [0.6, 0.6]].forEach(([x, y]) =>
        quad([P(x - .12, y - .12, bed), P(x + .12, y - .12, bed), P(x + .12, y + .12, bed), P(x - .12, y + .12, bed)], COLORS.accent));
      ctx.globalAlpha = 1;
      [[-1.15, -1.15], [1.15, -1.15], [-1.15, 1.15], [1.15, 1.15]].forEach(([x, y]) => seg(ctx, P(x, y, bed), P(x, y, top), 5, COLORS.back));
      [-1.15, 1.15].forEach(y => seg(ctx, P(-1.15, y, top), P(1.15, y, top), 8, COLORS.back));
      const [x, y, z] = q, tip = P(x, y, z - 0.35);
      sim.trail.push(P(x, y, bed)); if (sim.trail.length > 240) sim.trail.shift();
      ctx.strokeStyle = COLORS.joint; ctx.lineWidth = 2; ctx.globalAlpha = 0.6; ctx.beginPath();
      sim.trail.forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.stroke(); ctx.globalAlpha = 1;
      seg(ctx, P(x, -1.15, top), P(x, 1.15, top), 12, COLORS.link);
      ctx.setLineDash([4, 5]); seg(ctx, P(x, y, bed), tip, 1.5, COLORS.muted); ctx.setLineDash([]);
      seg(ctx, P(x, y, top + 0.05), tip, 9, COLORS.link);
      dot(ctx, P(x, y, top), 11, COLORS.joint, COLORS.bg); dot(ctx, tip, 6, COLORS.accent);
      dot(ctx, P(x, y, bed), 4, COLORS.joint);
    },
    "mobile"(ctx, q, sim) {
      const r = 0.6, L = 1.0, wl = q[0], wr = q[1];
      if (sim.odo === null || wl < sim.odo.wl - 50) sim.odo = { wl, wr, x: 0, y: 0, th: 0 };
      const dl = wl - sim.odo.wl, dr = wr - sim.odo.wr, d = r * (dl + dr) / 2, th = sim.odo.th + r * (dr - dl) / L;
      sim.odo.x += d * C((sim.odo.th + th) / 2); sim.odo.y += d * S((sim.odo.th + th) / 2);
      Object.assign(sim.odo, { wl, wr, th });
      const W = 34, ox = sim.odo.x * W, oy = sim.odo.y * W;
      sim.trail.push([ox, oy]); if (sim.trail.length > 600) sim.trail.shift();
      const camX = 320 - ox, camY = 200 + oy;
      ctx.strokeStyle = COLORS.floor; ctx.lineWidth = 1;
      for (let gx = ((camX % 64) + 64) % 64; gx < 640; gx += 64) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, 400); ctx.stroke(); }
      for (let gy = ((camY % 64) + 64) % 64; gy < 400; gy += 64) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(640, gy); ctx.stroke(); }
      ctx.strokeStyle = COLORS.accent; ctx.lineWidth = 3; ctx.globalAlpha = 0.6; ctx.beginPath();
      sim.trail.forEach(([x, y], i) => i ? ctx.lineTo(camX + x, camY - y) : ctx.moveTo(camX + x, camY - y)); ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.save(); ctx.translate(320, 200); ctx.rotate(-th);
      ctx.fillStyle = COLORS.link; rrect(ctx, -46, -36, 92, 72, 16); ctx.fill();
      [[-1, wl], [1, wr]].forEach(([side, angle]) => {
        ctx.fillStyle = COLORS.back; rrect(ctx, -22, side * 40 - 9, 44, 18, 5); ctx.fill();
        ctx.strokeStyle = COLORS.bg; ctx.lineWidth = 2;
        for (let i = 0; i < 4; i++) { const sx = -20 + (((angle * 7 + i * 11) % 44) + 44) % 44;
          ctx.beginPath(); ctx.moveTo(sx, side * 40 - 8); ctx.lineTo(sx, side * 40 + 8); ctx.stroke(); }
      });
      dot(ctx, [-34, 0], 6, COLORS.back);
      ctx.fillStyle = COLORS.joint; ctx.beginPath(); ctx.moveTo(40, 0); ctx.lineTo(16, -14); ctx.lineTo(16, 14); ctx.closePath(); ctx.fill();
      dot(ctx, [0, 0], 7, COLORS.bg);
      ctx.restore();
    },
    "quadruped"(ctx, q, sim) {
      const g = 320, t = sim.t, bob = 4 * S(3 * t), bodyY = 190 + bob;
      floorLine(ctx, g, t * 55);
      const leg = (i, hx, color, width) => {
        const hip = [hx + 10 * q[i], bodyY + 12], a = q[i + 1], b = a + q[i + 2];
        const knee = [hip[0] + 62 * S(a), hip[1] + 62 * C(a)];
        const foot = [knee[0] + 66 * S(b), knee[1] + 66 * C(b)];
        seg(ctx, hip, knee, width, color); seg(ctx, knee, foot, width - 3, color);
        dot(ctx, knee, 6, COLORS.joint); dot(ctx, foot, 6, color);
        return hip;
      };
      leg(3, 420, COLORS.back, 11); leg(6, 230, COLORS.back, 11);
      ctx.fillStyle = COLORS.link; rrect(ctx, 200, bodyY - 28, 250, 52, 18); ctx.fill();
      ctx.fillStyle = COLORS.back; rrect(ctx, 446, bodyY - 26, 44, 34, 10); ctx.fill();
      dot(ctx, [478, bodyY - 12], 4, COLORS.accent);
      const h1 = leg(0, 420, COLORS.link, 13), h2 = leg(9, 230, COLORS.link, 13);
      dot(ctx, h1, 9, COLORS.joint, COLORS.bg); dot(ctx, h2, 9, COLORS.joint, COLORS.bg);
    },
    "humanoid"(ctx, q, sim) {
      const g = 350, t = sim.t, hipY = 205 + 3 * S(2.8 * t), cx = 320;
      floorLine(ctx, g, t * 45);
      const side = (o, color, w) => {
        const sh = q[o], el = q[o + 1], hp = q[o + 2], kn = q[o + 3], an = q[o + 4];
        const hip = [cx, hipY], knee = [hip[0] + 70 * S(hp), hip[1] + 70 * C(hp)];
        const shin = hp - kn, ankle = [knee[0] + 70 * S(shin), knee[1] + 70 * C(shin)];
        const fa = shin + an, toe = [ankle[0] + 26 * C(fa - shin * 0), ankle[1] - 26 * S(-an)];
        seg(ctx, hip, knee, w, color); seg(ctx, knee, ankle, w - 2, color); seg(ctx, ankle, toe, 7, color);
        const shoulder = [cx, hipY - 105], elbow = [shoulder[0] + 55 * S(sh), shoulder[1] + 55 * C(sh)];
        const fore = sh + el, hand = [elbow[0] + 50 * S(fore), elbow[1] + 50 * C(fore)];
        return () => { seg(ctx, shoulder, elbow, w - 2, color); seg(ctx, elbow, hand, w - 4, color);
          dot(ctx, elbow, 5, COLORS.joint); dot(ctx, hand, 6, color); dot(ctx, knee, 6, COLORS.joint); dot(ctx, ankle, 5, COLORS.joint); };
      };
      const backArm = side(6, COLORS.back, 13); backArm();
      ctx.fillStyle = COLORS.link; rrect(ctx, cx - 26, hipY - 118, 52, 120, 18); ctx.fill();
      const headX = cx + 2, headY = hipY - 150;
      seg(ctx, [cx, hipY - 118], [headX, headY + 10], 10, COLORS.back);
      dot(ctx, [headX, headY], 22, COLORS.link);
      dot(ctx, [headX + 12 * C(q[0]) , headY - 3], 4, COLORS.accent);
      const frontArm = side(1, COLORS.link, 15); frontArm();
      dot(ctx, [cx, hipY], 9, COLORS.joint, COLORS.bg); dot(ctx, [cx, hipY - 105], 8, COLORS.joint, COLORS.bg);
    },
    "humanoid-26"(ctx, q, sim) { drawFull(ctx, q, sim, false); },
    "humanoid-42"(ctx, q, sim) { drawFull(ctx, q, sim, true); }
  };

  /* Side view of a full-size humanoid: pitch joints drive the figure, the
     waist and head yaw shade the torso and visor, fingers curl on the hands. */
  function drawFull(ctx, q, sim, dexterous) {
    const g = 362, t = sim.t, cx = 320, A = dexterous ? 7 : 5;
    const L = { left: 4, right: 4 + A }, LEG = { left: 4 + 2 * A, right: 10 + 2 * A }, H = { left: 16 + 2 * A, right: 22 + 2 * A };
    const hipY = 196 + 3 * S(4.4 * t), wp = q[3], hip = [cx, hipY];
    floorLine(ctx, g, t * 60);
    const shoulder = [hip[0] + 112 * S(wp), hip[1] - 112 * C(wp)];
    const leg = (side, color, w) => {
      const i = LEG[side], hp = q[i + 2], kn = q[i + 3], ap = q[i + 4], thigh = -hp, shin = thigh - kn;
      const knee = [hip[0] + 78 * S(thigh), hip[1] + 78 * C(thigh)];
      const ankle = [knee[0] + 76 * S(shin), knee[1] + 76 * C(shin)];
      const foot = shin + ap, heel = [ankle[0] - 10 * C(foot), ankle[1] + 10 * S(foot) + 6], toe = [ankle[0] + 30 * C(foot), ankle[1] - 30 * S(foot) + 6];
      seg(ctx, hip, knee, w, color); seg(ctx, knee, ankle, w - 2, color); seg(ctx, heel, toe, 8, color);
      dot(ctx, knee, 7, COLORS.joint); dot(ctx, ankle, 5, COLORS.joint);
    };
    const arm = (side, color, w) => {
      const i = L[side], up = q[i] + wp, fore = up + q[i + 3];   // elbow flexion lifts the forearm
      const elbow = [shoulder[0] + 66 * S(up), shoulder[1] + 66 * C(up)];
      const wrist = [elbow[0] + 60 * S(fore), elbow[1] + 60 * C(fore)];
      seg(ctx, shoulder, elbow, w, color); seg(ctx, elbow, wrist, w - 3, color); dot(ctx, elbow, 6, COLORS.joint);
      if (!dexterous) { dot(ctx, wrist, 7, color); return; }
      const palm = fore + q[i + 5], tip = [wrist[0] + 22 * S(palm), wrist[1] + 22 * C(palm)];
      seg(ctx, wrist, tip, 13, color); dot(ctx, wrist, 4, COLORS.joint);
      const h = H[side];
      [1, 2, 3, 4, 5].forEach(k => {                    // thumb_flex + four fingers curl
        const curl = q[h + k], a1 = palm + (k - 3) * 0.16, a2 = a1 - 0.9 * curl;
        const m = [tip[0] + 13 * S(a1), tip[1] + 13 * C(a1)], e = [m[0] + 11 * S(a2), m[1] + 11 * C(a2)];
        seg(ctx, tip, m, 4, color); seg(ctx, m, e, 3.5, color);
      });
    };
    leg("right", COLORS.back, 15); arm("right", COLORS.back, 13);
    ctx.save(); ctx.translate(hip[0], hip[1]); ctx.rotate(wp);
    ctx.fillStyle = COLORS.back; rrect(ctx, -24, -22, 48, 30, 10); ctx.fill();                       // pelvis
    ctx.fillStyle = COLORS.link; const tw = 30 + 8 * C(q[2]); rrect(ctx, -tw, -128, 2 * tw, 104, 20); ctx.fill(); // torso, yaw-shaded
    ctx.fillStyle = COLORS.back; rrect(ctx, -10, -146, 20, 22, 6); ctx.fill();                       // neck
    ctx.translate(0, -166); ctx.rotate(q[1]);
    ctx.fillStyle = COLORS.link; rrect(ctx, -22, -24, 44, 46, 16); ctx.fill();                       // head
    ctx.fillStyle = COLORS.accent; rrect(ctx, 4 + 8 * S(q[0]), -8, 16, 10, 4); ctx.fill();           // visor follows head yaw
    ctx.restore();
    leg("left", COLORS.link, 17); arm("left", COLORS.link, 15);
    dot(ctx, hip, 9, COLORS.joint, COLORS.bg); dot(ctx, shoulder, 9, COLORS.joint, COLORS.bg);
  }

  /* ---------- simulation controller ---------- */
  const STEP = 0.02; // 20 ms virtual tick, the SDK default step_ns
  class Sim {
    constructor(canvas, name, opts = {}) {
      this.canvas = canvas; this.ctx = canvas.getContext("2d"); this.opts = opts;
      this.rate = 1; this.visible = true; this.onUpdate = opts.onUpdate || (() => {});
      this.setProfile(name);
    }
    setProfile(name) { this.name = name; this.profile = BY_NAME[name]; this.reset(); }
    reset() {
      this.t = 0; this.ticks = 0; this.stopped = false; this.trail = []; this.odo = null; this.frozen = null;
      this.running = !!this.opts.autoplay && !reduceMotion; this.render(); this.onUpdate(this, "reset");
    }
    play() { if (!this.stopped) { this.running = true; this.onUpdate(this, "play"); } }
    pause() { if (this.running) { this.running = false; this.onUpdate(this, "pause"); } }
    stop() { this.stopped = true; this.running = false; this.frozen = MOTION[this.name](this.t); this.onUpdate(this, "stop"); this.render(); }
    reject() { this.onUpdate(this, "reject"); this.stop(); }
    positions() { return this.frozen || MOTION[this.name](this.t); }
    velocities() { return this.stopped || !this.running ? this.profile.joints.map(() => 0) : velocities(this.name, this.t); }
    advance(dt) {
      if (!this.running || this.stopped || !this.visible) return;
      const before = Math.floor(this.t / STEP);
      this.t += Math.min(dt, 0.1) * this.rate;
      if (this.opts.loop && this.t > this.opts.loop) { this.t = 0; this.trail = []; this.odo = null; }
      this.ticks += Math.max(0, Math.floor(this.t / STEP) - before);
      this.render();
    }
    render() {
      const c = this.canvas, dpr = Math.min(2, devicePixelRatio || 1);
      const w = c.clientWidth || 640, h = c.clientHeight || 400;
      if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
      const s = Math.min(w / 640, h / 400), ctx = this.ctx;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.fillStyle = COLORS.bg; ctx.fillRect(0, 0, w, h);
      ctx.setTransform(dpr * s, 0, 0, dpr * s, dpr * (w - 640 * s) / 2, dpr * (h - 400 * s) / 2);
      backdrop(ctx); DRAW[this.name](ctx, this.positions(), this);
      if (this.opts.hud !== false) {
        ctx.font = "600 13px ui-monospace, SFMono-Regular, Menlo, monospace"; ctx.fillStyle = COLORS.muted;
        ctx.fillText(`${this.name}  ·  ${T.tick} ${this.ticks}  ·  t=${this.t.toFixed(2)} s`, 16, 26);
        ctx.fillText("SIL · physical_release_allowed = false", 16, 386);
      }
      if (this.stopped) {
        ctx.fillStyle = COLORS.stop; rrect(ctx, 470, 12, 156, 30, 8); ctx.fill();
        ctx.fillStyle = "#fff"; ctx.font = "700 13px ui-monospace, Menlo, monospace"; ctx.fillText("■ STOP LATCHED", 486, 32);
      }
    }
  }

  const sims = [];
  let last = null;
  function frame(now) {
    const dt = last === null ? 0 : (now - last) / 1000; last = now;
    sims.forEach(s => s.advance(dt));
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
  const io = "IntersectionObserver" in window ? new IntersectionObserver(entries => entries.forEach(e => {
    const sim = sims.find(s => s.canvas === e.target); if (sim) sim.visible = e.isIntersecting; })) : null;
  function register(sim) { sims.push(sim); if (io) io.observe(sim.canvas); return sim; }
  addEventListener("resize", () => sims.forEach(s => s.render()));

  /* ---------- home: hero cycle + gallery ---------- */
  const hero = document.getElementById("hero-sim");
  if (hero) {
    const label = document.getElementById("hero-sim-label");
    const order = PROFILES.map(p => p.name); let index = 0;
    const sim = register(new Sim(hero, order[0], { autoplay: true, hud: false }));
    const show = () => { if (label) label.textContent = BY_NAME[order[index]].title[LANG]; };
    show();
    if (!reduceMotion) setInterval(() => { index = (index + 1) % order.length; sim.setProfile(order[index]); show(); }, 7000);
  }
  document.querySelectorAll("canvas[data-mini]").forEach(c => register(new Sim(c, c.dataset.mini, { autoplay: true, hud: false, loop: 120 })));

  /* ---------- simulator page ---------- */
  const main = document.getElementById("sim-canvas");
  if (!main) return;
  const $ = id => document.getElementById(id);
  const status = $("sim-status"), log = $("sim-log"), table = $("sim-joints"), rate = $("sim-rate");
  const tabs = [...document.querySelectorAll("[data-profile]")];
  function addLog(text, kind) {
    const li = document.createElement("li"); if (kind) li.className = kind;
    li.textContent = `[${T.tick} ${sim.ticks}] ${text}`; log.prepend(li);
    while (log.children.length > 40) log.lastChild.remove();
  }
  function buildTable() {
    table.replaceChildren();
    sim.profile.joints.forEach(([name, lo, hi, vmax]) => {
      const tr = document.createElement("tr");
      tr.innerHTML = '<th scope="row"><span class="jn"></span><span class="lim"></span></th><td><span class="meter"><span class="zero"></span><span class="mark"></span></span></td><td class="num pos"></td><td class="num vel"></td>';
      tr.querySelector(".jn").textContent = name;
      tr.querySelector(".zero").style.left = `${(-lo) / (hi - lo) * 100}%`;
      tr.querySelector(".lim").textContent = `[${lo}, ${hi}] · ${vmax}/s`;
      table.append(tr);
    });
    $("sim-title").textContent = sim.profile.title[LANG];
    $("sim-summary").textContent = sim.profile.summary[LANG];
    $("sim-meta").textContent = `${sim.profile.joints.length} joints · ${sim.profile.unit} · --profile ${sim.name}`;
    $("sim-cmd").textContent = `vbrobot-community run plugins/waypoint-planner --trust-local --profile ${sim.name} --ticks 50 --seed 42`;
  }
  function refresh() {
    const q = sim.positions(), v = sim.velocities();
    [...table.rows].forEach((row, i) => {
      const [, lo, hi, vmax] = sim.profile.joints[i];
      row.querySelector(".mark").style.left = `${(q[i] - lo) / (hi - lo) * 100}%`;
      row.querySelector(".pos").textContent = q[i].toFixed(3);
      row.querySelector(".vel").textContent = v[i].toFixed(3);
      const near = Math.abs(v[i]) > 0.9 * vmax || q[i] - lo < 0.05 * (hi - lo) || hi - q[i] < 0.05 * (hi - lo);
      row.classList.toggle("near", near); row.title = near ? T.near : "";
    });
    status.textContent = sim.stopped ? T.stopped : sim.running ? T.running : sim.t > 0 ? T.paused : T.ready;
    status.dataset.state = sim.stopped ? "stop" : sim.running ? "run" : "idle";
    $("sim-play").disabled = sim.stopped || sim.running; $("sim-pause").disabled = !sim.running;
    $("sim-stop").disabled = sim.stopped; $("sim-violate").disabled = sim.stopped;
  }
  let sim;
  sim = register(new Sim(main, PROFILES[0].name, { onUpdate: (s, ev) => {
    sim = s;
    if (ev === "reset") { buildTable(); if (log) { log.replaceChildren(); addLog(T.newSession); } }
    if (ev === "play") addLog(T.started);
    if (ev === "pause") addLog(T.pausedLog);
    if (ev === "reject") addLog(`${T.violation} → ValueError: ${T.rejected}`, "bad");
    if (ev === "stop") addLog(T.stopLog, "bad");
    refresh();
  } }));
  const origAdvance = sim.advance.bind(sim); let acc = 0;
  sim.advance = dt => { origAdvance(dt); acc += dt; if (acc > 0.1) { acc = 0; refresh(); } };
  function select(name, focus) {
    tabs.forEach(t => { const on = t.dataset.profile === name; t.setAttribute("aria-selected", String(on)); t.tabIndex = on ? 0 : -1; if (on && focus) t.focus(); });
    sim.setProfile(name);
    if (history.replaceState) history.replaceState(null, "", "#p-" + name);
  }
  tabs.forEach((t, i) => {
    t.addEventListener("click", () => select(t.dataset.profile));
    t.addEventListener("keydown", e => {
      const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (d) { e.preventDefault(); select(tabs[(i + d + tabs.length) % tabs.length].dataset.profile, true); }
    });
  });
  $("sim-play").addEventListener("click", () => sim.play());
  $("sim-pause").addEventListener("click", () => sim.pause());
  $("sim-stop").addEventListener("click", () => sim.stop());
  $("sim-reset").addEventListener("click", () => sim.reset());
  $("sim-violate").addEventListener("click", () => sim.reject());
  rate.addEventListener("input", () => { sim.rate = Number(rate.value); $("sim-rate-out").textContent = `${rate.value}×`; });
  const fromHash = location.hash.replace(/^#p-/, "");
  select(BY_NAME[fromHash] ? fromHash : PROFILES[0].name);

  const rec = $("sim-record"), recOut = $("sim-record-out");
  rec.addEventListener("click", () => {
    if (!main.captureStream || !window.MediaRecorder) { recOut.textContent = T.noRecord; return; }
    const type = ["video/webm;codecs=vp9", "video/webm", "video/mp4"].find(t => MediaRecorder.isTypeSupported(t));
    if (!type) { recOut.textContent = T.noRecord; return; }
    const chunks = [], recorder = new MediaRecorder(main.captureStream(30), { mimeType: type });
    recorder.ondataavailable = e => e.data.size && chunks.push(e.data);
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type }), a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = `vbrobot-${sim.name}.${type.includes("mp4") ? "mp4" : "webm"}`;
      a.textContent = `${T.recorded} (${(blob.size / 1024).toFixed(0)} KB)`; a.className = "btn ghost";
      recOut.replaceChildren(a); rec.disabled = false;
    };
    rec.disabled = true; recOut.textContent = T.recording; sim.play(); recorder.start();
    setTimeout(() => recorder.state !== "inactive" && recorder.stop(), 8000);
  });
})();
