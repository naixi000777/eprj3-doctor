# EPRJ3 Doctor Studio — 数据契约与前端指南（RC3）

> 本文件是前端实现的唯一数据契约。前端基于真实工程 IR 绘制，所有 PASS/FAIL 来自后端确定性逻辑，前端不得自行推导或覆盖正式判定。

## 启动

```
eprj3-doctor studio <project> [--compare AFTER] [--spec design-tests.json] [--baseline baseline.json] [--port 8765] [--no-browser]
```

服务仅绑定 `127.0.0.1`，不上传工程。静态资源来自包内 `src/eprj3_doctor/studio_static/`。

## HTTP API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | `{ok, tool_version}` |
| GET | `/api/state` | 全量状态（见下） |
| POST | `/api/run` | body `{spec?}` → 运行设计测试，返回结果对象 |
| POST | `/api/spec/validate` | body `{spec}` → `{ok, errors[]}` |
| POST | `/api/spec/save` | body `{spec}` → 保存到启动 `--spec` 路径 |
| POST | `/api/spec/generate` | body `{designators[], locks[]}` → 候选规格 |

### `/api/state` 返回结构

```jsonc
{
  "meta": { "tool_version", "mode": "single|compare", "project_name",
            "boards": [{uuid, title}], "spec_path", "baseline_path" },
  "before": { /* 完整 IR，见下 */ },
  "after":  { /* 完整 IR 或 null（single 模式） */ },
  "baseline": { /* inspect 摘要或 null */ },
  "spec": { /* 当前测试规格或 null */ },
  "results": { /* 最近一次 /api/run 结果或 null */ },
  "diff": { "semantic_diff": {...}, "verified_fix": {...} } | null,
  "coverage": { /* before 覆盖率 */ }
}
```

## IR 关键字段（`before` / `after`）

坐标统一含 `_mm`（毫米）与 `_mil`。PCB 原始单位 mil，1mil=0.0254mm。

### `pcb.components[]`
```
id, pcb, pcb_uuid, board_uuid, designator, name, device_uuid,
footprint_uuid, footprint_title, layer_id, x_mm, y_mm, angle,
value, manufacturer_part, supplier_part, attrs{Designator,Footprint,Device,Value,...},
file, line
```
器件本体无精确 courtyard IR —— 用其焊盘中心 ± 焊盘尺寸推导包围盒显示，并标注「焊盘推导包围盒，非精确装配外形」。

### `pcb.pads[]`
```
id("compId:fpPadId"), num, component_id, component_designator, net_name,
layer_id, pad_type, shape, width_mm, height_mm, hole_width_mm, hole_height_mm,
center_x_mm, center_y_mm, plated, source, file, line
```

### `pcb.tracks[]`
```
type: "LINE"|"ARC"|"VIA", id, net_name, layer_id, pcb,
LINE: start_x_mm,start_y_mm,end_x_mm,end_y_mm,width_mm
ARC:  start_x_mm,start_y_mm,end_x_mm,end_y_mm,angle(扫掠角),width_mm
VIA:  center_x_mm,center_y_mm,hole_diameter_mm,via_diameter_mm
```

### `pcb.board_outlines[]`
```
id, pcb, min_x_mm,min_y_mm,max_x_mm,max_y_mm, merged, fragment_count,
geometry: {kind:"rect|polyline|curve|unknown", points_mm:[[x,y]...], closed, commands},
fragments[]（多碎片时，每个含 geometry）
```
用 `geometry.points_mm` 画真实板框多边形；curve/unknown 显示「未覆盖」。

### `pcb.silkscreens[]`
```
id, layer_id, text, component_designator, x_mm, y_mm, min_x_mm..max_y_mm
```

### `nets[]`
```
name, sources[], schematic_pages[], pcb_pad_count, pcb_track_count
```

### `parse_stats` / `parse_warnings` / `board_association`
覆盖率与降级披露。`coverage.coverage_status` ∈ FULL/PARTIAL/MINIMAL。

## 测试结果对象（`/api/run` 返回 / `results`）

```jsonc
{
  "overall_status": "PASS|FAIL|INCONCLUSIVE|ERROR",
  "exit_code": 0|1|2|3,
  "counts": {total, pass, fail, inconclusive, error, skip},
  "coverage_status", "after_summary", "baseline_warnings[]",
  "results": [{
    id, name, status, assertion, target, expected, actual, reason,
    before, after, location:{file,line,x_mm,y_mm,board_uuid,pcb,object_id},
    evidence:[{kind:"displacement_vector", from:[x,y], to:[x,y], mm}],
    suggestion
  }]
}
```

`position_unchanged` 失败时 `actual={displacement_mm, dx_mm, dy_mm, x_mm, y_mm}`，
`evidence` 含位移向量（起点=基线位置，终点=当前位置）——前端据此画原始位置幽灵 + 移动箭头 + 容差标注。

## diff（compare 模式）

`semantic_diff`: `{changes[], deleted_objects[], added_objects[], net_topology_equal, unexpected_changes[]}`。
`changes[]` 项含 `{category, object_id, field, before, after}`。
`verified_fix`: 四态 verdict（PASS/PASS_WITH_REMAINING/FAIL/INCONCLUSIVE）+ no_op/progress/verdict_reason。

## 图层 ID 约定（嘉立创专业版）

1=顶层铜, 2=底层铜, 3=顶层丝印, 4=底层丝印, 11=板框层, 其余内层/机械层按实际存在显示。
前端按 IR 中实际出现的 layer_id 动态生成图层开关，不虚构不存在的层。

## 坐标变换要求

PCB 约定 Y 轴向上；Canvas 屏幕 Y 向下。前端须正确翻转 Y 并处理旋转/镜像/单位，
文档化变换公式。双画布对比必须统一工程坐标系、同步缩放平移，禁止独立自动缩放掩盖偏移。