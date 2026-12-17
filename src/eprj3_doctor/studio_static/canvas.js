/* ═══════════════════════════════════════════════════════════════════════
 * EPRJ3 Doctor Studio — PCB Canvas 2D 渲染引擎（零依赖 ES module）
 *
 * 坐标变换契约（STUDIO_GUIDE.md）：
 *   世界坐标系 = PCB 工程坐标（毫米，X 向右，Y 向上）。
 *   屏幕坐标系 = Canvas 像素（X 向右，Y 向下）→ 必须翻转 Y。
 *
 *   正变换（世界 → 屏幕，W/H 为画布 CSS 尺寸，view = {scale, cx, cy}）：
 *     sx = W/2 + (x_mm - view.cx) * view.scale
 *     sy = H/2 - (y_mm - view.cy) * view.scale        ← Y 翻转
 *   逆变换（屏幕 → 世界）：
 *     x_mm = view.cx + (sx - W/2) / view.scale
 *     y_mm = view.cy + (H/2 - sy) / view.scale
 *
 *   单位：IR 已归一化为 *_mm（原始 mil，1mil = 0.0254mm），前端只用 mm。
 *   旋转：ARC 扫掠角 angle 为度、世界系逆时针为正；屏幕角 = -世界角，
 *         故 ctx.arc(..., -a0, -a1, /* anticlockwise *\/ sweep > 0)。
 *   镜像：器件位于底层(layer_id=2)时 IR 坐标已是板级绝对坐标，无需再镜像；
 *         焊盘中心 center_x_mm/center_y_mm 同为绝对坐标，直接绘制。
 *   双画布对比：两个 PcbCanvas 共享同一个 view 对象（统一工程坐标系），
 *         同步缩放/平移，禁止各自独立适配掩盖真实偏移。
 * ═══════════════════════════════════════════════════════════════════════ */

export const MM_PER_MIL = 0.0254;

/** 图层 ID → 名称/颜色（嘉立创专业版约定；仅对 IR 实际存在的层生成开关）。 */
const LAYER_META = {
  1:  { name: '顶层铜',   color: '#e05252' },
  2:  { name: '底层铜',   color: '#4f7fd9' },
  3:  { name: '顶层丝印', color: '#e8e8e8' },
  4:  { name: '底层丝印', color: '#cfd6e4' },
  11: { name: '板框层',   color: '#d9a441' },
  12: { name: '多层焊盘', color: '#c9c9c9' },
};
const INNER_PALETTE = ['#7fb069', '#c77dff', '#5bc0eb', '#f4a259', '#8d99ae', '#e07be0', '#66d9c2', '#d4d46a'];

export function layerInfo(id) {
  if (LAYER_META[id]) return { id, ...LAYER_META[id] };
  // 其余内层/机械层：按实际存在显示，不虚构不存在的层
  const color = INNER_PALETTE[Math.abs(id) % INNER_PALETTE.length];
  return { id, name: `图层 ${id}（内层/机械）`, color };
}

const num = (v, d = 0) => (typeof v === 'number' && isFinite(v) ? v : d);
const finiteNum = v => typeof v === 'number' && Number.isFinite(v);

/** IR 的 bbox_mm 为 [min_x, min_y, max_x, max_y]（全局世界坐标，mm）。 */
function bboxFromArray(value) {
  if (!Array.isArray(value) || value.length < 4) return null;
  const [x0, y0, x1, y1] = value;
  if (![x0, y0, x1, y1].every(finiteNum) || x1 < x0 || y1 < y0) return null;
  return { x0, y0, x1, y1 };
}

function bboxOfPoints(points) {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of points) {
    x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]);
    y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]);
  }
  if (![x0, y0, x1, y1].every(finiteNum)) return null;
  return { x0, y0, x1, y1 };
}

/**
 * 把焊盘 IR 归一为可绘制、可命中、可裁剪的统一几何。
 *
 * 原生 POLYGON 的 width_mm/height_mm 为 null（不是 0）：
 * - 线性多边形优先用 polygon_points_mm（已是全局 mm 坐标，不再套器件旋转）；
 * - POLYGON 的 CIRCLE path 用 circle_mm（缺失时从真实 bbox_mm 推导）；
 * - 裁剪/命中外框优先用有限且非空的 bbox_mm，缺失时才从真实几何求 bbox；
 * - RECT/OVAL/ELLIPSE 等尺寸型焊盘保持原中心 + 宽高路径。
 * 无法得到真实几何时返回 invalid，绝不把 null 宽高退化为 1px 焊盘。
 */
export function padGeometry(pad) {
  const shape = String(pad.shape || 'RECT').toUpperCase();
  const geometryType = String(pad.geometry_type || '').toLowerCase();
  const isPolygonPath = geometryType === 'polygon' || (shape === 'POLYGON' && Array.isArray(pad.polygon_points_mm));
  const isCirclePath = geometryType === 'circle' || (shape === 'POLYGON' && Array.isArray(pad.circle_mm));

  if (isPolygonPath) {
    const raw = Array.isArray(pad.polygon_points_mm) ? pad.polygon_points_mm : [];
    const pointsValid = raw.length >= 3 && raw.every(pt =>
      Array.isArray(pt) && pt.length >= 2 && finiteNum(pt[0]) && finiteNum(pt[1]));
    if (!pointsValid) return { kind: 'invalid', bbox: null };
    const points = raw.map(pt => [pt[0], pt[1]]);
    let bbox = bboxFromArray(pad.bbox_mm);
    if (!bbox || bbox.x1 <= bbox.x0 || bbox.y1 <= bbox.y0) bbox = bboxOfPoints(points);
    if (!bbox || bbox.x1 <= bbox.x0 || bbox.y1 <= bbox.y0) return { kind: 'invalid', bbox: null };
    return { kind: 'polygon', points, bbox, closed: pad.closed !== false };
  }

  if (isCirclePath) {
    let cx = null, cy = null, r = null;
    if (Array.isArray(pad.circle_mm) && pad.circle_mm.length >= 3 &&
        finiteNum(pad.circle_mm[0]) && finiteNum(pad.circle_mm[1]) && finiteNum(pad.circle_mm[2]) &&
        pad.circle_mm[2] > 0) {
      [cx, cy, r] = pad.circle_mm;
    }
    let bbox = bboxFromArray(pad.bbox_mm);
    if (r === null && bbox && bbox.x1 > bbox.x0 && bbox.y1 > bbox.y0) {
      cx = (bbox.x0 + bbox.x1) / 2;
      cy = (bbox.y0 + bbox.y1) / 2;
      const rx = (bbox.x1 - bbox.x0) / 2, ry = (bbox.y1 - bbox.y0) / 2;
      if (Math.abs(rx - ry) <= 1e-9 * Math.max(1, rx, ry)) {
        r = rx;
      } else {
        return { kind: 'ellipse', cx, cy, rx, ry, bbox };
      }
    }
    if (cx === null || cy === null || r === null || r <= 0) return { kind: 'invalid', bbox: null };
    if (!bbox || bbox.x1 <= bbox.x0 || bbox.y1 <= bbox.y0) {
      bbox = { x0: cx - r, y0: cy - r, x1: cx + r, y1: cy + r };
    }
    return { kind: 'circle', cx, cy, r, bbox };
  }

  // 尺寸型焊盘：只有真实有限数值才参与尺寸计算；null/缺失不走 num()→0。
  let w = finiteNum(pad.width_mm) && pad.width_mm >= 0 ? pad.width_mm : null;
  let h = finiteNum(pad.height_mm) && pad.height_mm >= 0 ? pad.height_mm : null;
  let cx = finiteNum(pad.center_x_mm) ? pad.center_x_mm : null;
  let cy = finiteNum(pad.center_y_mm) ? pad.center_y_mm : null;
  if (cx === null || cy === null || w === null || h === null) {
    // 兼容只带真实 bbox_mm 的原生形状：从外接框推回几何，不伪造 0 尺寸。
    const bb = bboxFromArray(pad.bbox_mm);
    if (!bb || bb.x1 <= bb.x0 || bb.y1 <= bb.y0) return { kind: 'invalid', bbox: null };
    cx = (bb.x0 + bb.x1) / 2; cy = (bb.y0 + bb.y1) / 2;
    w = bb.x1 - bb.x0; h = bb.y1 - bb.y0;
    if (shape === 'RECT') return { kind: 'rect', cx, cy, halfW: w / 2, halfH: h / 2, bbox: bb };
    return { kind: 'ellipse', cx, cy, rx: w / 2, ry: h / 2, bbox: bb };
  }
  const bbox = { x0: cx - w / 2, y0: cy - h / 2, x1: cx + w / 2, y1: cy + h / 2 };
  if (shape === 'RECT') return { kind: 'rect', cx, cy, halfW: w / 2, halfH: h / 2, bbox };
  return { kind: 'ellipse', cx, cy, rx: w / 2, ry: h / 2, bbox };
}

