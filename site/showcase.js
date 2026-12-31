/* EPRJ3 Doctor · 零安装 GitHub Pages 在线交互展台（复用 ./canvas.js） */
import { buildScene, PcbCanvas, layerInfo } from './canvas.js';

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const state = {
  activeCase: 'case1',
  stageIdx: 0,
  data: {},
  beforeScene: null,
  afterScene: null,
  selectedItemIdx: null,
  visibleLayers: new Set(),
  allLayers: [],
  view: { scale: 12, cx: 0, cy: 0, fitScale: 12 },
  opts: {
    visibleLayers: new Set(),
    netName: null,
    selectionIds: new Set(),
    hoverId: null,
    overlays: {},
    settings: { grid: true, rulers: true, labels: true, silk: false, dim: true, unit: 'mm', labelThreshold: 18, showLocks: false },
    lockedIds: new Map(),
  },
};

let cv = null;
let lastCanvasSize = { w: 0, h: 0 };
let resizeRaf = 0;

const fitMargin = () => (window.innerWidth <= 600 ? 44 : window.innerWidth <= 900 ? 46 : 56);

async function loadCase(key, file) {
  if (!state.data[key]) {
    const r = await fetch(file);
    if (!r.ok) throw new Error(`加载失败: ${file} (HTTP ${r.status})`);
    state.data[key] = await r.json();
  }
  return state.data[key];
}

function fitToScene(sc) {
  if (!sc || !cv) return;
  cv.setScene(sc);
  cv.resize();
  if (cv.cssW < 2 || cv.cssH < 2) {
    requestAnimationFrame(() => {
      if (!cv || state.activeCase === 'local') return;
      cv.resize();
      if (cv.cssW >= 2 && cv.cssH >= 2) {
        cv.fit(sc.bounds, fitMargin());
        lastCanvasSize = { w: cv.cssW, h: cv.cssH };
      }
    });
    return;
  }
  cv.fit(sc.bounds, fitMargin());
  lastCanvasSize = { w: cv.cssW, h: cv.cssH };
}

function draw() {
  if (!cv) return;
  cv.setScene(state.afterScene || state.beforeScene);
}

function syncLayers(sc) {
  const counts = new Map();
  if (sc) {
    for (const [lid, n] of sc.layerCounts || []) counts.set(lid, (counts.get(lid) || 0) + n);
  }
  state.allLayers = [...counts.keys()].sort((a, b) => a - b);
  state.visibleLayers = new Set(state.allLayers);
  state.opts.visibleLayers = state.visibleLayers;

  const box = $('layer-list');
  box.innerHTML = '';
  const lc = $('layer-count');
  if (lc) lc.textContent = `${state.allLayers.length} 层`;
  for (const lid of state.allLayers) {
    const info = layerInfo(lid);
    const lbl = document.createElement('label');
    lbl.className = 'layer-chip';
    lbl.innerHTML = `<input type="checkbox" checked data-lid="${lid}"><span class="layer-swatch" style="background:${info.color}"></span><span>${esc(info.name)}</span>`;
    lbl.querySelector('input').addEventListener('change', e => {
      if (e.target.checked) state.visibleLayers.add(lid);
      else state.visibleLayers.delete(lid);
      draw();
    });
    box.appendChild(lbl);
  }
}

function clearFocus() {
  state.selectedItemIdx = null;
  state.opts.netName = null;
  state.opts.selectionIds.clear();
  document.querySelectorAll('.item-card.selected').forEach(el => el.classList.remove('selected'));
  document.querySelectorAll('.net-chip.active').forEach(el => el.classList.remove('active'));
  draw();
}

function setStageVerdict(text, cls = 'info') {
  const el = $('stage-verdict');
  if (!el) return;
  if (!text) {
    el.hidden = true;
    return;
  }
  el.hidden = false;
  el.className = `badge ${cls}`;
  const icon = cls === 'ok' ? 'i-check' : cls === 'fail' ? 'i-x' : cls === 'warn' ? 'i-warn' : 'i-info';
  el.innerHTML = `<svg class="ic" aria-hidden="true"><use href="#${icon}"/></svg><span>${esc(text)}</span>`;
}

