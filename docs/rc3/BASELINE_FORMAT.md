# 工程基线格式 eprj3-doctor.baseline/v1

> 基线冻结「工程当时的真实语义」，不判定历史设计决策正确性。
> 基线生成（baseline create）与验收（test/regression）是不同操作。

## 顶层结构

```jsonc
{
  "schema_version": "eprj3-doctor.baseline/v1",
  "tool_version": "0.1.0",
  "created_at": "2026-12-16T13:46:37Z",   // 易变，不参与语义哈希
  "project": { "name", "boards": [{uuid,title}], "files": {...} },
  "source": {                              // 原始字节锚点（与语义哈希分离）
    "project_tree_sha256": "<sha256>",     // 排序后的 (相对路径, 文件哈希) 列表哈希
    "file_hashes": { "pcb/PCB1.epcb2": "<sha256>", ... }  // 正斜杠相对路径，跨平台一致
  },
  "semantic_sha256": "<sha256>",           // 语义快照规范化 JSON 哈希（信任锚点）
  "snapshot": { /* 见下 */ }
}
```

## snapshot 内容

- `components[]`：id/board_uuid/pcb/designator/name/device_uuid/footprint_uuid/footprint_title/
  layer_id/x_mm/y_mm/angle/value/manufacturer_part/supplier_part/attrs。**剔除 file/line**。
- `pads[]`：id/component_id/component_designator/num/net_name/layer_id/pad_type/shape/plated/
  center_x_mm/center_y_mm/width_mm/height_mm/hole_width_mm/hole_height_mm。
- `tracks[]`：id/type/pcb/net_name/layer_id/start/end mm/width_mm/angle/center mm/hole/via diameter。
- `outlines[]`：id/pcb/bbox mm/merged/fragment_count/geometry{kind,points_mm,closed}/fragments[]。
- `silkscreens[]`：id/pcb/layer_id/text/component_designator/x/y mm/bbox mm。
- `nets[]`：name/sources/schematic_pages/pcb_pad_count/pcb_track_count。
- `boards[]`：uuid/title/board_uuid/kind。
- `bom[]`：体检 BOM 快照。
- `findings[]`：{fid, rule_id, severity, designator}（稳定指纹，供 no_new_findings 跨快照对齐）。
- `config`：{config_sha256, profile, enabled_rules[], disabled_rules[]}。
- `coverage`：{coverage_status, documents_parsed, records_recognized, unknown_record_types, skipped_objects_count}。
- `limits[]`：已知能力边界披露。

## 可复现性

- 语义快照剔除绝对路径、行号、时间戳、记录排序噪声（所有数组按稳定 id/name 排序）。
- 语义哈希 = `sha256(json.dumps(snapshot, sort_keys=True, ensure_ascii=False, separators=(",",":")))`。
- 行号漂移不改变语义哈希（已有测试验证）。
- 原始文件哈希键统一正斜杠，跨 Windows/POSIX 一致。
- 跨目录复现：快照不含 root_dir/index_file 绝对路径。

## 信任锚点与防篡改边界

- `spec.baseline.sha256` 应等于基线 `semantic_sha256`。验收时检测「基线被单独改动」
  （`baseline_sha256_mismatch` 警告）。
- **重要**：同一文件内可同时修改的哈希不构成防篡改证明。真正的信任锚点应由调用方/CI
  独立保管（如把 semantic_sha256 存入 CI 变量或签名清单）。工具不自动降低约束以使测试通过。

## CLI

```
eprj3-doctor baseline create <project> -o baseline.json [--profile ...] [-c config.json]
eprj3-doctor baseline inspect baseline.json
```