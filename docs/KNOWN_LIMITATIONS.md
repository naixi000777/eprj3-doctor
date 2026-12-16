# 已知局限与诚实披露清单

> 评审 §9 口径：把「已知局限」显式写出来，比隐藏缺陷更能获得专家信任。
> 本清单与 coverage 字段（docs/COVERAGE.md）配合：报告自证覆盖范围，本文档自证能力边界。

## 1. 解析覆盖边界
- 仅支持**已验证的嘉立创 EDA 专业版 V3 文件夹工程**（.eprj3 索引 + sch/pcb/panel 源文件）；云端工程、2.x JSON 行格式、加密/私有化变体不在覆盖内。
- 铺铜（FILL/铜区）、热焊盘、铜区孤岛不在 IR 内 → 相关间距/载流检查**显式不覆盖**（E006 声明）。
- ARC 板框、RECT 板框、R 路径旋转 bbox 未实现（真实压测 5 工程未触发；列为待办而非隐藏）。
- 畸形数值字段降级为 warning 并记入 parse_warnings/skipped_objects，不崩溃但**该对象相关检查记 NA**。
- 末行无行尾终止符的删除标记（`...||`）被记为 head_parse_error_records（单列，不计 unknown）；good-board 仍 FULL，局限在 COVERAGE.md §6 披露。
- 碎片化开放 POLY 板框合并为并集 bbox（带 fragment_count 溯源）；合并是近似，非精确轮廓。

## 2. 规则语义边界
- **E001 悬空检测**：未识别 No Connect 标志、隐藏电源引脚、多单元器件、层次网络/总线/Net Port 的完整语义；当前把「未连导线/网络标识/同坐标引脚」判悬空，属**基于设计习惯的可疑推断**，真实设计中可能存在正常例外 → 欢迎误报反馈（社区帖三个问题之一）。严重度 error 的适用性待社区反馈校准。
- **E002/E005 位号作用域**：当前按工程全局建立位号集合；**多板工程（两个 Board 各有 R1）会被判重复**——已知局限，板级隔离（project→board→document→component→primitive 稳定键）列为真实工程压测首要待办。
- **E004 线宽/载流**：网络名匹配（VCC/5V…）仅为**用户配置的策略提醒**（width_policy_violation）；IPC-2221 估算（estimated_ampacity_warning）依赖铜厚/温升假设，名称不代表真实电流；缺电流/铜厚/温升依据时记 insufficient_input 语义（extra.violation_kind 区分）。不宣称「按名称判定电流不够」。
- **E006/W004/W005**：有限几何范围预检查/同心孔子集/统计建议，见 docs/DFM_RULES.md 不覆盖声明；不替代投板前完整 DRC 与制造商审查。
- **W001 丝印包围盒**：按字数×字号估算文本宽度，非真实字形轮廓；旋转按 origin+angle 变换包围盒，保守近似。

## 3. 修复与验证边界
- apply-fix 仅 safe 动作（丝印平移/线宽加宽/位号分配），**副本输出或强制备份**；位号分配后需人工同步 PCB（否则 E005，前置条件已声明）。
- 直接文本修改为实验后端；正式写入后端以官方对象 API 探针结论为准（EDA_CROSSCHECK §14）。
- verify_fix 语义 Diff 覆盖 PCB 侧拓扑/对象/丝印；**原理图连通性（引脚→网络映射）不在 IR**，sch 侧语义变化仅覆盖器件增删/位号/封装属性 → 显式披露。
- round-trip 容差为建议初始值（坐标 0.001mm 等），非嘉立创官方精度承诺；空操作对照抖动基线见 EDA_CROSSCHECK §15。

## 4. AI 层边界
- 系统 prompt 反幻觉是**约束而非保证**；事后事实校验 scripts/validate_ai_runs.py 对归档输出做位号/网络越界检查（示例性引用单独标注）。
- temperature=0 不保证逐字复现；跨厂商比较以请求体 SHA 一致为准。
- agy 适配器返回不含模型 id：身份链 = requested --model + 本机模型清单 + conversation_id + CLI 版本（docs/ai-runs/google-adapter-identity.txt）。
- mock / 真实调用 / 历史重放三类记录分列标注；AI 失败降级不改变静态结论与退出码。

## 5. 第三方工程复现边界
- 真实工程不 vendor 进 MIT 仓库（许可证不兼容）；docs/real-projects-manifest.json 提供 source_url/pinned revision/license/retrieved_at/project_tree_sha256/复现命令；评委自行克隆核对哈希后复现。
- 需登录/不可再分发/版本无法固定的案例标为**外部实测记录**，并附自造最小回归 fixture（tests/fixtures/real-boundary-*）。
- 报告匿名化聚合、不挂人；二次公开单独征得同意。

## 6. 隐私与安全
- MCP 全工具只读；可选 EPRJ3_MCP_ALLOWED_ROOTS 允许根 + 符号链接越界拒绝 + 单文件 64MB 上限。
- 工程内文本字段一律按数据处理，不拼入有指令权的 AI 消息；AI 诊断默认关闭。
- 脱敏诊断包 --diagnostic-bundle 默认去除路径/用户名/工程名/网络名/位号/型号/BOM/坐标；写包后打印清单供预览。
- API key 仅环境变量；归档/日志/示例零密钥（每次运行扫描断言）。
