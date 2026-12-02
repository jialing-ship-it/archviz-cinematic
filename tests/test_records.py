import copy
import unittest

from scripts.records import ledger
from scripts.records.common import ROOT, load, validate
from scripts.records.validate import check_folder

EXAMPLES = ROOT / "examples"


def example(folder, name):
    return load(EXAMPLES / folder / name)


class ExampleRecords(unittest.TestCase):
    def test_every_example_validates_and_its_records_link_up(self):
        folders = sorted(p for p in EXAMPLES.iterdir() if p.is_dir())
        self.assertEqual(len(folders), 4)
        for f in folders:
            problems, records = check_folder(f)
            self.assertEqual(problems, [], f.name)
            self.assertIn("review-decision", records)

    def test_templates_for_config_and_examples_cover_all_four_decisions(self):
        seen = {load(p)["decision"]["status"] for p in EXAMPLES.rglob("review-decision*.yaml")}
        self.assertEqual(seen, {"accept", "retry", "drop", "post_production"})


class ShotBrief(unittest.TestCase):
    def setUp(self):
        self.brief = example("locked-camera", "shot-brief.yaml")

    def test_a_brief_without_protected_elements_is_invalid(self):
        for bad in ([], None):
            b = copy.deepcopy(self.brief)
            if bad is None:
                del b["protected"]
            else:
                b["protected"] = bad
            self.assertTrue(validate(b, "shot-brief"))

    def test_a_camera_move_must_be_described(self):
        self.brief["camera"] = {"behavior": "move"}
        self.assertTrue(validate(self.brief, "shot-brief"))
        self.brief["camera"]["description"] = "a very small push"
        self.assertEqual(validate(self.brief, "shot-brief"), [])


class ApprovalRecord(unittest.TestCase):
    def setUp(self):
        self.a = example("locked-camera", "approval.yaml")

    def test_one_approval_is_one_attempt_by_a_human(self):
        for key, value in (("approved_attempts", 3), ("approved_by", "agent")):
            a = copy.deepcopy(self.a)
            a["approval"][key] = value
            self.assertTrue(validate(a, "approval"), key)

    def test_required_fields_and_total(self):
        a = copy.deepcopy(self.a)
        del a["approval"]["max_total"]
        self.assertTrue(validate(a, "approval"))
        self.a["estimate"]["total"] = 1.0
        self.assertIn("generation + additional", validate(self.a, "approval")[0])


class RunRecord(unittest.TestCase):
    def setUp(self):
        self.r = example("locked-camera", "run-record.json")

    def test_dollars_and_credits_are_never_mixed(self):
        self.r["charge"]["unit"] = "credits"
        self.assertIn("never mixed", validate(self.r, "run-record")[0])

    def test_raw_and_delivery_stay_separate_and_retries_are_never_automatic(self):
        r = copy.deepcopy(self.r)
        r["outputs"]["delivery"] = r["outputs"]["raw"]
        self.assertTrue(validate(r, "run-record"))
        self.r["automatic_retries"] = 1
        self.assertTrue(validate(self.r, "run-record"))

    def test_ledger_totals_each_unit_alone_and_keeps_unknown_charges_unknown(self):
        usd = copy.deepcopy(self.r)
        credit = copy.deepcopy(self.r)
        credit["estimate"], credit["charge"] = {"unit": "credits", "amount": 100}, {"unit": "credits", "amount": None}
        failed = copy.deepcopy(self.r)
        failed["status"], failed["outputs"] = "failed", {"raw": None, "delivery": None}
        s = ledger.summarize([usd, credit, failed])
        self.assertEqual(set(s), {"usd", "credits"})
        self.assertEqual((s["usd"]["charged"], s["usd"]["charged_without_completion"]), (7.84, 3.92))
        self.assertEqual((s["credits"]["charged"], s["credits"]["unknown_charges"]), (0.0, 1))


class ReviewDecision(unittest.TestCase):
    def setUp(self):
        self.d = example("locked-camera", "review-decision.yaml")

    def test_accept_requires_a_full_motion_human_viewing(self):
        for key, value in (("full_motion_viewed", False), ("reviewer", "tool")):
            d = copy.deepcopy(self.d)
            d["creative_review"][key] = value
            self.assertTrue(validate(d, "review-decision"), key)

    def test_accepting_a_failed_criterion_requires_written_limitations(self):
        self.d["creative_review"]["human_motion"] = "fail"
        self.assertTrue(validate(self.d, "review-decision"))
        self.d["decision"]["accepted_limitations"] = ["a distant walker slides slightly"]
        self.assertEqual(validate(self.d, "review-decision"), [])

    def test_retry_needs_a_single_change_plan_and_post_needs_a_post_plan(self):
        for status in ("retry", "post_production"):
            d = copy.deepcopy(self.d)
            d["decision"]["status"] = status
            self.assertTrue(validate(d, "review-decision"), status)


if __name__ == "__main__":
    unittest.main()


class ExamplePrompts(unittest.TestCase):
    def test_each_run_points_to_the_exact_prompt_version(self):
        import hashlib
        runs = list(EXAMPLES.rglob("run-record*.json"))
        self.assertEqual(len(runs), 5)
        for p in runs:
            prompt = load(p)["prompt"]
            self.assertEqual(hashlib.sha256((p.parent / prompt["file"]).read_bytes()).hexdigest(), prompt["sha256"], str(p))