function focusByDesignatorOrNet(des, netName, sc) {
  state.opts.selectionIds.clear();
  state.opts.netName = null;
  if (!sc) return;
  if (window.innerWidth <= 900) {
    const stageEl = $('canvas-stage');
    if (stageEl) {
      const rect = stageEl.getBoundingClientRect();
      if (rect.top < 0 || rect.bottom < 80) {
        stageEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }
  if (des) {
    const comp = (sc.comps || []).find(c => c.designator === des);
    if (comp) {
      state.opts.selectionIds.add('c:' + comp.id);
      const b = sc.compItemById?.get(comp.id)?.bbox || { x0: comp.x_mm - 2, y0: comp.y_mm - 2, x1: comp.x_mm + 2, y1: comp.y_mm + 2 };
      cv.setScene(sc);
      cv.fit({ x0: b.x0 - 4, y0: b.y0 - 4, x1: b.x1 + 4, y1: b.y1 + 4 }, fitMargin());
      return;
    }
  }
  if (netName) {
    state.opts.netName = netName;
    draw();
  }
}

function buildOverlayForDiff(beforeSc, afterSc) {
  if (!beforeSc || !afterSc || !$('chk-overlay').checked) return {};
  const ghosts = [];
  const arrows = [];
  const bMap = new Map((beforeSc.comps || []).map(c => [c.designator, c]));
  for (const ac of afterSc.comps || []) {
    const bc = bMap.get(ac.designator);
    const bcBbox = bc && beforeSc.compItemById?.get(bc.id)?.bbox;
    if (!bc || !bcBbox) continue;
    const dx = (ac.x_mm ?? 0) - (bc.x_mm ?? 0);
    const dy = (ac.y_mm ?? 0) - (bc.y_mm ?? 0);
    if (Math.hypot(dx, dy) > 0.01) {
      ghosts.push({ bbox: bcBbox });
      arrows.push({ from: [bc.x_mm, bc.y_mm], to: [ac.x_mm, ac.y_mm], color: '#ff8b8b' });
    }
  }
  return { ghosts, arrows };
}

function badgeCls(status) {
  const s = String(status || '').toUpperCase();
  if (s === 'PASS' || s === 'OK' || s === 'VERIFIED') return 'ok';
  if (s === 'FAIL' || s === 'ERROR') return 'fail';
  if (s === 'INCONCLUSIVE') return 'violet';
  if (s === 'WARNING' || s === 'PASS_WITH_REMAINING') return 'warn';
  return 'info';
}

function badgeHtml(status, label) {
  const cls = badgeCls(status);
  const icon = cls === 'ok' ? 'i-check' : cls === 'fail' ? 'i-x' : cls === 'warn' ? 'i-warn' : 'i-info';
  return `<span class="badge ${cls}"><svg class="ic" aria-hidden="true"><use href="#${icon}"/></svg><span>${esc(label ?? status)}</span></span>`;
}

function renderCase1(d, opts = {}) {
  $('stage-section').hidden = false;
  $('archive-section').hidden = true;
  $('case-title').textContent = d.title;
  $('case-subtitle').textContent = d.subtitle;
  $('source-note').textContent = d.source_note;
  $('items-title').textContent = '声明式断言结果（点击定位）';

  if (opts.autoDamaged) {
    const damagedIdx = d.stages.findIndex(s => s.id === 'damaged');
    state.stageIdx = damagedIdx >= 0 ? damagedIdx : 0;
    $('chk-overlay').checked = true;
  }

  const stage = d.stages[state.stageIdx] || d.stages[0];
  state.beforeScene = buildScene(d.before_ir, null);
  state.afterScene = buildScene(stage.after_ir, null);
  syncLayers(state.afterScene);
  state.opts.overlays = buildOverlayForDiff(state.beforeScene, state.afterScene);

  // 首屏展示破坏改版时保持全板视野并高亮 J1，让基线虚线框与红箭头立即可见
  if (opts.autoDamaged && stage.id === 'damaged') {
    const j1 = (state.afterScene.comps || []).find(c => c.designator === 'J1');
    if (j1) state.opts.selectionIds.add('c:' + j1.id);
  }
  fitToScene(state.afterScene);

  const stageOk = stage.report.overall_status === 'PASS';
  setStageVerdict(stage.badge, stageOk ? 'ok' : 'fail');
  $('stage-banner').textContent = stage.label;
  $('stage-banner').title = `${stage.label} — ${stage.description}`;

  const sBox = $('stage-list');
  sBox.innerHTML = '';
  d.stages.forEach((st, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `stage-btn${idx === state.stageIdx ? ' active' : ''}`;
    const ok = st.report.overall_status === 'PASS';
    btn.innerHTML = `<span>${esc(st.label)}</span>${badgeHtml(ok ? 'PASS' : 'FAIL', st.badge)}`;
    btn.addEventListener('click', () => {
      state.stageIdx = idx;
      clearFocus();
      renderCase1(d);
    });
    sBox.appendChild(btn);
  });

  const c = stage.report.counts;
  $('metrics-box').innerHTML = `
    <div class="metric ${c.pass === c.total ? 'ok' : ''}"><div class="val">${c.pass}/${c.total}</div><div class="lbl">通过</div></div>
    <div class="metric ${c.fail > 0 ? 'fail' : ''}"><div class="val">${c.fail}</div><div class="lbl">失败</div></div>
    <div class="metric"><div class="val">${stage.report.exit_code}</div><div class="lbl">退出码</div></div>
  `;

  const list = $('items-list');
  list.innerHTML = '';
  stage.report.results.forEach(item => {
    const card = document.createElement('button');
    card.type = 'button';
    const des = item.target?.designator || item.location?.designator || '';
    const net = item.target?.net || item.location?.net_name || '';
    const autoSelected = opts.autoDamaged && stage.id === 'damaged' && (item.id === 'I01-J1-ANCHOR' || des === 'J1');
    card.className = `item-card ${item.status}${autoSelected ? ' selected' : ''}`;
    card.innerHTML = `
      <div class="item-head">${badgeHtml(item.status)}<span class="item-id">${esc(item.id)}</span><span class="item-meta">${esc(des || net)}</span></div>
      <div class="item-msg">${esc(item.name || item.assert)}</div>
      <div class="item-meta">${esc(item.reason || item.message || '')}</div>
    `;
    card.addEventListener('click', () => {
      document.querySelectorAll('.item-card.selected').forEach(el => el.classList.remove('selected'));
      card.classList.add('selected');
      focusByDesignatorOrNet(des, net, state.afterScene);
    });
    list.appendChild(card);
  });
}

function renderCase2(d) {
  $('stage-section').hidden = false;
  $('archive-section').hidden = false;
  $('case-title').textContent = d.title;
  $('case-subtitle').textContent = d.subtitle;
  $('source-note').textContent = d.source_note;
  $('items-title').textContent = 'E007 / E008 检查结果与未建模披露';

  const stage = d.stages[state.stageIdx] || d.stages[0];
  state.beforeScene = buildScene(d.before_ir, null);
  state.afterScene = buildScene(stage.after_ir, null);
  syncLayers(state.afterScene);
  $('chk-overlay').checked = false;
  state.opts.overlays = {};
  fitToScene(state.afterScene);

  const hasErr = stage.findings.length > 0;
  setStageVerdict(stage.badge, hasErr ? 'fail' : 'ok');
  $('stage-banner').textContent = stage.label;
  $('stage-banner').title = `${stage.label} — ${stage.description}`;

  const sBox = $('stage-list');
  sBox.innerHTML = '';
  d.stages.forEach((st, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `stage-btn${idx === state.stageIdx ? ' active' : ''}`;
    const err = st.findings.length > 0;
    btn.innerHTML = `<span>${esc(st.label)}</span>${badgeHtml(err ? 'FAIL' : 'PASS', st.badge)}`;
    btn.addEventListener('click', () => {
      state.stageIdx = idx;
      clearFocus();
      renderCase2(d);
    });
    sBox.appendChild(btn);
  });

  $('metrics-box').innerHTML = `
    <div class="metric ${stage.findings.length ? 'fail' : 'ok'}"><div class="val">${stage.findings.length}</div><div class="lbl">错误</div></div>
    <div class="metric ok"><div class="val">${stage.e008_summary.objects_checked}</div><div class="lbl">建模网</div></div>
    <div class="metric warn"><div class="val">${stage.e008_summary.indeterminate_count}</div><div class="lbl">未建模</div></div>
  `;

  const list = $('items-list');
  list.innerHTML = '';
  if (!stage.findings.length) {
    const okCard = document.createElement('div');
    okCard.className = 'item-card PASS';
    okCard.innerHTML = `<div class="item-head">${badgeHtml('PASS')}<span class="item-id">E007/E008</span></div><div class="item-msg">所有可完整建模的 6 个已布线网络均单分量连通。</div>`;
    list.appendChild(okCard);
  }
  stage.findings.forEach(f => {
    const card = document.createElement('button');
    card.type = 'button';
    card.className = 'item-card FAIL';
    const net = f.location?.net_name || f.extra?.net_name || '';
    const comps = f.extra?.components || [];
    const compDesc = comps.map((c, i) => `分量${i + 1}: ${(c.pads || []).map(p => `${p.designator}:${p.pad_num}`).join(', ') || '孤立铜'}`).join(' | ');
    card.innerHTML = `
      <div class="item-head">${badgeHtml('FAIL', f.rule_id)}<span class="item-id">${esc(net)}</span></div>
      <div class="item-msg">${esc(f.message)}</div>
      <div class="item-meta">${esc(compDesc)}</div>
    `;
    card.addEventListener('click', () => {
      document.querySelectorAll('.item-card.selected').forEach(el => el.classList.remove('selected'));
      card.classList.add('selected');
      focusByDesignatorOrNet('', net, state.afterScene);
    });
    list.appendChild(card);
  });
  (stage.e008_summary.indeterminate_objects || []).forEach(ind => {
    const card = document.createElement('div');
    card.className = 'item-card warning';
    card.innerHTML = `
      <div class="item-head">${badgeHtml('warning', ind.object_type)}<span class="item-id">${esc(ind.net_name)}</span></div>
      <div class="item-msg">未建模铜皮，保守标注不输出推测结论</div>
    `;
    list.appendChild(card);
  });

  const ac = d.archive_card;
  $('archive-box').innerHTML = `
    <div>回执 <b>${esc(ac.run_id)}</b> · 自述 <code>claim=${esc(ac.claim)}</code></div>
    <span class="quote">“${esc(ac.self_report)}”</span>
    <div class="item-meta">原批 Doctor 报 <b>${ac.original_e006_count}×E006</b>；E008 事后回放独立报出 <b>${esc(ac.replay_net)}</b> 断成 <b>${ac.replay_components}</b> 个连通分量。</div>
  `;
}

function renderCase3(d) {
  $('stage-section').hidden = true;
  $('archive-section').hidden = true;
  $('case-title').textContent = d.title;
  $('case-subtitle').textContent = d.subtitle;
  $('source-note').textContent = d.source_note;
  $('items-title').textContent = 'E008 已建模网络（青绿为新解锁旋转焊盘网）';

  state.beforeScene = buildScene(d.before_ir, null);
  state.afterScene = state.beforeScene;
  syncLayers(state.afterScene);
  $('chk-overlay').checked = false;
  state.opts.overlays = {};
  fitToScene(state.afterScene);

  const e = d.e008;
  setStageVerdict(`${e.evaluated_count} 网建模`, 'ok');
  $('stage-banner').textContent = `ESP32 原板 · ${e.evaluated_count} 网建图（${e.unlocked_rotated_nets.length} 旋转网）`;
  $('stage-banner').title = `ESP32 天气站原板 · ${e.evaluated_count} 网完整建图（含 ${e.unlocked_rotated_nets.length} 个旋转焊盘新解锁网）· ${e.indeterminate_count} 个对象保守披露`;

  $('metrics-box').innerHTML = `
    <div class="metric ok"><div class="val">${e.evaluated_count}</div><div class="lbl">建模网络</div></div>
    <div class="metric ${e.indeterminate_count === 0 ? 'ok' : 'warn'}"><div class="val">${e.indeterminate_count}</div><div class="lbl">未建模</div></div>
    <div class="metric ok"><div class="val">${e.oracle_replay.oracle_match}</div><div class="lbl">回放命中</div></div>
  `;

  const list = $('items-list');
  list.innerHTML = '';
  const chipsWrap = document.createElement('div');
  chipsWrap.className = 'net-chips';
  const unlockedSet = new Set(e.unlocked_rotated_nets);
  e.evaluated_nets.forEach(net => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `net-chip${unlockedSet.has(net) ? ' unlocked' : ''}`;
    btn.textContent = net;
    btn.title = unlockedSet.has(net) ? '含 90°/270° 旋转焊盘，升级后新解锁' : '点击高亮网络';
    btn.addEventListener('click', () => {
      document.querySelectorAll('.net-chip.active').forEach(el => el.classList.remove('active'));
      btn.classList.add('active');
      focusByDesignatorOrNet('', net, state.afterScene);
    });
    chipsWrap.appendChild(btn);
  });
  list.appendChild(chipsWrap);

  if (e.indeterminate_count === 0) {
    const okCard = document.createElement('div');
    okCard.className = 'item-card pass';
    okCard.style.marginTop = '8px';
    okCard.innerHTML = `<div class="item-head">${badgeHtml('pass', 'FULL')}<span class="item-id">整板 ${e.evaluated_count} 个候选网已全部建模（0 不可判定）</span></div><div class="item-meta">含旋转焊盘、DOT 圆弧、L1/L2 实心覆铜与 USBC1/U3 POLYGON + SLOT 焊盘。</div>`;
    list.appendChild(okCard);
  } else {
    const indHeader = document.createElement('div');
    indHeader.className = 'item-meta';
    indHeader.style.marginTop = '8px';
    indHeader.textContent = `保守标注不可判定对象（${e.indeterminate_count}）：`;
    list.appendChild(indHeader);

    e.indeterminate_objects.forEach(ind => {
      const card = document.createElement('div');
      card.className = 'item-card warning';
      card.innerHTML = `<div class="item-head">${badgeHtml('warning', ind.object_type)}<span class="item-id">${esc(ind.net_name)}</span></div><div class="item-meta">${esc(ind.reason)}</div>`;
      list.appendChild(card);
    });
  }
}

function renderResultsBlock(obj, heading = '声明式测试 / 回归报告') {
  const c = obj.counts || {};
  const header = `<div class="local-summary"><b>${esc(heading)}</b>${badgeHtml(obj.overall_status || 'DONE')}<span>共 ${obj.results.length} 条（通过 ${c.pass ?? '-'} / 失败 ${c.fail ?? '-'}）</span></div>`;
  const cards = obj.results.map(r => {
    const targetText = typeof r.target === 'string' ? r.target : (r.target?.designator || r.target?.net || r.assert || r.assertion || '');
    const reasonText = r.reason ? `<div class="item-meta">${esc(r.reason)}</div>` : '';
    return `<div class="item-card ${esc(r.status)}"><div class="item-head">${badgeHtml(r.status)}<span class="item-id">${esc(r.id)}</span><span class="item-meta">${esc(targetText)}</span></div><div class="item-msg">${esc(r.name || r.message || r.reason || '')}</div>${reasonText}</div>`;
  }).join('');
  return header + cards;
}

function renderCheckBlock(obj, heading = '离线体检报告') {
  const s = obj.summary || {};
  const header = `<div class="local-summary"><b>${esc(heading)}</b>${badgeHtml(s.passed ? 'PASS' : 'FAIL')}<span>共 ${obj.findings.length} 条（错误 ${s.error ?? 0} / 警告 ${s.warning ?? 0}）</span></div>`;
  const cards = obj.findings.length
    ? obj.findings.map(f => `<div class="item-card ${esc(f.severity)}"><div class="item-head">${badgeHtml(f.severity, f.rule_id)}<span class="item-meta">${esc(f.location?.designator || f.location?.net_name || '')}</span></div><div class="item-msg">${esc(f.message)}</div></div>`).join('')
    : '<div class="item-card PASS"><div class="item-msg">0 finding，当前规则范围内未发现问题。</div></div>';
  return header + cards;
}

function renderLocalReportObject(obj, labelText = '') {
  const errBox = $('local-error');
  const resBox = $('local-result');
  errBox.hidden = true;
  resBox.hidden = true;
  resBox.innerHTML = '';

  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) {
    throw new Error('根节点必须是 JSON 对象');
  }

  const labelPrefix = labelText ? `<div class="local-sec-title">${esc(labelText)}</div>` : '';
  const parts = [];

  if (obj.schema_version === 'eprj3-doctor.ext-bridge/v1') {
    const vf = obj.verified_fix?.verdict ? ` · Verified Fix: ${obj.verified_fix.verdict}` : '';
    parts.push(`<div class="local-summary"><b>本地引擎直连桥快照</b>${badgeHtml(obj.design_test_report?.overall_status || 'INFO', `v${obj.tool_version || '1.1.0'}`)}<span>工程：${esc(obj.project_name || '—')}${esc(vf)}</span></div>`);
    if (obj.design_test_report && Array.isArray(obj.design_test_report.results)) {
      parts.push(renderResultsBlock(obj.design_test_report, '声明式测试 / 回归报告'));
    }
    if (obj.check_report && Array.isArray(obj.check_report.findings)) {
      parts.push(renderCheckBlock(obj.check_report, '离线体检报告'));
    }
    if (parts.length === 1) {
      throw new Error('ext-bridge/v1 载荷中未包含 design_test_report 或 check_report');
    }
  } else if (Array.isArray(obj.results)) {
    parts.push(renderResultsBlock(obj));
  } else if (Array.isArray(obj.findings) && obj.summary) {
    parts.push(renderCheckBlock(obj));
  } else if (typeof obj.verdict === 'string') {
    parts.push(`<div class="local-summary"><b>Verified Fix 验收报告</b>${badgeHtml(obj.verdict)}<span>原因：${esc(obj.verdict_reason || '—')}</span></div>`);
    const newArr = Array.isArray(obj.new) ? obj.new : [];
    const remArr = Array.isArray(obj.remaining) ? obj.remaining : [];
    const resArr = Array.isArray(obj.resolved) ? obj.resolved : [];
    parts.push(`<div class="item-card ${obj.verdict === 'PASS' ? 'PASS' : obj.verdict === 'FAIL' ? 'FAIL' : 'warning'}"><div class="item-msg">新增风险 ${newArr.length} 条 · 已消除 ${resArr.length} 条 · 遗留 ${remArr.length} 条 · 删除对象 ${(obj.deleted_objects || []).length} 项 · 非预期变化 ${(obj.unexpected_changes || []).length} 条</div></div>`);
    newArr.forEach(f => {
      parts.push(`<div class="item-card FAIL"><div class="item-head">${badgeHtml('FAIL', f.rule_id || 'NEW')}<span class="item-meta">${esc(f.location?.designator || f.location?.net_name || '')}</span></div><div class="item-msg">${esc(f.message || '')}</div></div>`);
    });
  } else {
    throw new Error('未识别格式：需要包含 results（test/regression）、findings + summary（check）、verdict（verify-fix）或 ext-bridge/v1 载荷');
  }

  resBox.innerHTML = labelPrefix + parts.join('');
  resBox.hidden = false;
}