/** 由焊盘推导器件包围盒（契约：无精确 courtyard IR）。 */
function componentBBox(comp, pads) {
  if (!pads.length) {
    const x = num(comp.x_mm), y = num(comp.y_mm);
    return { x0: x - 0.6, y0: y - 0.6, x1: x + 0.6, y1: y + 0.6, derived: false };
  }
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const p of pads) {
    // 原生几何的 bbox 已是全局真实范围，直接并入；再套器件旋转会放大/错位。
    // 尺寸型焊盘沿用原有按器件角度保守扩展，避免改变既有板的外观语义。
    if (p._geom && (p._geom.kind === 'polygon' || p._geom.kind === 'circle' || !finiteNum(p.width_mm) || !finiteNum(p.height_mm))) {
      if (p._bbox) {
        x0 = Math.min(x0, p._bbox.x0); y0 = Math.min(y0, p._bbox.y0);
        x1 = Math.max(x1, p._bbox.x1); y1 = Math.max(y1, p._bbox.y1);
      }
      continue;
    }
    const hw = num(p.width_mm) / 2, hh = num(p.height_mm) / 2;
    // 器件 angle≠0 时尺寸型焊盘外接框按旋转角扩展（保守包围，标注非精确装配外形）
    const a = (num(comp.angle) * Math.PI) / 180;
    const ca = Math.abs(Math.cos(a)), sa = Math.abs(Math.sin(a));
    const ew = hw * ca + hh * sa, eh = hw * sa + hh * ca;
    x0 = Math.min(x0, p.center_x_mm - ew); x1 = Math.max(x1, p.center_x_mm + ew);
    y0 = Math.min(y0, p.center_y_mm - eh); y1 = Math.max(y1, p.center_y_mm + eh);
  }
  if (![x0, y0, x1, y1].every(finiteNum)) {
    const x = num(comp.x_mm), y = num(comp.y_mm);
    return { x0: x - 0.6, y0: y - 0.6, x1: x + 0.6, y1: y + 0.6, derived: false };
  }
  return { x0, y0, x1, y1, derived: true };
}

/** ARC 走线几何：由起点/终点/扫掠角求圆心、半径、起止角（世界系）。 */
function arcGeometry(t) {
  const sx = num(t.start_x_mm), sy = num(t.start_y_mm);
  const ex = num(t.end_x_mm), ey = num(t.end_y_mm);
  const sweepDeg = num(t.angle);
  const c = Math.hypot(ex - sx, ey - sy);
  if (c < 1e-9 || Math.abs(sweepDeg) < 1e-6) return null; // 退化为直线
  const sweep = (Math.max(-359.9, Math.min(359.9, sweepDeg)) * Math.PI) / 180;
  const r = Math.abs(c / (2 * Math.sin(sweep / 2)));
  const mx = (sx + ex) / 2, my = (sy + ey) / 2;
  const ux = (ex - sx) / c, uy = (ey - sy) / c;
  const nx = -uy, ny = ux; // 弦方向左法线
  const d = (c / 2) / Math.tan(sweep / 2); // 带符号：>180° 时自动落到右侧
  const cx = mx + nx * d, cy = my + ny * d;
  return { cx, cy, r, a0: Math.atan2(sy - cy, sx - cx), a1: Math.atan2(ey - cy, ex - cx), sweep };
}

/**
 * 从 IR 构建可渲染场景（含视口裁剪用包围盒 + 均匀网格空间索引）。
 * @param {object} ir  before/after 完整 IR
 * @param {string|null} boardUuid  当前板卡（null = 不过滤）
 */
