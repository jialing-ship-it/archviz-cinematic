import contextlib
import copy
import io
import unittest

from scripts.preflight import gate, preflight
from scripts.records.common import ROOT, load

E = ROOT / "examples" / "environmental-motion"


class Gate(unittest.TestCase):
    def setUp(self):
        self.brief = load(E / "shot-brief.yaml")
        self.first, self.second = load(E / "approval-01.yaml"), load(E / "approval-02.yaml")
        self.run1, self.retry = load(E / "run-record-01.json"), load(E / "review-decision-01.yaml")
        self.est = {"unit": "usd", "total": 2.50}

    def open_first(self, approval=None, request=None, estimate=None, **kw):
        a = approval or self.first
        return gate.check(self.brief, a, request or a["request"], estimate or self.est, **kw)

    def second_attempt(self, approval=None, decisions=None):
        a = approval or self.second
        return gate.check(self.brief, a, a["request"], self.est, runs=[self.run1], approvals=[self.first],
                          decisions=[self.retry] if decisions is None else decisions)

    def refused(self, text, fn):
        with self.assertRaises(gate.GateError) as c:
            fn()
        self.assertIn(text, str(c.exception))

    def test_first_attempt_with_a_valid_approval(self):
        self.assertEqual(self.open_first()["attempt_number"], 1)

    def test_nothing_without_an_approval(self):
        a = copy.deepcopy(self.first)
        a["approval"]["status"] = "requested"
        self.refused("nothing may be submitted", lambda: self.open_first(a))

    def test_a_changed_request_needs_a_new_approval(self):
        for key, value in (("output_resolution", "1920x1080"), ("provider", "example-credit-provider"), ("duration_seconds", 10)):
            self.refused("new approval", lambda: self.open_first(request=dict(self.first["request"], **{key: value})))

    def test_estimate_unit_and_budget(self):
        self.refused("above the approved maximum", lambda: self.open_first(estimate={"unit": "usd", "total": 3.50}))
        self.refused("billing unit", lambda: self.open_first(estimate={"unit": "credits", "total": 2.5}))
        poor = copy.deepcopy(self.first)
        poor["budget"]["available"] = 2.8
        self.refused("available budget", lambda: self.open_first(poor))

    def test_no_automatic_retry(self):
        no_link = copy.deepcopy(self.second)
        no_link["retry_of"] = None
        self.refused("no automatic retry", lambda: self.second_attempt(no_link))
        self.refused("no automatic retry", lambda: self.second_attempt(decisions=[]))
        self.assertEqual(self.second_attempt()["attempt_number"], 2)

    def test_an_approval_is_spent_after_one_attempt(self):
        self.refused("already used", lambda: gate.check(self.brief, self.first, self.first["request"], self.est, runs=[self.run1], approvals=[self.first]))
        copied = copy.deepcopy(self.second)
        copied["approval"]["statement"] = "  " + self.first["approval"]["statement"].replace(" ", "  ")
        self.refused("already used", lambda: self.second_attempt(copied))

    def test_a_dropped_shot_cannot_be_retried(self):
        drop = load(E / "review-decision-02.yaml")
        drop = dict(drop, run_id=self.run1["run_id"])
        self.refused("dropped", lambda: self.second_attempt(decisions=[drop]))


class Preflight(unittest.TestCase):
    def test_estimate_comes_from_configuration_and_nothing_is_substituted(self):
        providers = load(ROOT / "configs" / "providers.example.yaml")["providers"]
        request = load(E / "approval-01.yaml")["request"]
        self.assertEqual(preflight.estimate_cost(providers["example-provider"], request)["total"], 2.5)
        self.assertEqual(preflight.estimate_cost(providers["example-credit-provider"], request)["unit"], "credits")
        self.assertTrue(preflight.check_limits(providers["example-provider"], dict(request, output_resolution="7680x4320")))

    def test_cli_is_a_dry_run(self):
        folder = ROOT / "examples" / "locked-camera"
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = preflight.main([str(folder / "shot-brief.yaml"), "--approval", str(folder / "approval.yaml")])
        self.assertEqual(code, 0)
        self.assertIn("nothing was sent", out.getvalue())


if __name__ == "__main__":
    unittest.main()
