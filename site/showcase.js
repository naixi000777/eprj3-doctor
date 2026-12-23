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
    settings: { grid: true, rulers: true, labels: true, silk: true, dim: true, unit: 'mm', labelThreshold: 18, showLocks: false },
    lockedIds: new Map(),
  },
};

let cv = null;
let lastCanvasSize = { w: 0, h: 0 };
let resizeRaf = 0;

const fitMargin = () => (window.innerWidth <= 600 ? 34 : window.innerWidth <= 900 ? 36 : 44);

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
  state.opts.overlays = {};
  document.querySelectorAll('.item-card.selected').forEach(el => el.classList.remove('selected'));
  document.querySelectorAll('.net-chip.active').forEach(el => el.classList.remove('active'));
  draw();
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
      ghosts.push({ bbox: bcBbox, label: bc.designator });
      arrows.push({ from: [bc.x_mm, bc.y_mm], to: [ac.x_mm, ac.y_mm], color: '#ef4444' });
    }
  }
  return { ghosts, arrows };
}

function badgeCls(status) {
  const s = String(status || '').toUpperCase();
  if (s === 'PASS' || s === 'OK') return 'ok';
  if (s === 'FAIL' || s === 'ERROR') return 'fail';
  if (s === 'WARNING' || s === 'INCONCLUSIVE') return 'warn';
  return 'info';
}

