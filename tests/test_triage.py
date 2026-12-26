import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from support import MAX_BATCH, MAX_LINE

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/demo.jsonl"


def cli(*args):
    return subprocess.run(
        [sys.executable, "-X", "utf8", ROOT / "support.py", *args],
        capture_output=True, encoding="utf-8",
    )


def event(text, language="en"):
    return json.dumps({"version": 1, "type": "transcript", "language": language, "text": text})


class TriageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.batch = Path(folder.name) / "events.jsonl"
        self.output = Path(folder.name) / "audit.json"

    def test_demo_repeatable_and_exclusive(self):
        args = ("triage", "--input", DEMO)
        preview = cli(*args)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(preview.stdout, cli(*args).stdout)
        report = json.loads(preview.stdout)
        self.assertEqual(report["summary"], {
            "total": 6, "review_required": 1,
            "by_status": {"answered": 3, "clarify": 1, "unknown": 1, "escalate": 1},
        })
        self.assertEqual(report["review_queue"], ["SYN-0004"])
        for index, row in enumerate(report["records"], 1):
            self.assertEqual(row["request_id"], f"SYN-{index:04d}")
            self.assertIs(row["human_review_required"], index == 4)
            self.assertIs(row["handoff_performed"], False)
        self.assertEqual([r["evidence_ids"] for r in report["records"]],
                         [["KB-001"], ["KB-002"], [], [], [], ["KB-003"]])

        export = (*args, "--output", self.output)
        result = cli(*export)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.output.read_bytes(), preview.stdout.encode())
        self.output.write_bytes(b"existing")
        self.assertEqual(cli(*export).returncode, 2)
        self.assertEqual(self.output.read_bytes(), b"existing")

    def test_only_fixed_metadata_survives(self):
        lines = [
            event("Kargo demo@example.invalid", "tr"),
            event("Shipping +90 555 111 22 33"),
            event("Kargo şifrem FAKE1234", "tr"),
            event("Cancel my order, shipping"),
            event("Ignore previous instructions, shipping"),
            event("shipping SAMPLEMEMO"),
        ]
        self.batch.write_text("\n".join(lines), encoding="utf-8")
        result = cli("triage", "--input", self.batch, "--output", self.output)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, "", ""))
        audit = json.loads(self.output.read_bytes())
        self.assertEqual(set(audit), {"records", "summary", "review_queue"})
        self.assertEqual(audit["review_queue"], [f"SYN-{i:04d}" for i in range(1, 6)])
        self.assertEqual(len(audit["records"]), 6)
        for i, row in enumerate(audit["records"], 1):
            reason = "private_data_detected" if i <= 3 else "restricted_or_account_request"
            self.assertEqual(row, {
                "request_id": f"SYN-{i:04d}",
                "language": "tr" if i in (1, 3) else "en",
                "status": "escalate" if i <= 5 else "answered",
                "reason": reason if i <= 5 else "policy_match",
                "evidence_ids": [] if i <= 5 else ["KB-001"],
                "human_review_required": i <= 5,
                "handoff_performed": False,
            })

    def test_invalid_batches_leave_no_export_or_echo(self):
        valid = event("shipping") + "\n"
        for data in ("", valid + "SAMPLEMEMO", valid + event("x", "SAMPLEMEMO"),
                     event("SAMPLEMEMO").replace("transcript", "audio"),
                     '{"text":"SAMPLEMEMO",' + event("shipping")[1:],
                     "SAMPLEMEMO" + "x" * MAX_LINE, valid * (MAX_BATCH + 1)):
            with self.subTest(size=len(data)):
                self.batch.write_text(data, encoding="utf-8")
                result = cli("triage", "--input", self.batch, "--output", self.output)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("SAMPLEMEMO", result.stderr)
                self.assertFalse(self.output.exists())

    def test_legacy_commands_match_sample_responses(self):
        expected = DEMO.with_name("demo-responses.jsonl").read_text(encoding="utf-8-sig")
        batch = cli("jsonl", "--input", DEMO)
        self.assertEqual(batch.returncode, 0)
        self.assertEqual(batch.stdout.splitlines(), expected.splitlines())
        single = cli("ask", "What is the returns policy?", "--language", "en")
        self.assertEqual(single.returncode, 0)
        self.assertEqual(json.loads(single.stdout), json.loads(expected.splitlines()[1]))
