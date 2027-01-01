---
name: dearcygui-wheel-update
description: "Use when installing and verifying an externally built DearCyGui wheel in a consumer project's Python environment; selects the matching wheel ABI, scopes the update to the requested venv, and validates the package with its supplied demo without rebuilding DearCyGui."
---

# DearCyGui Wheel Update

Use this skill to install a prebuilt DearCyGui wheel into a consuming project's environment and verify the updated runtime. This workflow does **not** rebuild DearCyGui.

## Select the Target Wheel

1. Identify the exact consumer venv used by the target project. Do not install into the upstream build environment or system Python.
2. Query that interpreter's version, ABI, and platform (for example: `python -c "import sys, sysconfig; print(sys.version); print(sysconfig.get_config_var('SOABI')); print(sysconfig.get_platform())"`).
3. Choose the wheel matching all target tags. Distinguish standard CPython wheels from free-threaded CPython (`cp314t`) and PyPy wheels. Do not choose by version number alone.
4. Install only that wheel into the target venv. If its dependencies are already provisioned, use `--no-deps` to avoid unrelated package changes:

```powershell
C:\path\to\consumer\.venv\Scripts\python.exe -m pip install --force-reinstall --no-deps C:\path\to\matching\dearcygui-...whl
```

Do not edit vendored package files or copy the upstream demo into the consumer repository. Do not modify the upstream demo.

## Verify the Installed Runtime

Use the same consumer interpreter for every probe. Check metadata and the imported module path:

```powershell
C:\path\to\consumer\.venv\Scripts\python.exe -c "import dearcygui, importlib.metadata as m; print(m.version('dearcygui')); print(dearcygui.__file__)"
```

Probe the public symbol/properties needed by the consumer feature; installed metadata alone does not establish API availability. Run the upstream-provided demo directly with the consumer venv's interpreter. For visual or interactive changes, launch the actual GUI and verify the feature in the rendered view. A successful import or process startup is not visual acceptance. Close the demo normally where possible; report display/runtime limitations instead of claiming visual verification.

Keep the update scoped to the requested environment and wheel. Do not rebuild DearCyGui, alter the upstream demo, or update another environment unless explicitly requested.
