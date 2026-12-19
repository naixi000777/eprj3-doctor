# EPRJ3 Doctor · 改版验收与基线回归

**AI 说“已完成”，体检也没新增告警，连接器却已经偏了 1.27 mm。** 与以通用规则扫描给整板打分的同名体检类工具区分，EPRJ3 Doctor 的主线是“改版验收与基线回归”：把你写下的设计意图变成可执行断言，以冻结基线逐条判断改版守住或破坏了什么。

```sh
python -m pip install https://github.com/naixi000777/eprj3-doctor/releases/download/v0.4.1/eprj3_doctor-0.4.1-py3-none-any.whl
eprj3-doctor demo
```

![EPRJ3 Doctor：改前 5/5 PASS，改坏 1 PASS/4 FAIL，修好后 5/5 PASS](docs/assets/readme-pass-fail-pass.png)

**视频：** [完整项目使用指南（B站 · BV1qMUvzeEma）](https://www.bilibili.com/video/BV1qMUvzeEma/) · [88 秒证据短片：AI 说已完成，Doctor 报失败（B站 · BV1BMUvzeEus）](https://www.bilibili.com/video/BV1BMUvzeEus/)

## MCP 启动

`eprj3-doctor mcp` 启动供 AI 宿主调用的 stdio MCP 服务器；宿主配置加入 `mcpServers`：
```json
{"mcpServers":{"eprj3-doctor":{"command":"eprj3-doctor","args":["mcp"]}}}
```
工具列表、其他宿主入口与排障见 [docs/MCP.md](docs/MCP.md)。

## 旧许可遗留：可核验的合规说明

旧风险有明确范围：上游 `easyeda/eprj3-format @ 211ebee8cb269a7c7b05950e4f9f1d443b293859` 未声明许可证，旧 v0.2.1 树曾含 11 个旧派生目录、265 个文件；历史 `rc3` 标签仍保留 14 张未明确许可的旗舰 PNG，旧 v0.2.0/v0.2.1 的 tag、Release 附件与 Git 历史没有撤回或重写，这些历史风险至今未清偿。对**当前树和新发行物**，仓库把整改做成可重算的证据：`evidence/license_fixture_audit.json` 逐文件锁定 **12 个明确 MIT 的样例根、5 个项目原创根**；`evidence/license_legacy_blocklist.json` 固定了 13 个无许可旧文件的 SHA-256 与来源指纹，当前树命中同字节、同源改写或未登记内容都会令门禁失败；`scripts/verify_provenance.py --all-tree` 对当前工作树实跑为 `unresolved=0 / violations=0 / PASS`，`--release-zips` 对 v0.4.1 的 wheel 49、sdist 141、源码 1630、Windows ZIP 1232、扩展 eext 16 个文件逐一扫描通过。当前 v0.3.4 扩展内嵌 Apache-2.0 全文（10,882 B，SHA-256 `4822eb00…6222e4`）与修改说明；旧历史许可、个人隐私边界和未关闭事项逐项见[第三方来源记录](docs/legal/THIRD_PARTY_PROVENANCE.md)、[许可审计](docs/legal/THIRD_PARTY_LICENSES.md)与[已知限制](docs/KNOWN_LIMITATIONS.md)。以上证明的是当前树/新附件的来源台账与扫描结果，旧历史归档的法律状态保持原样。

#嘉立创EDA AI生态热身赛
