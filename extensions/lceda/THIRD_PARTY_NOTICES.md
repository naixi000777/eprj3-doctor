# Third-Party Notices

EPRJ3 Doctor（`eprj3-doctor-lceda`）自有源码（`src/`、`iframe/`、`scripts/`、`docs/` 等）按 MIT License 发布，全文见同目录 [LICENSE](./LICENSE)；该文件也保留第三方归属说明。

## easyeda-api-sdk template — Apache-2.0

- 上游：`https://github.com/easyeda/easyeda-api-sdk`，`easyeda-api-sdk` 版本 `1.6.32`，作者 JLCEDA `<support@lceda.cn>`，许可 Apache License 2.0。
- 模板清单初始化锚：commit `4a474e7299f604e636ec97c11627cd5b69bf64b3`（2026-12-08T17:32:54+08:00，`ci(deps): #100000 update pro-api-types`）；本扩展的 `.sdk-manifest.json`（641 字节）与该提交原始字节一致。此锚不等同于声称整个 `extensions/lceda` 目录来自该单一提交。
- 上游该提交 `LICENSE` 原文 10,882 字节，SHA-256 `4822eb00dda345a406cc96b8dc352f5d851c5fb216c0fcc14190a107b56222e4`；完整条款（含 `Copyright [2024] JLCEDA` 与附录）原字节内嵌为 `LICENSES/Apache-2.0.txt`，不以链接或节选替代。
- 审计所查上游 revision 未发现 `NOTICE` 文件；该事实仅覆盖已审计 revision，不对全部历史作绝对断言。
- 本地修改声明：
  - `build/utils.ts`：文件头新增 `Modified by EPRJ3 Doctor contributors` 声明；本地既有改动为打包前 `fs.ensureDirSync(path.dirname(outputPath))` 确保输出目录存在。
  - `build/packaged.ts`：文件头新增 `Modified by EPRJ3 Doctor contributors` 声明；本地新增打包前对 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt` 的必需条目校验。

以上修改均为 EPRJ3 Doctor contributors 对 Apache-2.0 模板的修改，仍按 Apache-2.0 提供；详见 `LICENSES/Apache-2.0.txt`。`scripts/prepare-licenses.mjs` 在每次构建前校验原文字节长度/哈希，`npm run build` 生成的新版本 `.eext` 会同时包含 `LICENSE`、`THIRD_PARTY_NOTICES.md`、`LICENSES/Apache-2.0.txt`。

构建期与运行时依赖（含 `@jlceda/pro-api-types`、`esbuild`、`eslint`、`playwright-core` 等，均为开发依赖）的许可归各自作者所有；开发依赖不进入扩展包运行时。演示工程及其他第三方署名以仓库根级 `THIRD_PARTY_NOTICES.md` 与 `docs/legal/THIRD_PARTY_PROVENANCE.md` 为准。