function renderLocalReportFile(file) {
  const errBox = $('local-error');
  const resBox = $('local-result');
  errBox.hidden = true;
  resBox.hidden = true;
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const obj = JSON.parse(String(reader.result || ''));
      renderLocalReportObject(obj, `当前文件：${file.name}`);
    } catch (e) {
      errBox.textContent = `解析失败：${e instanceof Error ? e.message : String(e)}`;
      errBox.hidden = false;
    }
  };
  reader.readAsText(file, 'utf-8');
}

async function switchCase(caseKey) {
  state.activeCase = caseKey;
  state.stageIdx = 0;
  clearFocus();
  document.querySelectorAll('.case-tab').forEach(b => b.classList.toggle('active', b.dataset.case === caseKey));

  const isLocal = caseKey === 'local';
  $('local-viewer').hidden = !isLocal;
  $('canvas-wrap').hidden = isLocal;
  $('canvas-toolbar').hidden = isLocal;
  $('metrics-section').hidden = isLocal;
  $('layers-section').hidden = isLocal;

  if (isLocal) {
    $('stage-section').hidden = true;
    $('archive-section').hidden = true;
    setStageVerdict('', 'info');
    $('case-title').textContent = '本地报告 JSON 查看器';
    $('case-subtitle').textContent = '无需安装 Python 或命令行，直接拖入或选择 Doctor JSON 报告即可在浏览器中查看结果。';
    $('items-title').textContent = '使用说明';
    $('items-list').innerHTML = '<div class="item-meta">请在主区域选择或拖放 JSON 文件，或点击「加载内置破坏改版示例」立即体验。</div>';
    return;
  }

  try {
    if (caseKey === 'case1') renderCase1(await loadCase('case1', './data/case1-declarative.json'), { autoDamaged: true });
    else if (caseKey === 'case2') renderCase2(await loadCase('case2', './data/case2-emc-e008.json'));
    else if (caseKey === 'case3') renderCase3(await loadCase('case3', './data/case3-esp32-e008.json'));
  } catch (e) {
    setStageVerdict('加载失败', 'fail');
    $('stage-banner').textContent = `加载出错：${e.message}`;
  }
}

