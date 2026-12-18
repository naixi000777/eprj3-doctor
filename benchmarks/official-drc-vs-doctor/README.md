# Official DRC vs EPRJ3 Doctor Benchmark

本目录是公开原生 `.eprj3` 工程上的可审计对照基准。**完整中文报告**见
[`../../docs/OFFICIAL_DRC_BENCHMARK.md`](../../docs/OFFICIAL_DRC_BENCHMARK.md)。

- 清单：[`manifest.json`](manifest.json)（20 案；主样本独立仓库 13 案）
- 机器可读汇总：[`summary.json`](summary.json)
- 原始 API/Doctor 结果：[`raw/`](raw/)（脱敏，逐案可审计）
- 人工差异裁决：[`adjudications.json`](adjudications.json)
- Doctor 阈值对齐：逐案 [`raw/<id>/doctor-config.json`](raw/)（按项目当前官方矩阵动态生成）；[`doctor-official-threshold.json`](doctor-official-threshold.json) 仅为默认 0.10199878mm 模板

主样本摘要（仅单 PCB、官方完整结果；详见报告与 summary）：

- 项目级门禁一致率：8/12 = 66.7%（Wilson 95% CI 39.1%–86.2%）
- E006 可比候选 47，官方 Track↔Track 正例 0，TP/FP/FN=0/47/0
- 官方参照误报率（FP/Doctor候选）：47/47 = 100.0%（Wilson 95% CI 92.4%–100.0%）

第三方工程源码不随本基准再分发。复现命令见完整报告 §8；离线重算：

```powershell
python scripts/benchmark_official_drc.py summarize
python -m unittest tests.test_official_drc_benchmark -v
```
