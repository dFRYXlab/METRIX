"""Execute an existing notebook's code cells locally and save a copy with the real captured outputs.

nbclient/jupyter are not installed in this environment, so this documented harness runs the code
cells in order in one namespace (matplotlib Agg), captures stdout/stderr and IPython-style
display(Markdown/Image) calls, and writes `<name>.executed.ipynb` next to the source. The source
notebook is not modified. No output is fabricated: every output comes from this execution.

Usage: python scripts/execute_notebook_local.py notebooks/02_METRIX_v1_results.ipynb
"""

from __future__ import annotations

import base64
import contextlib
import io
import json
import os
import sys
import traceback
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(path):
    src = Path(path).resolve()
    nb = json.loads(src.read_text(encoding="utf-8"))
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT / "src"))
    import matplotlib
    matplotlib.use("Agg")

    current = []

    class Markdown:
        def __init__(self, data):
            self.data = data

    class Image:
        def __init__(self, filename=None, data=None):
            self.bytes = Path(filename).read_bytes() if filename else data

    def display(*objs):
        for o in objs:
            if isinstance(o, Markdown):
                current.append({"output_type": "display_data", "metadata": {},
                                "data": {"text/markdown": o.data, "text/plain": "<Markdown>"}})
            elif isinstance(o, Image):
                current.append({"output_type": "display_data", "metadata": {},
                                "data": {"image/png": base64.b64encode(o.bytes).decode(), "text/plain": "<Image>"}})
            else:
                current.append({"output_type": "display_data", "metadata": {}, "data": {"text/plain": repr(o)}})

    ipy = types.ModuleType("IPython")
    ipd = types.ModuleType("IPython.display")
    ipd.Markdown, ipd.Image, ipd.display = Markdown, Image, display
    ipy.display = ipd
    sys.modules.setdefault("IPython", ipy)
    sys.modules["IPython.display"] = ipd

    ns = {"__name__": "__main__"}
    n = 0
    errors = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        n += 1
        current.clear()
        buf_out, buf_err = io.StringIO(), io.StringIO()
        code = "".join(cell["source"])
        try:
            with contextlib.redirect_stdout(buf_out), contextlib.redirect_stderr(buf_err):
                exec(compile(code, f"<cell {n}>", "exec"), ns)
            err = None
        except Exception as exc:  # recorded, not hidden
            errors += 1
            err = {"output_type": "error", "ename": type(exc).__name__, "evalue": str(exc),
                   "traceback": traceback.format_exc().splitlines()}
        outs = []
        if buf_out.getvalue():
            outs.append({"output_type": "stream", "name": "stdout", "text": buf_out.getvalue()})
        if buf_err.getvalue():
            outs.append({"output_type": "stream", "name": "stderr", "text": buf_err.getvalue()})
        outs.extend(current)
        if err:
            outs.append(err)
        cell["outputs"] = outs
        cell["execution_count"] = n
    nb.setdefault("metadata", {})["metrix_local_execution"] = {
        "harness": "scripts/execute_notebook_local.py", "python": sys.version.split()[0],
        "code_cells": n, "errors": errors}
    dst = src.with_name(src.stem + ".executed.ipynb")
    dst.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{dst.name}: {n} code cells executed, {errors} errors")
    return errors


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