export function buildScene(ir, boardUuid) {
  const pcb = (ir && ir.pcb) || {};
  const docs = (pcb.documents || []).filter(d => !boardUuid || d.board_uuid === boardUuid);
  const titles = new Set(docs.map(d => d.title));
  const docUuids = new Set(docs.map(d => d.uuid).filter(id => id != null));
  const comps = (pcb.components || []).filter(c => !boardUuid || c.board_uuid === boardUuid);
  const compById = new Map(comps.map(c => [c.id, c]));
  // 独立焊盘没有器件归属，但属于某块板/PCB 文档；作用域判定必须独立于 compById。
  const padInBoard = p => {
    if (!boardUuid) return true;
    if (p.board_uuid != null) return p.board_uuid === boardUuid;
    if (p.pcb_uuid != null) return docUuids.has(p.pcb_uuid);
    if (p.pcb != null) return titles.has(p.pcb);
    return false;
  };
  const pads = (pcb.pads || []).filter(p => {
    const boundPad = p.component_id != null && compById.has(p.component_id);
    const standalonePad = p.component_id == null && p.source === 'standalone';
    return (boundPad || standalonePad) && padInBoard(p);
  });
  const padsByComp = new Map();
  for (const p of pads) {
    if (p.component_id == null) continue;
    if (!padsByComp.has(p.component_id)) padsByComp.set(p.component_id, []);
    padsByComp.get(p.component_id).push(p);
  }
  const inBoard = o => !boardUuid || titles.has(o.pcb);
  const tracks = (pcb.tracks || []).filter(inBoard);
  const outlines = (pcb.board_outlines || []).filter(inBoard);
  const silks = (pcb.silkscreens || []).filter(inBoard);

  // ── 预计算包围盒 ──
  for (const p of pads) {
    p._geom = padGeometry(p);
    p._bbox = p._geom.bbox;
  }
  for (const t of tracks) {
    if (t.type === 'VIA') {
      const r = num(t.via_diameter_mm, num(t.hole_diameter_mm)) / 2;
      t._bbox = { x0: t.center_x_mm - r, y0: t.center_y_mm - r, x1: t.center_x_mm + r, y1: t.center_y_mm + r };
    } else {
      const w = num(t.width_mm) / 2;
      t._arc = t.type === 'ARC' ? arcGeometry(t) : null;
      if (t._arc) {
        // 弧包围盒：圆心±半径（保守，足够裁剪用）
        t._bbox = { x0: t._arc.cx - t._arc.r - w, y0: t._arc.cy - t._arc.r - w, x1: t._arc.cx + t._arc.r + w, y1: t._arc.cy + t._arc.r + w };
      } else {
        t._bbox = {
          x0: Math.min(num(t.start_x_mm), num(t.end_x_mm)) - w, y0: Math.min(num(t.start_y_mm), num(t.end_y_mm)) - w,
          x1: Math.max(num(t.start_x_mm), num(t.end_x_mm)) + w, y1: Math.max(num(t.start_y_mm), num(t.end_y_mm)) + w,
        };
      }
    }
  }
  const compItems = comps.map(c => {
    const bbox = componentBBox(c, padsByComp.get(c.id) || []);
    const nets = [...new Set((padsByComp.get(c.id) || []).map(p => p.net_name).filter(Boolean))];
    return { comp: c, bbox, nets, pads: padsByComp.get(c.id) || [] };
  });
  const compItemById = new Map(compItems.map(ci => [ci.comp.id, ci]));
  for (const s of silks) {
    const x = num(s.x_mm), y = num(s.y_mm);
    s._bbox = (s.min_x_mm != null && s.max_x_mm != null)
      ? { x0: num(s.min_x_mm, x - 1), y0: num(s.min_y_mm, y - 0.5), x1: num(s.max_x_mm, x + 1), y1: num(s.max_y_mm, y + 0.5) }
      : { x0: x - 1, y0: y - 0.5, x1: x + 1, y1: y + 0.5 };
  }
  for (const o of outlines) {
    o._bbox = { x0: num(o.min_x_mm), y0: num(o.min_y_mm), x1: num(o.max_x_mm), y1: num(o.max_y_mm) };
  }

  // ── 场景总包围盒 ──
  let b = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
  const eat = bb => { b.x0 = Math.min(b.x0, bb.x0); b.y0 = Math.min(b.y0, bb.y0); b.x1 = Math.max(b.x1, bb.x1); b.y1 = Math.max(b.y1, bb.y1); };
  outlines.forEach(o => eat(o._bbox));
  pads.forEach(p => { if (p._bbox) eat(p._bbox); });
  compItems.forEach(ci => eat(ci.bbox));
  tracks.forEach(t => eat(t._bbox));
  silks.forEach(s => eat(s._bbox));
  if (!isFinite(b.x0)) b = { x0: 0, y0: 0, x1: 40, y1: 25 };

  // ── 图层集合（仅 IR 实际出现的 layer_id）──
  const layerCounts = new Map();
  const bump = id => { if (id != null) layerCounts.set(id, (layerCounts.get(id) || 0) + 1); };
  comps.forEach(c => bump(c.layer_id));
  pads.forEach(p => bump(p.layer_id));
  tracks.forEach(t => bump(t.layer_id));
  silks.forEach(s => bump(s.layer_id));
  if (outlines.length) bump(11);

  // ── 均匀网格空间索引（命中测试用；大工程 O(1) 邻域查询）──
  const CELL = 4; // mm
  const grid = new Map();
  const insert = (kind, obj, bbox, prio) => {
    if (!bbox || ![bbox.x0, bbox.y0, bbox.x1, bbox.y1].every(finiteNum)) return;
    const item = { kind, obj, bbox, prio };
    for (let ix = Math.floor(bbox.x0 / CELL); ix <= Math.floor(bbox.x1 / CELL); ix++) {
      for (let iy = Math.floor(bbox.y0 / CELL); iy <= Math.floor(bbox.y1 / CELL); iy++) {
        const k = ix + ',' + iy;
        if (!grid.has(k)) grid.set(k, []);
        grid.get(k).push(item);
      }
    }
  };
  pads.forEach(p => { if (p._bbox) insert('pad', p, p._bbox, 40); });
  tracks.forEach(t => insert('track', t, t._bbox, 30));
  compItems.forEach(ci => insert('component', ci, ci.bbox, 20));
  silks.forEach(s => insert('silk', s, s._bbox, 10));
  outlines.forEach(o => insert('outline', o, o._bbox, 5));

  return { ir, boardUuid, docs, comps, compItemById, pads, tracks, outlines, silks, bounds: b, layerCounts, grid, CELL };
}

