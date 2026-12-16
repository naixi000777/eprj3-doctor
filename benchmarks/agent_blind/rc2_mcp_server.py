"""RC2 MCP 服务启动包装器：强制加载本工作树 src（绕过指向主仓库的 editable 安装）。

供 MCP Inspector 等外部宿主以 `python benchmarks/agent_blind/rc2_mcp_server.py` 拉起，
确保协议验证针对 RC2 代码而非环境里残留的 rc1 editable 安装。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from eprj3_doctor.cli import main  # noqa: E402

sys.argv = ["eprj3-doctor", "mcp"]
raise SystemExit(main())