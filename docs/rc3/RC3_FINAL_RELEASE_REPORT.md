# RC3 正式发布后交付报告

#嘉立创EDA AI生态热身赛 · 工具生态赛道

> 状态：**已合并 main + rc3 Pre-release 发布**。正式比赛提交表单/社区首帖/联系外部用户/视频公开发布由负责人本人处理。
> 发布后停止主动技术扩张，仅响应真实试用反馈与明确缺陷。

## 1. 最终 main commit
**027030790f47238a6ea4ee0c93398bfb267fe8b6**（Merge RC3 candidate）。
https://github.com/naixi000777/eprj3-doctor/commit/027030790f47238a6ea4ee0c93398bfb267fe8b6

## 2. 产品源代码冻结 SHA 及 tree hash
- **src tree hash：799e7b03f987052ca19a9c63fa86daef99050c6a**（main 与 rc3 标签一致，已核验）。
- 源码冻结提交链：6a97d96（核心）→ b04a787（测试）→ ad1229b（文档证据，src 首次冻结于此）；后续仅文档/脚本/证据。
- rc3 标签指向 main 合并 commit 0270307。

## 3. PR 合并链接
https://github.com/naixi000777/eprj3-doctor/pull/2 （MERGED，2026-12-16T16:47:30Z，merge commit 0270307）。
草稿→正式→正常合并（merge commit，无强制推送、无绕过分支保护）。

## 4. 最新 CI 链接
- main CI：https://github.com/naixi000777/eprj3-doctor/actions/runs/49850631948 （全 5 job 绿）。
- 候选 PR CI（HEAD 9b35fe5）：https://github.com/naixi000777/eprj3-doctor/actions/runs/49850212782 （全 5 job 绿）。
- job：release-verification（ubuntu 3.10/3.11/3.12 + windows 3.11）+ upstream-compatibility。

## 5. rc3 标签及 Release 链接
- rc3 annotated tag：tag object 3a121539aa8e7c5fe794593dced535e46d737bd5 → commit 0270307。
- **Release（Pre-release）：https://github.com/naixi000777/eprj3-doctor/releases/tag/rc3**

## 6. 最终测试实际统计
**537 项测试 / 536 通过 / 1 平台跳过 / 零失败 / 零错误**。
offline 534/533/1 环境 skip；官方格式集成 3/3。相比 RC2（376）新增 161 项。18 断言、13 MCP 工具。
（不宣传"537 全部通过"；1 项为 Windows 符号链接权限平台 skip。）

## 7. 模型矩阵及实际支出
- RC3 候选同版本重跑：**12 组 / 3 厂商 / 3 模型**（qwen4-max、kimi-k3.1-pro 经免钥本地反代；gemini-4-hydrogen-high 经 agy 订阅 CLI）。
- 总 token 70827；**实际支出 ¥0**（免钥反代 + 订阅 CLI，无新增付费）；1 次重试（qwen client-native-minimal 事实校验幻觉 R2→重试 OK）。
- DeepSeek/GLM/MiniMax uuapi 密钥不在环境变量→停止付费部分、未重跑、不虚构（RC2 历史归档保留标注）。
- 证据：evidence/model-matrix-rc3.json、docs/rc3/MODEL_MATRIX_RC3.md。

## 8. 外部用户最短安装命令
```bash
pip install git+https://github.com/naixi000777/eprj3-doctor.git@rc3
eprj3-doctor --version
```

## 9. 一键 Studio 演示命令
```bash
git clone https://github.com/naixi000777/eprj3-doctor.git && cd eprj3-doctor
git checkout rc3 && pip install .
python scripts/rc3_demo_prepare.py --out ../rc3-demo --studio
# 浏览器 http://127.0.0.1:8765 → 运行测试 → 点 T001 失败 → 画布定位 J1 + 位移箭头（1.2mm，超 0.05mm 容差 24 倍）
```
自包含：无需 EDA 客户端/模型 API/外部工程源/开发机路径；从仓库内署名 MIT fixture 派生到独立目录，不覆盖用户工程。

## 10. 净室复现（公开 rc3 标签）
从公开 rc3 标签全新克隆（head 0270307 / src 799e7b03）→ 新 venv 正式 wheel（site-packages）→ 清空 PYTHONPATH 仓外：
verify --integration 537/536/0/0/1skip；评委一键入口 before PASS(exit0)/after-moved FAIL(exit1)。**ALL_PASS=True**（evidence/release-smoke/）。

## 11. 最终主视频录制清单
- [ ] 0:00–0:30 开场钩子「AI 改板告警归零≠设计正确」。
- [ ] 0:30–1:20 案例二：Studio 锁定 J1→双画布→2mm 偏移红横幅（0.05mm 容差 40 倍；常规无新增 error）。
- [ ] 1:20–2:20 案例一：跨文档物料对照→权威物料不一致（C23189 官方 0603WAF5601T5E/5.6k）→同步 C25804 通过。
- [ ] 2:20–3:10 案例三：删器件/关规则/基线篡改被拦截（四态判定）。
- [ ] 3:10–3:40 独立 Agent 自然语言→规格→验收闭环。
- [ ] 3:40–4:00 净室 wheel 安装+537/536 回归+CI 全绿+口号+#嘉立创EDA AI生态热身赛。
- 脚本：docs/rc3/DEMO_MATERIALS.md（4 分钟主视频 + 60 秒社区短视频 + 封面/社区文案）。

## 12. 需要负责人本人执行的事项
1. 录 4 分钟主视频 + 60 秒社区短视频并公开发布。
2. 社区首帖发布（DEMO_MATERIALS.md 文案）。
3. 核对赛事表单并正式提交（保留 #嘉立创EDA AI生态热身赛）。
4. 联系外部用户试用、跟进反馈。
5. （可选）提供 uuapi 密钥 + ≤¥50 预算补齐 DeepSeek/GLM/MiniMax 的 RC3 同版本矩阵证据。
6. （可选）将 Pre-release 转正式 Release（待比赛提交后）。

## 已知局限（如实）
官方完整 pin-pad 映射 + 在线网表交叉为可选增强（headless API 空/未实现）；引脚拓扑可靠子集；离线 DFM 有限几何预检查不替代官方完整 DRC。详见 KNOWN_LIMITATIONS.md。