function renderCase1(d) {
  $('stage-section').hidden = false;
  $('archive-section').hidden = true;
  $('case-title').textContent = d.title;
  $('case-subtitle').textContent = d.subtitle;
  $('source-note').textContent = d.source_note;
  $('items-title').textContent = '声明式断言结果（点击定位）';

  const stage = d.stages[state.stageIdx] || d.stages[0];
  state.beforeScene = buildScene(d.before_ir, null);
  state.afterScene = buildScene(stage.after_ir, null);
  syncLayers(state.afterScene);
  state.opts.overlays = buildOverlayForDiff(state.beforeScene, state.afterScene);
  fitToScene(state.afterScene);

  $('stage-banner').textContent = `${stage.label} — ${stage.description}`;

  const sBox = $('stage-list');
  sBox.innerHTML = '';
  d.stages.forEach((st, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `stage-btn${idx === state.stageIdx ? ' active' : ''}`;
    const ok = st.report.overall_status === 'PASS';
    btn.innerHTML = `<span>${esc(st.label)}</span><span class="badge ${ok ? 'ok' : 'fail'}">${esc(st.badge)}</span>`;
    btn.addEventListener('click', () => {
      state.stageIdx = idx;
      clearFocus();
      renderCase1(d);
    });
    sBox.appendChild(btn);
  });

  const c = stage.report.counts;
  $('metrics-box').innerHTML = `
    <div class="metric ${c.pass === c.total ? 'ok' : ''}"><div class="val">${c.pass}/${c.total}</div><div class="lbl">PASS</div></div>
    <div class="metric ${c.fail > 0 ? 'fail' : ''}"><div class="val">${c.fail}</div><div class="lbl">FAIL</div></div>
    <div class="metric"><div class="val">${stage.report.exit_code}</div><div class="lbl">EXIT CODE</div></div>
  `;

  const list = $('items-list');
  list.innerHTML = '';
  stage.report.results.forEach((item, idx) => {
    const card = document.createElement('div');
    card.className = `item-card ${item.status}`;
    const des = item.target?.designator || item.location?.designator || '';
    const net = item.target?.net || item.location?.net_name || '';
    card.innerHTML = `
      <div class="item-head"><span class="badge ${badgeCls(item.status)}">${esc(item.status)}</span><span class="item-id">${esc(item.id)}</span><span class="item-meta">${esc(des || net)}</span></div>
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
  state.opts.overlays = {};
  fitToScene(state.afterScene);

  $('stage-banner').textContent = `${stage.label} — ${stage.description}`;

  const sBox = $('stage-list');
  sBox.innerHTML = '';
  d.stages.forEach((st, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `stage-btn${idx === state.stageIdx ? ' active' : ''}`;
    const hasErr = st.findings.length > 0;
    btn.innerHTML = `<span>${esc(st.label)}</span><span class="badge ${hasErr ? 'fail' : 'ok'}">${esc(st.badge)}</span>`;
    btn.addEventListener('click', () => {
      state.stageIdx = idx;
      clearFocus();
      renderCase2(d);
    });
    sBox.appendChild(btn);
  });

  $('metrics-box').innerHTML = `
    <div class="metric ${stage.findings.length ? 'fail' : 'ok'}"><div class="val">${stage.findings.length}</div><div class="lbl">ERROR</div></div>
    <div class="metric ok"><div class="val">${stage.e008_summary.objects_checked}</div><div class="lbl">E008 建模网</div></div>
    <div class="metric warn"><div class="val">${stage.e008_summary.indeterminate_count}</div><div class="lbl">POUR 披露</div></div>
  `;

  const list = $('items-list');
  list.innerHTML = '';
  if (!stage.findings.length) {
    const okCard = document.createElement('div');
    okCard.className = 'item-card PASS';
    okCard.innerHTML = `<div class="item-head"><span class="badge ok">PASS</span><span class="item-id">E007/E008</span></div><div class="item-msg">所有可完整建模的 6 个已布线网络均单分量连通。</div>`;
    list.appendChild(okCard);
  }
  stage.findings.forEach(f => {
    const card = document.createElement('div');
    card.className = 'item-card FAIL';
    const net = f.location?.net_name || f.extra?.net_name || '';
    const comps = f.extra?.components || [];
    const compDesc = comps.map((c, i) => `分量${i + 1}: ${(c.pads || []).map(p => `${p.designator}:${p.pad_num}`).join(', ') || '孤立铜'}`).join(' | ');
    card.innerHTML = `
      <div class="item-head"><span class="badge fail">${esc(f.rule_id)}</span><span class="item-id">${esc(net)}</span></div>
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
    card.className = 'item-card INCONCLUSIVE';
    card.innerHTML = `
      <div class="item-head"><span class="badge warn">${esc(ind.object_type)}</span><span class="item-id">${esc(ind.net_name)}</span></div>
      <div class="item-msg">未建模铜皮，保守披露不猜结论</div>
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
  $('items-title').textContent = 'E008 已建模网络（绿色为新解锁旋转焊盘网）';

  state.beforeScene = buildScene(d.before_ir, null);
  state.afterScene = state.beforeScene;
  syncLayers(state.afterScene);
  state.opts.overlays = {};
  fitToScene(state.afterScene);

  const e = d.e008;
  $('stage-banner').textContent = `ESP32 天气站原板 · ${e.evaluated_count} 网完整建图（含 ${e.unlocked_rotated_nets.length} 个旋转焊盘新解锁网）· ${e.indeterminate_count} 个对象保守披露`;

  $('metrics-box').innerHTML = `
    <div class="metric ok"><div class="val">${e.evaluated_count}</div><div class="lbl">建模网络</div></div>
    <div class="metric warn"><div class="val">${e.indeterminate_count}</div><div class="lbl">保守披露</div></div>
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

  const indHeader = document.createElement('div');
  indHeader.className = 'item-meta';
  indHeader.style.marginTop = '8px';
  indHeader.textContent = `保守披露不可判定对象（${e.indeterminate_count}）：`;
  list.appendChild(indHeader);

  e.indeterminate_objects.forEach(ind => {
    const card = document.createElement('div');
    card.className = 'item-card INCONCLUSIVE';
    card.innerHTML = `<div class="item-head"><span class="badge warn">${esc(ind.object_type)}</span><span class="item-id">${esc(ind.net_name)}</span></div><div class="item-meta">${esc(ind.reason)}</div>`;
    list.appendChild(card);
  });
}

function renderLocalReportFile(file) {
  const errBox = $('local-error');
  const resBox = $('local-result');
  errBox.hidden = true;
  resBox.hidden = true;
  resBox.innerHTML = '';
  const reader = new FileReader();
  reader.onload = () => {
    try {
      const obj = JSON.parse(String(reader.result || ''));
      if (!obj || typeof obj !== 'object' || Array.isArray(obj)) {
        throw new Error('根节点必须是 JSON 对象');
      }
      if (Array.isArray(obj.results)) {
        const c = obj.counts || {};
        resBox.innerHTML = `<div class="panel"><b>声明式测试 / 回归报告</b> · <span class="badge ${badgeCls(obj.overall_status)}">${esc(obj.overall_status || 'DONE')}</span> · 共 ${obj.results.length} 条（PASS ${c.pass ?? '-'} / FAIL ${c.fail ?? '-'}）</div>`
          + obj.results.map(r => `<div class="item-card ${esc(r.status)}"><div class="item-head"><span class="badge ${badgeCls(r.status)}">${esc(r.status)}</span><span class="item-id">${esc(r.id)}</span><span class="item-meta">${esc(r.assert || '')}</span></div><div class="item-msg">${esc(r.name || r.message || r.reason || '')}</div></div>`).join('');
        resBox.hidden = false;
      } else if (Array.isArray(obj.findings) && obj.summary) {
        const s = obj.summary;
        resBox.innerHTML = `<div class="panel"><b>离线体检报告</b> · <span class="badge ${s.passed ? 'ok' : 'fail'}">${s.passed ? 'PASS' : 'FAIL'}</span> · 共 ${obj.findings.length} 条（error ${s.error ?? 0} / warning ${s.warning ?? 0}）</div>`
          + (obj.findings.length
            ? obj.findings.map(f => `<div class="item-card ${esc(f.severity)}"><div class="item-head"><span class="badge ${badgeCls(f.severity)}">${esc(f.rule_id)}</span><span class="item-meta">${esc(f.location?.designator || f.location?.net_name || '')}</span></div><div class="item-msg">${esc(f.message)}</div></div>`).join('')
            : '<div class="item-card PASS"><div class="item-msg">0 finding，当前规则范围内未发现问题。</div></div>');
        resBox.hidden = false;
      } else {
        throw new Error('未识别格式：需要包含 results（test/regression）或 findings + summary（check）');
      }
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
  if (isLocal) {
    $('stage-section').hidden = true;
    $('archive-section').hidden = true;
    $('case-title').textContent = '本地报告 JSON 查看器';
    $('case-subtitle').textContent = '无需安装 Python 或命令行，直接拖入你跑出来的 Doctor JSON 报告即可在浏览器中查看结果。';
    $('metrics-box').innerHTML = '';
    $('items-list').innerHTML = '<div class="item-meta">请从右侧选择或拖放 JSON 文件。</div>';
    return;
  }

  try {
    if (caseKey === 'case1') renderCase1(await loadCase('case1', './data/case1-declarative.json'));
    else if (caseKey === 'case2') renderCase2(await loadCase('case2', './data/case2-emc-e008.json'));
    else if (caseKey === 'case3') renderCase3(await loadCase('case3', './data/case3-esp32-e008.json'));
  } catch (e) {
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
      return `${c.designator || '?'}\n${c.footprint_title || ''}\n${c.value || ''}`.trim();
    }
    if (hit.kind === 'pad') return `焊盘 ${hit.obj.component_designator || ''}:${hit.obj.num ?? '?'}\n网络: ${hit.obj.net_name || '(无)'}`;
    if (hit.kind === 'track') return `${hit.obj.type} 网络: ${hit.obj.net_name || '(无)'}\n层: ${hit.obj.layer_id}`;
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