/* ── 几何命中辅助 ── */
function distToSeg(px, py, x0, y0, x1, y1) {
  const dx = x1 - x0, dy = y1 - y0;
  const L2 = dx * dx + dy * dy;
  const t = L2 ? Math.max(0, Math.min(1, ((px - x0) * dx + (py - y0) * dy) / L2)) : 0;
  return Math.hypot(px - (x0 + t * dx), py - (y0 + t * dy));
}
function inArcSpan(a, a0, sweep) {
  const TAU = Math.PI * 2;
  const rel = sweep > 0 ? ((a - a0) % TAU + TAU) % TAU : ((a0 - a) % TAU + TAU) % TAU;
  return rel <= Math.abs(sweep) + 1e-6;
}
function pointInPoly(x, y, pts) {
  let inside = false;
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
    const [xi, yi] = pts[i], [xj, yj] = pts[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

const SEL_COLOR = '#2dd4bf';

export class PcbCanvas {
  /**
   * @param {HTMLCanvasElement} canvas
   * @param {object} view 共享视图 {scale(px/mm), cx, cy(mm)}（双画布同步的关键）
   * @param {object} opts 由 app 持续更新：{visibleLayers:Set, netName, selectionIds:Set,
   *                      hoverId, overlays:{ghosts,arrows,rings,marks}, settings:{...}}
   */
  constructor(canvas, view, opts) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.view = view;
    this.opts = opts;
    this.scene = null;
    this.cssW = 0; this.cssH = 0; this.dpr = 1;
    this.cursorWorld = null;
    this.drag = null; this.boxRect = null;
    this.onSelect = null; this.onHover = null; this.onCursor = null; this.onViewChange = null;
    this.tooltipFor = null;
    this.tipEl = null;
    this._bindEvents();
    const wrap = canvas.parentElement;
    this._ro = new ResizeObserver(() => this.resize());
    this._ro.observe(wrap);
    this.resize();
  }

  setScene(scene) { this.scene = scene; this.draw(); }

  resize() {
    const wrap = this.canvas.parentElement;
    const w = wrap.clientWidth, h = wrap.clientHeight;
    if (w < 2 || h < 2) { this.cssW = 0; this.cssH = 0; return; }
    this.dpr = window.devicePixelRatio || 1;
    this.cssW = w; this.cssH = h;
    this.canvas.width = Math.round(w * this.dpr);
    this.canvas.height = Math.round(h * this.dpr);
    this.draw();
  }

  /* ── 坐标变换（见文件头契约注释）── */
  sx(x) { return this.cssW / 2 + (x - this.view.cx) * this.view.scale; }
  sy(y) { return this.cssH / 2 - (y - this.view.cy) * this.view.scale; }
  wx(sx) { return this.view.cx + (sx - this.cssW / 2) / this.view.scale; }
  wy(sy) { return this.view.cy + (this.cssH / 2 - sy) / this.view.scale; }

  /** 适配视图：把 bounds 装入当前画布（共享 view → 双画布同步）。 */
  fit(bounds, margin = 44) {
    if (!this.cssW || !this.cssH) return;
    const bw = Math.max(bounds.x1 - bounds.x0, 0.5), bh = Math.max(bounds.y1 - bounds.y0, 0.5);
    const s = Math.min((this.cssW - margin * 2) / bw, (this.cssH - margin * 2) / bh);
    this.view.scale = Math.max(0.05, Math.min(5000, s));
    this.view.fitScale = this.view.scale;
    this.view.cx = (bounds.x0 + bounds.x1) / 2;
    this.view.cy = (bounds.y0 + bounds.y1) / 2;
    this.onViewChange && this.onViewChange();
  }

  zoomAt(factor, sxPx, syPx) {
    const v = this.view;
    const wx = this.wx(sxPx), wy = this.wy(syPx);
    v.scale = Math.max(0.05, Math.min(5000, v.scale * factor));
    // 保持指针下的世界点不动
    v.cx = wx - (sxPx - this.cssW / 2) / v.scale;
    v.cy = wy - (this.cssH / 2 - syPx) / v.scale;
    this.onViewChange && this.onViewChange();
  }

  panPx(dxPx, dyPx) {
    this.view.cx -= dxPx / this.view.scale;
    this.view.cy += dyPx / this.view.scale; // Y 翻转
    this.onViewChange && this.onViewChange();
  }

  /** 聚焦世界坐标（点击错误/差异联动）：保证目标可见，必要时放大。 */
  focus(x, y, spanMm = 6) {
    const v = this.view;
    v.cx = x; v.cy = y;
    const need = Math.min(this.cssW || 600, this.cssH || 400) / (spanMm * 2.4);
    if (v.scale < need) v.scale = Math.min(5000, need);
    this.onViewChange && this.onViewChange();
  }

  viewRect() {
    const hw = this.cssW / 2 / this.view.scale, hh = this.cssH / 2 / this.view.scale;
    return { x0: this.view.cx - hw, y0: this.view.cy - hh, x1: this.view.cx + hw, y1: this.view.cy + hh };
  }

  /* ── 命中测试（空间索引邻域 + 精确几何）── */
  hitTest(wx, wy) {
    const sc = this.scene;
    if (!sc) return null;
    const k = Math.floor(wx / sc.CELL) + ',' + Math.floor(wy / sc.CELL);
    const items = sc.grid.get(k) || [];
    const tol = Math.max(0.08, 2.5 / this.view.scale); // 屏幕 2.5px 容差
    let best = null;
    const vis = id => this.opts.visibleLayers.has(id);
    for (const it of items) {
      const o = it.obj;
      let hit = false;
      if (it.kind === 'pad') {
        if (!vis(o.layer_id)) continue;
        const g = o._geom;
        if (!g || g.kind === 'invalid') continue;
        if (g.kind === 'polygon') {
          const pts = g.points;
          hit = pointInPoly(wx, wy, pts);
          if (!hit) {
            for (let i = 0; i < pts.length; i++) {
              const a = pts[i], b = pts[(i + 1) % pts.length];
              if (distToSeg(wx, wy, a[0], a[1], b[0], b[1]) <= tol) { hit = true; break; }
            }
          }
        } else if (g.kind === 'circle') {
          hit = Math.hypot(wx - g.cx, wy - g.cy) <= g.r + tol;
        } else if (g.kind === 'rect') {
          const dx = Math.abs(wx - g.cx), dy = Math.abs(wy - g.cy);
          hit = dx <= g.halfW + tol && dy <= g.halfH + tol;
        } else if (g.kind === 'ellipse') {
          const dx = Math.abs(wx - g.cx), dy = Math.abs(wy - g.cy);
          const rx = g.rx + tol, ry = g.ry + tol;
          hit = rx > 0 && ry > 0 && (dx / rx) ** 2 + (dy / ry) ** 2 <= 1;
        }
      } else if (it.kind === 'track') {
        if (!vis(o.layer_id)) continue;
        const w = num(o.width_mm) / 2 + tol;
        if (o.type === 'VIA') hit = Math.hypot(wx - o.center_x_mm, wy - o.center_y_mm) <= num(o.via_diameter_mm) / 2 + tol;
        else if (o._arc) {
          const d = Math.hypot(wx - o._arc.cx, wy - o._arc.cy);
          hit = Math.abs(d - o._arc.r) <= w && inArcSpan(Math.atan2(wy - o._arc.cy, wx - o._arc.cx), o._arc.a0, o._arc.sweep);
        } else hit = distToSeg(wx, wy, num(o.start_x_mm), num(o.start_y_mm), num(o.end_x_mm), num(o.end_y_mm)) <= w;
      } else if (it.kind === 'component') {
        if (!vis(o.comp.layer_id)) continue;
        const b = it.bbox;
        hit = wx >= b.x0 - tol && wx <= b.x1 + tol && wy >= b.y0 - tol && wy <= b.y1 + tol;
      } else if (it.kind === 'silk') {
        if (!vis(o.layer_id)) continue;
        const b = o._bbox;
        hit = wx >= b.x0 && wx <= b.x1 && wy >= b.y0 && wy <= b.y1;
      } else if (it.kind === 'outline') {
        if (!vis(11)) continue;
        const pts = o.geometry && o.geometry.points_mm;
        hit = pts && pts.length >= 3 && pointInPoly(wx, wy, pts);
      }
      if (hit && (!best || it.prio > best.prio)) best = { kind: it.kind, obj: o, prio: it.prio };
    }
    return best;
  }

  /** 框选：返回包围盒与矩形相交的器件项。 */
  boxSelect(x0, y0, x1, y1) {
    if (!this.scene) return [];
    const [a, b] = [Math.min(x0, x1), Math.max(x0, x1)];
    const [c, d] = [Math.min(y0, y1), Math.max(y0, y1)];
    return [...this.scene.compItemById.values()].filter(ci =>
      this.opts.visibleLayers.has(ci.comp.layer_id) &&
      ci.bbox.x0 <= b && ci.bbox.x1 >= a && ci.bbox.y0 <= d && ci.bbox.y1 >= c);
  }

  /* ── 事件 ── */
  _bindEvents() {
    const cv = this.canvas;
    const pos = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    cv.addEventListener('pointerdown', e => {
      if (e.button !== 0 && e.button !== 1) return;
      const [x, y] = pos(e);
      this.drag = { x, y, lastX: x, lastY: y, moved: false, box: e.shiftKey && e.button === 0 };
      if (this.drag.box) this.boxRect = { x0: x, y0: y, x1: x, y1: y };
      cv.setPointerCapture(e.pointerId);
      cv.classList.add('panning');
    });
    cv.addEventListener('pointermove', e => {
      const [x, y] = pos(e);
      this.cursorWorld = [this.wx(x), this.wy(y)];
      this.onCursor && this.onCursor(this.cursorWorld);
      if (this.drag) {
        const dx = x - this.drag.lastX, dy = y - this.drag.lastY;
        if (Math.hypot(x - this.drag.x, y - this.drag.y) > 3) this.drag.moved = true;
        if (this.drag.box) { this.boxRect.x1 = x; this.boxRect.y1 = y; this.draw(); }
        else if (this.drag.moved) this.panPx(dx, dy);
        this.drag.lastX = x; this.drag.lastY = y;
        this._hideTip();
        return;
      }
      const hit = this.hitTest(this.wx(x), this.wy(y));
      const id = hit ? this._objId(hit) : null;
      if (id !== this.opts.hoverId) { this.opts.hoverId = id; this.draw(); }
      this.onHover && this.onHover(hit, x, y);
      this._showTip(hit, x, y);
    });
    const endDrag = e => {
      if (!this.drag) return;
      const [x, y] = pos(e);
      const wasBox = this.drag.box, moved = this.drag.moved;
      this.canvas.classList.remove('panning');
      if (wasBox && moved) {
        const items = this.boxSelect(this.wx(this.boxRect.x0), this.wy(this.boxRect.y0), this.wx(this.boxRect.x1), this.wy(this.boxRect.y1));
        this.onSelect && this.onSelect(null, { boxItems: items });
      } else if (!moved) {
        const hit = this.hitTest(this.wx(x), this.wy(y));
        this.onSelect && this.onSelect(hit, {});
      }
      this.drag = null; this.boxRect = null; this.draw();
    };
    cv.addEventListener('pointerup', endDrag);
    cv.addEventListener('pointercancel', () => { this.drag = null; this.boxRect = null; this.canvas.classList.remove('panning'); this.draw(); });
    cv.addEventListener('pointerleave', () => {
      this.cursorWorld = null; this.onCursor && this.onCursor(null);
      if (this.opts.hoverId) { this.opts.hoverId = null; this.draw(); }
      this._hideTip();
    });
    cv.addEventListener('wheel', e => {
      e.preventDefault();
      const [x, y] = pos(e);
      this.zoomAt(Math.exp(-e.deltaY * 0.0014), x, y);
    }, { passive: false });
    cv.addEventListener('contextmenu', e => e.preventDefault());
  }

  _objId(hit) {
    if (hit.kind === 'component') return 'c:' + hit.obj.comp.id;
    if (hit.kind === 'outline') return 'o:' + hit.obj.id;
    return hit.kind[0] + ':' + hit.obj.id;
  }

  _showTip(hit, x, y) {
    if (!this.tipEl || !this.tooltipFor) return;
    if (!hit) { this._hideTip(); return; }
    const html = this.tooltipFor(hit);
    if (!html) { this._hideTip(); return; }
    const tip = this.tipEl;
    tip.innerHTML = html;
    tip.hidden = false;
    const tw = tip.offsetWidth, th = tip.offsetHeight;
    let tx = x + 14, ty = y + 12;
    if (tx + tw > this.cssW - 6) tx = x - tw - 10;
    if (ty + th > this.cssH - 6) ty = y - th - 8;
    tip.style.left = Math.max(2, tx) + 'px';
    tip.style.top = Math.max(2, ty) + 'px';
  }
  _hideTip() { if (this.tipEl) this.tipEl.hidden = true; }

  /* ── 渲染 ── */
  draw() {
    if (!this.cssW || !this.cssH) return;
    const ctx = this.ctx, sc = this.scene, o = this.opts, v = this.view;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    ctx.fillStyle = '#101317';
    ctx.fillRect(0, 0, this.cssW, this.cssH);
    if (!sc) return;
    const vr = this.viewRect();
    const inView = bb => bb.x1 >= vr.x0 && bb.x0 <= vr.x1 && bb.y1 >= vr.y0 && bb.y0 <= vr.y1;
    const vis = id => o.visibleLayers.has(id);
    const dimmed = obj => o.settings.dim && o.netName && !this._matchesNet(obj);
    const alphaFor = obj => (dimmed(obj) ? 0.18 : 1);

    if (o.settings.grid) this._drawGrid(vr);

    // 板基材 + 板框
    if (vis(11)) {
      for (const ol of sc.outlines) {
        if (!inView(ol._bbox)) continue;
        const g = ol.geometry;
        const pts = g && g.points_mm;
        if (!pts || pts.length < 2) continue;
        ctx.globalAlpha = alphaFor({ kind: 'outline' });
        ctx.beginPath();
        ctx.moveTo(this.sx(pts[0][0]), this.sy(pts[0][1]));
        for (let i = 1; i < pts.length; i++) ctx.lineTo(this.sx(pts[i][0]), this.sy(pts[i][1]));
        if (g.closed) ctx.closePath();
        if (g.closed && (g.kind === 'rect' || g.kind === 'polyline')) {
          ctx.fillStyle = '#14201b';
          ctx.fill();
        }
        ctx.strokeStyle = layerInfo(11).color;
        ctx.lineWidth = 1.5;
        if (g.kind === 'curve' || g.kind === 'unknown') ctx.setLineDash([6, 4]);
        ctx.stroke();
        ctx.setLineDash([]);
        if (g.kind === 'curve' || g.kind === 'unknown') {
          this._label('板框曲线未覆盖（按折线近似）', this.sx((ol._bbox.x0 + ol._bbox.x1) / 2), this.sy(ol._bbox.y1) - 8, '#d9a441', 10);
        }
        ctx.globalAlpha = 1;
        this._highlight('o:' + ol.id, ol._bbox);
      }
    }

    // 走线（LINE / ARC / VIA）
    for (const t of sc.tracks) {
      if (!vis(t.layer_id) || !inView(t._bbox)) continue;
      const col = layerInfo(t.layer_id).color;
      ctx.globalAlpha = alphaFor({ kind: 'track', obj: t });
      if (t.type === 'VIA') {
        const r = num(t.via_diameter_mm, num(t.hole_diameter_mm)) / 2 * v.scale;
        const hr = num(t.hole_diameter_mm) / 2 * v.scale;
        const x = this.sx(t.center_x_mm), y = this.sy(t.center_y_mm);
        ctx.beginPath(); ctx.arc(x, y, Math.max(r, 1), 0, Math.PI * 2);
        ctx.fillStyle = col; ctx.fill();
        if (hr > 0.4) { ctx.beginPath(); ctx.arc(x, y, hr, 0, Math.PI * 2); ctx.fillStyle = '#0d1013'; ctx.fill(); }
      } else {
        ctx.strokeStyle = col;
        ctx.lineWidth = Math.max(num(t.width_mm) * v.scale, 0.8);
        ctx.lineCap = 'round';
        ctx.beginPath();
        if (t._arc) {
          // 屏幕角 = -世界角；世界 CCW(sweep>0) → canvas anticlockwise=true
          ctx.arc(this.sx(t._arc.cx), this.sy(t._arc.cy), t._arc.r * v.scale, -t._arc.a0, -t._arc.a1, t._arc.sweep > 0);
        } else {
          ctx.moveTo(this.sx(num(t.start_x_mm)), this.sy(num(t.start_y_mm)));
          ctx.lineTo(this.sx(num(t.end_x_mm)), this.sy(num(t.end_y_mm)));
        }
        ctx.stroke();
      }
      ctx.globalAlpha = 1;
      this._highlight('t:' + t.id, t._bbox);
    }

    // 焊盘
    for (const p of sc.pads) {
      if (!vis(p.layer_id) || !inView(p._bbox)) continue;
      const g = p._geom || padGeometry(p);
      if (!g || g.kind === 'invalid' || !g.bbox) continue;
      ctx.globalAlpha = alphaFor({ kind: 'pad', obj: p });
      const x = this.sx(finiteNum(p.center_x_mm) ? p.center_x_mm : g.cx ?? g.bbox.x0),
            y = this.sy(finiteNum(p.center_y_mm) ? p.center_y_mm : g.cy ?? g.bbox.y1);
      ctx.fillStyle = p.plated === false ? '#8b93a3' : layerInfo(p.layer_id).color;
      ctx.beginPath();
      if (g.kind === 'polygon') {
        // 顶点已是后端变换后的全局 mm 坐标；仅做画布 Y 翻转，绝不再次套器件旋转。
        const pts = g.points;
        ctx.moveTo(this.sx(pts[0][0]), this.sy(pts[0][1]));
        for (let i = 1; i < pts.length; i++) ctx.lineTo(this.sx(pts[i][0]), this.sy(pts[i][1]));
        ctx.closePath();
      } else if (g.kind === 'circle') {
        ctx.arc(this.sx(g.cx), this.sy(g.cy), Math.max(g.r * v.scale, 0.5), 0, Math.PI * 2);
      } else if (g.kind === 'rect') {
        const px = this.sx(g.cx), py = this.sy(g.cy);
        const w = Math.max(g.halfW * 2 * v.scale, 1), h = Math.max(g.halfH * 2 * v.scale, 1);
        ctx.rect(px - w / 2, py - h / 2, w, h);
      } else {
        const px = this.sx(g.cx), py = this.sy(g.cy);
        const rx = Math.max(g.rx * v.scale, 0.5), ry = Math.max(g.ry * v.scale, 0.5);
        ctx.ellipse(px, py, rx, ry, 0, 0, Math.PI * 2);
      }
      ctx.fill();
      const hw = num(p.hole_width_mm) * v.scale, hh = num(p.hole_height_mm) * v.scale;
      if (hw > 0.5 && hh > 0.5) {
        ctx.fillStyle = '#0d1013';
        ctx.beginPath();
        if (Math.abs(hw - hh) < 0.5) ctx.arc(x, y, hw / 2, 0, Math.PI * 2);
        else ctx.ellipse(x, y, hw / 2, hh / 2, 0, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
      this._highlight('p:' + p.id, p._bbox);
    }

    // 器件包围盒 + 位号标签（密集标签可读性控制）
    for (const ci of sc.compItemById.values()) {
      const c = ci.comp;
      if (!vis(c.layer_id) || !inView(ci.bbox)) continue;
      const id = 'c:' + c.id;
      const selected = o.selectionIds.has(id), hovered = o.hoverId === id;
      const netHit = o.netName && ci.nets.includes(o.netName);
      ctx.globalAlpha = (o.settings.dim && o.netName && !netHit) ? 0.22 : 1;
      const x0 = this.sx(ci.bbox.x0), y0 = this.sy(ci.bbox.y1);
      const bw = (ci.bbox.x1 - ci.bbox.x0) * v.scale, bh = (ci.bbox.y1 - ci.bbox.y0) * v.scale;
      ctx.fillStyle = netHit ? 'rgba(45,212,191,0.14)' : 'rgba(45,212,191,0.045)';
      ctx.fillRect(x0, y0, bw, bh);
      ctx.strokeStyle = netHit ? 'rgba(45,212,191,0.85)' : 'rgba(122,196,186,0.42)';
      ctx.lineWidth = 1;
      ctx.strokeRect(x0, y0, bw, bh);
      const showLabel = selected || hovered || netHit ||
        (o.settings.labels && Math.max(bw, bh) >= o.settings.labelThreshold);
      if (showLabel) {
        // 视觉改进：位号标签置于包围盒上方并加深色圆角底衬，避免与焊盘铜色重叠，提升可读性。
        this._label(c.designator || c.id, x0 + bw / 2, y0 - 4, selected ? SEL_COLOR : '#e6edf3', 11, false, true);
      }
      // 约束锁图标（评审 M3：受保护对象小型锁标识，可显示/隐藏）
      if (o.settings.showLocks && o.lockedIds && o.lockedIds.has(c.id)) {
        this._lockBadge(x0 + bw - 3, y0 + 3);
      }
      ctx.globalAlpha = 1;
      this._highlight(id, ci.bbox);
    }

    // 丝印文本
    if (o.settings.silk) {
      const labeledDesigs = new Set();
      if (o.settings.labels) for (const ci of sc.compItemById.values()) labeledDesigs.add(ci.comp.designator);
      for (const s of sc.silks) {
        if (!vis(s.layer_id) || !inView(s._bbox) || !s.text) continue;
        // 去重：位号丝印已由器件标签绘制时跳过，避免同一位号重复绘制（评审 M3.4）
        if (s.component_designator && labeledDesigs.has(s.component_designator) && o.settings.labels) continue;
        const fh = (s._bbox.y1 - s._bbox.y0) * v.scale;
        if (fh < 6) continue; // 缩放过小隐藏，避免糊成一团
        ctx.globalAlpha = alphaFor({ kind: 'silk', obj: s }) * 0.9;
        ctx.fillStyle = layerInfo(s.layer_id).color;
        ctx.font = `${Math.min(fh, 48)}px "Segoe UI", sans-serif`;
        ctx.textAlign = 'left'; ctx.textBaseline = 'alphabetic';
        ctx.fillText(s.text, this.sx(num(s.x_mm)), this.sy(num(s.y_mm)));
        ctx.globalAlpha = 1;
        this._highlight('s:' + s.id, s._bbox);
      }
    }

    this._drawOverlays();
    this._drawOrigin();
    if (o.settings.rulers) this._drawRulers(vr);
    this._drawGizmo();

    if (this.boxRect) {
      const r = this.boxRect;
      ctx.strokeStyle = SEL_COLOR; ctx.fillStyle = 'rgba(45,212,191,0.08)';
      ctx.lineWidth = 1; ctx.setLineDash([4, 3]);
      const x = Math.min(r.x0, r.x1), y = Math.min(r.y0, r.y1), w = Math.abs(r.x1 - r.x0), h = Math.abs(r.y1 - r.y0);
      ctx.fillRect(x, y, w, h); ctx.strokeRect(x, y, w, h);
      ctx.setLineDash([]);
    }
  }

  _matchesNet(ref) {
    const o = this.opts;
    if (!o.netName) return true;
    if (ref.kind === 'pad' || ref.kind === 'track') return ref.obj.net_name === o.netName;
    if (ref.kind === 'component') return ref.obj.nets.includes(o.netName);
    if (ref.kind === 'silk') {
      const ci = this.scene && [...this.scene.compItemById.values()].find(c => c.comp.designator === ref.obj.component_designator);
      return ci ? ci.nets.includes(o.netName) : false;
    }
    return true;
  }

  _highlight(id, bbox) {
    const o = this.opts;
    const sel = o.selectionIds.has(id), hov = o.hoverId === id;
    if (!sel && !hov) return;
    const ctx = this.ctx;
    const x0 = this.sx(bbox.x0) - 3, y0 = this.sy(bbox.y1) - 3;
    const w = (bbox.x1 - bbox.x0) * this.view.scale + 6, h = (bbox.y1 - bbox.y0) * this.view.scale + 6;
    ctx.strokeStyle = sel ? SEL_COLOR : 'rgba(232,236,242,0.65)';
    ctx.lineWidth = sel ? 1.8 : 1;
    if (sel) { ctx.shadowColor = SEL_COLOR; ctx.shadowBlur = 7; }
    ctx.strokeRect(x0, y0, w, h);
    ctx.shadowBlur = 0;
  }

  _label(text, x, y, color, px, halo = false, bg = false) {
    const ctx = this.ctx;
    ctx.font = `600 ${px}px "Segoe UI", "Microsoft YaHei", sans-serif`;
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    if (bg) {
      const w = ctx.measureText(text).width;
      const padX = 4, h = px + 5;
      const rx = x - w / 2 - padX, ry = y - px - 1;
      ctx.fillStyle = 'rgba(13,16,19,0.82)';
      if (ctx.roundRect) { ctx.beginPath(); ctx.roundRect(rx, ry, w + padX * 2, h, 3); ctx.fill(); }
      else ctx.fillRect(rx, ry, w + padX * 2, h);
    }
    if (halo) { ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(13,16,19,0.85)'; ctx.strokeText(text, x, y); }
    ctx.fillStyle = color;
    ctx.fillText(text, x, y);
  }

  _drawGrid(vr) {
    const ctx = this.ctx, v = this.view;
    const steps = [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200];
    let step = steps[steps.length - 1];
    for (const s of steps) { if (s * v.scale >= 13) { step = s; break; } }
    const major = step * 5;
    ctx.lineWidth = 1;
    for (let x = Math.floor(vr.x0 / step) * step; x <= vr.x1; x += step) {
      const isMajor = Math.abs(x / major - Math.round(x / major)) < 1e-6;
      ctx.strokeStyle = isMajor ? 'rgba(120,134,156,0.14)' : 'rgba(120,134,156,0.055)';
      const sx = Math.round(this.sx(x)) + 0.5;
      ctx.beginPath(); ctx.moveTo(sx, 0); ctx.lineTo(sx, this.cssH); ctx.stroke();
    }
    for (let y = Math.floor(vr.y0 / step) * step; y <= vr.y1; y += step) {
      const isMajor = Math.abs(y / major - Math.round(y / major)) < 1e-6;
      ctx.strokeStyle = isMajor ? 'rgba(120,134,156,0.14)' : 'rgba(120,134,156,0.055)';
      const sy = Math.round(this.sy(y)) + 0.5;
      ctx.beginPath(); ctx.moveTo(0, sy); ctx.lineTo(this.cssW, sy); ctx.stroke();
    }
  }

  _drawRulers(vr) {
    const ctx = this.ctx, v = this.view;
    const RH = 18, RW = 32;
    const mil = this.opts.settings.unit === 'mil';
    const fmt = mm => { const val = mil ? mm / MM_PER_MIL : mm; return Math.abs(val) >= 1000 ? Math.round(val).toString() : (Math.round(val * 100) / 100).toString(); };
    const steps = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500];
    let step = steps[steps.length - 1];
    for (const s of steps) { if (s * v.scale >= 56) { step = s; break; } }
    ctx.fillStyle = '#16191f';
    ctx.fillRect(0, 0, this.cssW, RH);
    ctx.fillRect(0, 0, RW, this.cssH);
    ctx.strokeStyle = '#2a2f3a';
    ctx.beginPath(); ctx.moveTo(0, RH + 0.5); ctx.lineTo(this.cssW, RH + 0.5);
    ctx.moveTo(RW + 0.5, 0); ctx.lineTo(RW + 0.5, this.cssH); ctx.stroke();
    ctx.font = '9px Consolas, monospace';
    ctx.fillStyle = '#6d7686';
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    for (let x = Math.floor(vr.x0 / step) * step; x <= vr.x1; x += step) {
      const sx = this.sx(x);
      if (sx < RW + 8) continue;
      ctx.fillRect(sx, RH - 5, 1, 5);
      ctx.fillText(fmt(x), sx, RH - 7);
    }
    ctx.textAlign = 'left';
    for (let y = Math.floor(vr.y0 / step) * step; y <= vr.y1; y += step) {
      const sy = this.sy(y);
      if (sy < RH + 10) continue;
      ctx.fillRect(RW - 5, sy, 5, 1);
      ctx.save();
      ctx.translate(RW - 7, sy); ctx.rotate(-Math.PI / 2);
      ctx.textAlign = 'center'; ctx.fillText(fmt(y), 0, 0);
      ctx.restore();
    }
    ctx.fillStyle = '#454c5c';
    ctx.font = '8.5px Consolas, monospace';
    ctx.textAlign = 'left';
    ctx.fillText(mil ? 'mil' : 'mm', 4, 12);
    // 光标位置指示
    if (this.cursorWorld) {
      ctx.fillStyle = 'rgba(45,212,191,0.9)';
      const cx = this.sx(this.cursorWorld[0]), cy = this.sy(this.cursorWorld[1]);
      if (cx > RW) ctx.fillRect(cx - 0.5, 0, 1.5, RH);
      if (cy > RH) ctx.fillRect(0, cy - 0.5, RW, 1.5);
    }
  }

  _drawOrigin() {
    const ctx = this.ctx;
    const x = this.sx(0), y = this.sy(0);
    if (x < -20 || x > this.cssW + 20 || y < -20 || y > this.cssH + 20) return;
    ctx.strokeStyle = 'rgba(45,212,191,0.75)'; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(x - 9, y); ctx.lineTo(x + 9, y);
    ctx.moveTo(x, y - 9); ctx.lineTo(x, y + 9);
    ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, 3.2, 0, Math.PI * 2); ctx.stroke();
    ctx.font = '9px Consolas, monospace';
    ctx.fillStyle = 'rgba(45,212,191,0.8)';
    ctx.textAlign = 'left';
    ctx.fillText('0,0', x + 6, y + 12);
  }

  _drawGizmo() {
    // 屏幕左下角坐标轴指示：+X 右 / +Y 上（PCB 约定）
    const ctx = this.ctx;
    const gx = 52, gy = this.cssH - 26;
    ctx.strokeStyle = '#8a93a5'; ctx.fillStyle = '#8a93a5'; ctx.lineWidth = 1.3;
    ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx + 22, gy); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(gx + 22, gy); ctx.lineTo(gx + 16, gy - 3.2); ctx.moveTo(gx + 22, gy); ctx.lineTo(gx + 16, gy + 3.2); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(gx, gy); ctx.lineTo(gx, gy - 22); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(gx, gy - 22); ctx.lineTo(gx - 3.2, gy - 16); ctx.moveTo(gx, gy - 22); ctx.lineTo(gx + 3.2, gy - 16); ctx.stroke();
    ctx.font = '9px Consolas, monospace';
    ctx.textAlign = 'left';
    ctx.fillText('+X', gx + 25, gy + 3);
    ctx.fillText('+Y', gx - 7, gy - 26);
  }

  _drawOverlays() {
    // per-canvas 覆盖（双画布时 before/after 叠加内容不同），否则用共享 opts
    const ov = this.overlays || this.opts.overlays || {};
    const ctx = this.ctx;
    const labels = [];  // 收集标签，统一避让布局（评审 P1-2）
    // 幽灵轮廓（原始位置）
    for (const g of ov.ghosts || []) {
      const x0 = this.sx(g.bbox.x0), y0 = this.sy(g.bbox.y1);
      const w = (g.bbox.x1 - g.bbox.x0) * this.view.scale, h = (g.bbox.y1 - g.bbox.y0) * this.view.scale;
      ctx.strokeStyle = g.color || '#f5a623';
      ctx.lineWidth = 1.4; ctx.setLineDash([5, 4]);
      ctx.strokeRect(x0, y0, w, h);
      ctx.setLineDash([]);
      if (g.label) labels.push({ text: g.label, x: x0 + w / 2, y: y0 - 7, ax: x0 + w / 2, ay: y0, color: g.color || '#f5a623' });
    }
    // 位移箭头（evidence.displacement_vector / diff x_mm,y_mm）
    for (const a of ov.arrows || []) {
      const x0 = this.sx(a.from[0]), y0 = this.sy(a.from[1]);
      const x1 = this.sx(a.to[0]), y1 = this.sy(a.to[1]);
      const col = a.color || '#f5a623';
      ctx.strokeStyle = col; ctx.fillStyle = col; ctx.lineWidth = 1.8;
      if (Math.hypot(x1 - x0, y1 - y0) < 3) {
        ctx.beginPath(); ctx.arc(x0, y0, 3, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
        const ang = Math.atan2(y1 - y0, x1 - x0);
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x1 - 9 * Math.cos(ang - 0.42), y1 - 9 * Math.sin(ang - 0.42));
        ctx.lineTo(x1 - 9 * Math.cos(ang + 0.42), y1 - 9 * Math.sin(ang + 0.42));
        ctx.closePath(); ctx.fill();
        ctx.beginPath(); ctx.arc(x0, y0, 2.6, 0, Math.PI * 2); ctx.fill();
      }
      if (a.label) labels.push({ text: a.label, x: (x0 + x1) / 2, y: Math.min(y0, y1) - 12, ax: (x0 + x1) / 2, ay: Math.min(y0, y1), color: col });
    }
    // 容差圈（允许容差 vs 真实偏移）
    for (const r of ov.rings || []) {
      const x = this.sx(r.x), y = this.sy(r.y);
      const rp = Math.max(r.r * this.view.scale, 3);
      ctx.strokeStyle = r.color || '#2dd4bf';
      ctx.lineWidth = 1.3; ctx.setLineDash([3, 3]);
      ctx.beginPath(); ctx.arc(x, y, rp, 0, Math.PI * 2); ctx.stroke();
      ctx.setLineDash([]);
      if (r.label) labels.push({ text: r.label, x, y: y - rp - 8, ax: x, ay: y - rp, color: r.color || '#2dd4bf' });
    }
    // 定位标记（问题/失败测试位置）
    for (const m of ov.marks || []) {
      const x = this.sx(m.x), y = this.sy(m.y);
      const col = m.color || '#f0564f';
      ctx.strokeStyle = col; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(x, y, 11, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(x - 16, y); ctx.lineTo(x - 6, y); ctx.moveTo(x + 6, y); ctx.lineTo(x + 16, y);
      ctx.moveTo(x, y - 16); ctx.lineTo(x, y - 6); ctx.moveTo(x, y + 6); ctx.lineTo(x, y + 16);
      ctx.stroke();
      if (m.label) labels.push({ text: m.label, x, y: y + 26, ax: x, ay: y + 11, color: col });
    }
    this._resolveLabels(labels);
  }

  /** 标签避让：垂直分离重叠标签并画测量引线（评审 P1-2）。 */
  _resolveLabels(labels) {
    if (!labels.length) return;
    const ctx = this.ctx;
    ctx.font = '600 10px Consolas, monospace';
    const H = 18, GAP = 3, STEP = H + GAP;
    const placed = [];
    labels.sort((a, b) => a.y - b.y);
    for (const lb of labels) {
      const w = ctx.measureText(lb.text).width + 10;
      let x = Math.max(w / 2 + 2, Math.min(this.cssW - w / 2 - 2, lb.x));
      let y = lb.y;
      let tries = 0;
      while (tries < 60 && placed.some(p => Math.abs(p.x - x) < (p.w + w) / 2 + 2 && Math.abs(p.y - y) < STEP)) {
        y += STEP; tries++;
      }
      if (y > this.cssH - 6) y = Math.max(14, lb.y - STEP);  // 底部溢出则上移
      placed.push({ x, y, w });
      if (Math.abs(y - lb.ay) > 7 || Math.abs(x - lb.ax) > 7) {
        ctx.strokeStyle = lb.color; ctx.lineWidth = 0.8; ctx.globalAlpha = 0.55;
        ctx.beginPath(); ctx.moveTo(lb.ax, lb.ay); ctx.lineTo(x, y - 6); ctx.stroke();
        ctx.globalAlpha = 1;
      }
      this._tag(lb.text, x, y, lb.color);
    }
  }

  /** 带深色底的小标签（差异量/容差标注）。 */
  _tag(text, x, y, color) {
    const ctx = this.ctx;
    ctx.font = '600 10px Consolas, monospace';
    const w = ctx.measureText(text).width + 10;
    ctx.fillStyle = 'rgba(13,16,19,0.88)';
    ctx.fillRect(x - w / 2, y - 12, w, 15);
    ctx.strokeStyle = color; ctx.lineWidth = 0.8;
    ctx.strokeRect(x - w / 2, y - 12, w, 15);
    ctx.fillStyle = color;
    ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
    ctx.fillText(text, x, y - 1);
  }

  /** 约束锁小图标（青绿盾形+锁孔），标识受保护器件。 */
  _lockBadge(x, y) {
    const ctx = this.ctx;
    ctx.save();
    ctx.fillStyle = 'rgba(13,16,19,0.9)';
    ctx.strokeStyle = '#2dd4bf'; ctx.lineWidth = 1;
    ctx.beginPath();
    if (ctx.roundRect) { ctx.roundRect(x - 7, y - 7, 14, 14, 3); } else { ctx.rect(x - 7, y - 7, 14, 14); }
    ctx.fill(); ctx.stroke();
    ctx.strokeStyle = '#2dd4bf'; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.arc(x, y - 1.5, 2.6, Math.PI, 0); ctx.stroke();  // 锁梁
    ctx.fillStyle = '#2dd4bf';
    ctx.fillRect(x - 3, y - 1.5, 6, 5);  // 锁体
    ctx.fillStyle = '#0d1117';
    ctx.fillRect(x - 0.7, y, 1.4, 2.4);  // 锁孔
    ctx.restore();
  }
}
