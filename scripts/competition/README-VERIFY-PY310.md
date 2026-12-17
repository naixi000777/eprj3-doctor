# Python 3.10 verification tool compatibility

`eprj3_doctor` and the installed CLI/MCP/Studio runtime keep **zero third-party runtime dependencies** (`pyproject.toml` `dependencies = []`). The compatibility fallback here is only for the repository's quality-gate / validation tools under `scripts/competition/`.

## What is needed

- **Python 3.11 / 3.12**: no extra package. `scripts/competition/qa_toml.py` uses the standard library `tomllib`.
- **Python 3.10**: install the pure-Python TOML 1.0 backport declared in `requirements-verify-py310.txt` before running `scripts/verify.py`, `python -m competition.qa_gate`, or tests that import `qa_gate`/`qa_source`.

```powershell
# Online, Python 3.10 verification environment
python -m pip install -r scripts\competition\requirements-verify-py310.txt

# Offline, Python 3.10 verification environment
# Prepare a wheelhouse on an online machine (reproducible cross-Python pure wheel):
python -m pip download --only-binary=:all: --dest wheelhouse `
  --python-version 3.10 --platform any --implementation py --abi none tomli==2.5.0
python -m pip install --no-index --find-links wheelhouse -r scripts\competition\requirements-verify-py310.txt
```

The requirement uses the environment marker `python_version < "3.11"`; on Python 3.11+ the column installs nothing.

## What is not changed

- `pyproject.toml` `[project].dependencies` remains `[]`.
- `tomli` is not imported by `src/eprj3_doctor/**`, is not a Windows runtime dependency, and is not embedded in the frozen `.eext` or other release assets.
- `qa_toml.py` performs complete TOML 1.0 parsing (no regex parsing, no pip internals).