function init() {
  cv = new PcbCanvas($('pcb-canvas'), state.view, state.opts);
  cv.tipEl = $('cv-tip');
  cv.onViewChange = () => draw();
  cv.tooltipFor = hit => {
    if (!hit) return '';
    if (hit.kind === 'component') {
      const c = hit.obj?.comp || hit.obj;
      const rows = [];
      if (c.footprint_title) rows.push(`<div class="t-row"><span>封装</span><b>${esc(c.footprint_title)}</b></div>`);
      if (c.value) rows.push(`<div class="t-row"><span>值</span><b>${esc(c.value)}</b></div>`);
      return `<div class="t-title">${esc(c.designator || '?')}</div>${rows.join('')}`;
    }
    if (hit.kind === 'pad') {
      return `<div class="t-title">焊盘 ${esc(hit.obj.component_designator || '')}:${esc(hit.obj.num ?? '?')}</div><div class="t-row"><span>网络</span><b>${esc(hit.obj.net_name || '(无)')}</b></div>`;
    }
    if (hit.kind === 'track') {
      return `<div class="t-title">${esc(hit.obj.type)}</div><div class="t-row"><span>网络</span><b>${esc(hit.obj.net_name || '(无)')}</b></div><div class="t-row"><span>层</span><b>${esc(hit.obj.layer_id)}</b></div>`;
    }
    return '';
  };

  document.querySelectorAll('.case-tab').forEach(btn => {
    btn.addEventListener('click', () => switchCase(btn.dataset.case));
  });
  $('btn-fit').addEventListener('click', () => fitToScene(state.afterScene || state.beforeScene));
  $('btn-zoom-in').addEventListener('click', () => {
    const r = cv.canvas.getBoundingClientRect();
    cv.zoomAt(1.25, r.width / 2, r.height / 2);
  });
  $('btn-zoom-out').addEventListener('click', () => {
    const r = cv.canvas.getBoundingClientRect();
    cv.zoomAt(0.8, r.width / 2, r.height / 2);
  });
  $('btn-clear-focus').addEventListener('click', clearFocus);
  $('chk-overlay').addEventListener('change', () => {
    state.opts.overlays = buildOverlayForDiff(state.beforeScene, state.afterScene);
    draw();
  });
  $('chk-labels').addEventListener('change', e => {
    state.opts.settings.labels = e.target.checked;
    draw();
  });
  const handleViewportResize = () => {
    if (resizeRaf) cancelAnimationFrame(resizeRaf);
    resizeRaf = requestAnimationFrame(() => {
      resizeRaf = 0;
      if (!cv) return;
      cv.resize();
      if (state.activeCase === 'local') return;
      const dw = Math.abs(cv.cssW - lastCanvasSize.w);
      const dh = Math.abs(cv.cssH - lastCanvasSize.h);
      if (dw > 16 || dh > 48) {
        fitToScene(state.afterScene || state.beforeScene);
      }
    });
  };
  window.addEventListener('resize', handleViewportResize);
  window.addEventListener('orientationchange', handleViewportResize);
  window.addEventListener('keydown', e => {
    if (e.key === 'f' || e.key === 'F') fitToScene(state.afterScene || state.beforeScene);
    if (e.key === 'Escape') clearFocus();
  });

  // 本地报告查看器
  $('btn-pick-file').addEventListener('click', () => $('local-file').click());
  $('btn-load-sample').addEventListener('click', async () => {
    try {
      const d = await loadCase('case1', './data/case1-declarative.json');
      const damaged = d.stages.find(s => s.id === 'damaged') || d.stages[0];
      renderLocalReportObject(damaged.report, '内置示例：声明式改版回归 · 破坏改版报告');
    } catch (e) {
      const errBox = $('local-error');
      errBox.textContent = `加载示例失败：${e instanceof Error ? e.message : String(e)}`;
      errBox.hidden = false;
    }
  });
  $('local-file').addEventListener('change', e => {
    const f = e.target.files?.[0];
    if (f) renderLocalReportFile(f);
    e.target.value = '';
  });
  const dz = $('drop-zone');
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('dragover'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
  dz.addEventListener('drop', e => {
    e.preventDefault();
    dz.classList.remove('dragover');
    const f = e.dataTransfer?.files?.[0];
    if (f) renderLocalReportFile(f);
  });

  switchCase('case1');
}

init();
