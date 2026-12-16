# RC3 性能剖析与优化（P1）

> 旗舰工程 prompt-badge-4layer：295 器件 / 719 焊盘 / 2855 走线 / 四层，IR JSON ≈ 2.70MB。
> 复现：`python scripts/rc3_profile.py`（evidence/perf-profile.json）。

## 分阶段剖析（优化前 → 优化后）

| 阶段 | 优化前 | 优化后 | 说明 |
|---|---|---|---|
| parse_eprj3_project | 845ms | 850ms | 解析（未改） |
| run_rules | **2630ms** | **444ms** | clearance 扫描剪枝（5.9x） |
| build_coverage | 2.3ms | 2.0ms | — |
| build_semantic_snapshot | 4.5ms | 4.5ms | — |
| semantic_diff | 16ms | 15ms | — |
| verify_fix | 25ms | 26ms | — |
| run_design_tests | **5377ms** | **113ms** | run_rules 内容哈希缓存命中 |
| run_design_tests_repeat | **5272ms** | **123ms** | 重复验收缓存命中 |
| 首次核心计算合计 | 3482ms | **1301ms** | — |

## 目标达成
- **首次可交互 < 5s**：核心计算 ~1.3s（parse 0.85s + 双 IR run_rules 0.9s）+ 前端渲染。
- **相同工程重复验收 < 1.5s**：run_design_tests ~113ms（缓存命中）。

## 优化手段（真实有效，结果不变）
1. **clearance x 轴扫描剪枝**（rules.py `_check_clearance`）：原 O(n²) 全对遍历（2855 段 ≈ 4M 对）。
   按 bbox min_x 排序后，仅当 `min_x_j ≤ max_x_i + thr` 才比较；因 bbox 间距 ≥ x 方向间距，
   被跳过的对必然 bbox_gap > thr（与原内层剪枝等价）。**保留全部候选对，告警集合不变**
   （dfm-clearance / good-board / 全部 fixture 回归 PASS 验证）。
2. **run_rules 内容哈希缓存**（rules.py `_RULES_CACHE`）：键 = sha256(pcb+sch+nets+devices+cfg 规范化 JSON)。
   重复验收（verify_fix 与 run_design_tests 共享同一 IR）命中缓存，避免重复 2.6s 计算。

## 缓存可靠失效条件
- 键由 IR 电气/几何内容 + 配置共同决定：**IR 任一内容变化或配置变化 → 键变化 → 自动失效**，不会返回陈旧结果。
- 有界策略：缓存条目达上限（24）整体清空；正确性由内容哈希键保证，与淘汰策略无关。
- 缓存只读共享：消费方（run_design_tests/verify_fix/coverage）均只读报告，不修改缓存对象。

## 后续可选优化
- 解析 IR 按 project_tree_sha256 缓存（跨 MCP 调用复用）。
- Studio state_payload 的 diff 懒计算（首屏仅 semantic_diff，verify_fix 按需）。
- clearance 进一步空间网格索引（当前扫描剪枝已满足目标）。

## 浏览器端到端性能（评审 P1，真实 Chrome CDP 测量，口径已修正）

### 口径一：真实冷启动（含服务启动 + 首次解析）
> 复现：`node scripts/rc3_perf_true_cold.mjs`（evidence/perf-true-cold.json）。
> 定义：**CLI studio 进程启动 → 服务就绪 → 浏览器导航 → 画布绘制 → 点击真实元件可交互**。探针超时不计为成功样本。

| 指标 | 中位数 | 最大值 | 样本 |
|---|---|---|---|
| 真实冷启动至元件可交互 | **1826ms** | 1850ms | 3 成功 / 0 超时 |
| 其中服务就绪（启动+首次解析） | ~870ms | — | — |

点击真实元件验证可交互=true。旗舰 prompt-badge-4layer（295 器件 / 2855 走线）。**<5s ✅**。

### 口径二：热条件新标签导航（服务已启动、IR 已解析、缓存命中）
> 复现：`node scripts/rc3_browser_perf.mjs http://127.0.0.1:8770`（evidence/browser-perf.json）。
> **此 534ms 不含服务启动与首次解析**，仅为浏览器+服务已启动条件下新标签导航至初步绘制。不得宣传为含服务启动的冷启动。

| 场景 | 中位数 | 最大值 |
|---|---|---|
| 新标签导航至初步绘制（热条件） | 534ms | 627ms |
| 热启动（同标签 reload） | 374ms | 387ms |
| 重复测试运行 | 163ms | 201ms |
| 缓存失效后重算（规格增删） | 169ms | — |

### 缓存失效条件（可靠）
- run_rules 内容哈希键覆盖：工程文件内容 / 规则配置 / IR 电气几何 → 任一变化键变化 → 自动失效。
- 测试规格变化：规格增删后运行结果计数 2/3→3/4（changed=true）实证。
- 基线 / 可信物料快照变化：基线 semantic_sha256 / 快照 snapshot_sha256 绑定校验，变化即阻断或重算（见 P0-3）。
- 探针超时不计为成功耗时样本（perf-true-cold.json timeouts_excluded）。
