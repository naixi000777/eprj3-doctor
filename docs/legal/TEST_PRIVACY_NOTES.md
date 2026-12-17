# 公开测试文件中的路径与合成凭据核查

> 核查对象：第二轮公开候选中的 `tests/competition/test_gate_helpers.py`、`tests/test_annular_regression.py`、`tests/test_hardware_constraints.py`。  
> 目的：区分合成测试数据与真实开发机路径；不修改测试以保持 `verification_samples_fingerprint`。

## 1. `tests/competition/test_gate_helpers.py`

- 行 87–88：注释明确写明 `synthetic fixture for dev-path-scanner self-test, not a real machine path`；变量为 `text = "path D:\\dshwork\\x and C:/Users/me/y\nclean line\n"`，用于验证开发机路径扫描器能命中。
- 行 94–95：注释明确写明 `synthetic fixture for secret-scanner self-test, not a real credential`；包含假 OpenAI 形式 key、假 AWS key、假 RSA 私钥头，用于验证密钥扫描器能命中。
- 结论：**合成测试数据，不是真实个人路径或真实凭据**。未删除。

## 2. `tests/test_annular_regression.py`

- 行 16：`FLAGSHIP = Path(r"D:\dshwork\rc3-demo-flagship\before")`。
- 使用方式：仅用于 `@unittest.skipUnless(FLAGSHIP.is_dir(), "旗舰工程不可用")` 的可选真实四层工程回归；该目录不存在时测试跳过，不影响自包含的孔环单位回归。
- 结论：**真实开发机工作区路径，不是合成数据**；不含用户名、邮箱或凭据。为保持样例指纹，本轮未改。
- 建议：未来版本改为环境变量（如 `EPRJ3_FLAGSHIP_BOARD`）或命令行参数；这会改变样例指纹，需 YG 单独批准。

## 3. `tests/test_hardware_constraints.py`

- 行 20：`PROMPT_BADGE = Path(r"D:\dshwork\tmp-realscan\prompt-badge-4layer\board\rev3-4layer")`。
- 使用方式：用于可选真实四层工程 `prompt-badge-4layer` 的集成测试；工程源不随仓库分发，路径不存在时跳过。
- 结论：**真实开发机工作区路径，不是合成数据**；不含用户名、邮箱或凭据。为保持样例指纹，本轮未改。
- 建议：与上项同样参数化；`prompt-badge-4layer` 上游许可不明确，公开候选不附带该工程或其布局截图。

## 4. 与指纹的关系

- `tests/` 属于 `verification_samples_fingerprint`（432 文件）范围，因此上述两处真实路径若改写会使样例指纹变化。
- 本轮公开候选保持样例指纹 `53d3fa14a6681e92d0739d73bf60f3577f2adc9fc28526609b2ba3e013003498` 不变；上述真实路径作为**公开信息/低风险开发机路径**保留，不冒充合成数据，也不掩盖。
