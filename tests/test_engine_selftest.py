"""
The engine's own offline harness, wired into pytest (T2.1, Issue #14).

`python -m lazarus.engine.test_runner --offline` is a second test suite that
pytest never ran: its 221 checks -- JSON extraction, blueprint checkpointing,
compiler determinism, prompt rendering, editor confinement, the intake gate
-- existed only for whoever remembered to invoke it by hand, and CI looked
green either way. The equal-looking "221" on both sides made the gap easier
to miss, not harder: the two suites count different things.

Each test below runs one harness layer against a scratch OUTPUT_DIR and fails
-- with the harness's own check names and detail lines -- if any of its checks
fails, so a regression here breaks CI exactly like a pytest failure would.
"""
import contextlib
import io

import pytest

from lazarus.engine import test_runner as tr

# The same six offline layers `main()` runs for `--offline`, in the same order.
LAYERS = [
    "test_offline",
    "test_blueprint_offline",
    "test_compiler_offline",
    "test_assembler_offline",
    "test_editor_offline",
    "test_intake_offline",
]


@pytest.mark.parametrize("layer", LAYERS)
def test_engine_selftest_layer(layer, tmp_path, monkeypatch):
    # The harness writes scratch artifacts under OUTPUT_DIR; point that at a
    # per-test temp dir so a pytest run leaves nothing inside src/.
    monkeypatch.setattr(tr, "OUTPUT_DIR", str(tmp_path))

    tr.results.clear()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        getattr(tr, layer)()

    checks = list(tr.results)
    tr.results.clear()

    assert checks, f"self-test layer {layer} produced no checks"
    failures = [f"{name}: {detail}" for name, ok, detail in checks if not ok]
    assert not failures, (
        f"engine self-test layer {layer!r}: "
        f"{len(failures)} of {len(checks)} checks failed\n"
        + "\n".join(failures)
        + "\n\n--- harness output ---\n" + buffer.getvalue()
    )
