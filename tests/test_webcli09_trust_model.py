"""
WEBCLI-09 — the single-admin trust model is a contract, and it is written.

The architecture has no tenant/owner identity anywhere: one global
config, one history, one job registry, one output directory, and a
boolean login. For its target deployment -- one trusted administrator on
a private instance -- that is a design constraint, not an exploitable
bypass; but the constraint is only safe as long as everyone deploying
the product knows it. The audit's short-term remediation is to state it
plainly in the README and the CLI, so nobody discovers it by sharing an
instance.

These locks pin the documentation itself: if the statement drifts away,
the trust model has silently changed and every WEBCLI-09 assumption
(protocol-safe single principal) needs re-review.
"""
import subprocess
import sys
from pathlib import Path

README = Path(__file__).resolve().parents[1] / "README.md"


def test_readme_states_the_single_admin_trust_model():
    text = README.read_text("utf-8")
    # The trust model section names the finding and the constraint.
    assert "مدل اعتماد" in text, "the README must carry the trust-model section"
    assert "WEBCLI-09" in text, "the finding must be cited"
    assert "چندکاربره" in text or "چند tenant" in text, \
        "the multi-user warning must be explicit"
    assert "تک" in text, "the single-admin constraint must be named"


def test_cli_help_states_the_trust_model():
    out = subprocess.run(
        [sys.executable, "-m", "lazarus", "--help"],
        capture_output=True, text=True, timeout=60).stdout.lower()
    assert "single trusted administrator" in out, \
        "the CLI help must state the single-admin trust model"
