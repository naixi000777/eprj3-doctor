# 多板位号作用域与显式 NC 语义（P1.4 / P1.5，2026-12-16）

## 探针结论（官方格式文档 + 索引实测，非推测）

- **NC 磁盘形态**：`ATTR` 记录 `key="NO_CONNECT"`（官方 primitives/SCH_PAGE/attr.md 开放键集合列明「NO_CONNECT —— 非连接标识」）；`parentId` 为引脚 id：符号页引脚=PIN 行 id；图页元件引脚=运行时派生 id（`${符号id}${item.id}`，盘上无 PIN 行）。parser 以 `{sp.id, sym+sp.id, sym-sp.id}` 三形态匹配。
- **板关联**：`.eprj3` 索引 `profile.boards{uuid}` / `profile.schematics{uuid, board}` / `profile.sheets{uuid, schematic_uuid}` / `profile.pcbs{uuid, board}`。页→schematic→board；PCB→board。
- 多板 fixture 为**合成**（复制 Board1 文档重写 uuid + 索引关联），来源与构建脚本 `scripts/build_scope_nc_fixtures.py` 注明；NC fixture 基于客户端原生工程副本加 NO_CONNECT ATTR。

## 语义规则

- **E002**：重复判定按 board 作用域；跨板同名位号不报；同板重复仍报。关联不明的页按 `unk:<page_uuid>` 保守分组（不跨页误比），并在 coverage 披露。
- **E005**：按「该 board 关联原理图器件 vs 该 board PCB 元件」比较；关联不明对象不参与跨板误比；finding.extra.board 标明板级归属。
- **E001**：显式 NC 引脚豁免悬空；**非 NC 空网络引脚仍报**；不把所有空网络统一豁免。
- **coverage**：`board_association_unknown` 非空 → coverage_status 降为 PARTIAL；E005 reason 注明「关联不明对象未参与比较: n」。

## 验收证据

- `tests/test_multiboard.py`：跨板不报 / 同板报 / E005 板级 / unknown 标记 PARTIAL / 单板回归（12/21/25/2 + 0 findings）。
- `tests/test_nc.py`：NC 豁免 / 非 NC 仍报 / 删 NC 恢复告警 / 空网络不 blanket 豁免 / fixture  totals。
- fixtures：`multiboard-scope`（error=3：E002×2 同板 + E005×1）、`nc-minimal`（error=4 warning=1）。

## 局限

- 派生引脚 id 形态以官方文档为准并按三形态兼容；若客户端未来改形态需更新匹配。
- 层次网络/总线/多单元器件的 NC 语义未覆盖（KNOWN_LIMITATIONS）。
- 合成多板 fixture 非客户端原生多板工程；客户端原生多板实测列为后续社区/压测扩展项。