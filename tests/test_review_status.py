"""Exercise the workflow shell offline with a recording stub for the GitHub CLI."""

import json
import os
import shutil
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/codex-review-status.yml"
HEAD = "a" * 40
BOT = {"id": 199175422, "login": "chatgpt-codex-connector[bot]"}
MARKER = "<!-- codex-pull-request-review-summary -->"


def summary(**updates):
    review = {
        "status": "completed",
        "has_any_findings": False,
        "has_unresolved_findings": False,
        "commit_sha": HEAD,
        **updates,
    }
    state = json.dumps({"code_review": review})
    return f"{MARKER}\n<!-- codex-review-state:v1 {state} -->"


@unittest.skipUnless(shutil.which("bash") and shutil.which("jq"), "needs bash and jq")
class StatusTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        script = WORKFLOW.read_text(encoding="utf-8").split("run: |\n", 1)[1]
        (self.work / "run.sh").write_text(textwrap.dedent(script), encoding="utf-8")
        gh = self.work / "gh"
        gh.write_text(
            """#!/bin/bash
set -eu
case "$2" in
  */pulls/1) echo "$HEAD" ;;
  */issues/comments/3) cat live.json ;;
  --method)
    [[ "$3" == POST && "$4" == "repos/example/project/statuses/$HEAD" ]]
    for arg in "$@"; do
      if [[ "$arg" == state=* ]]; then echo "${arg#state=}" >> statuses; fi
    done ;;
  *) exit 7 ;;
esac
""",
            encoding="utf-8",
        )
        gh.chmod(0o700)

    def publish(self, body, *, old="", sender=BOT, action="edited"):
        comment = {"body": body, "id": 3, "user": BOT}
        event = {
            "action": action,
            "issue": {"number": 1},
            "comment": comment,
            "changes": {"body": {"from": old}},
            "sender": sender,
        }
        for name, data in (("event.json", event), ("live.json", comment)):
            (self.work / name).write_text(json.dumps(data), encoding="utf-8")
        subprocess.run(
            ["bash", "run.sh"],
            check=True,
            cwd=self.work,
            timeout=10,
            env={
                "PATH": str(self.work) + os.pathsep + os.environ["PATH"],
                "HEAD": HEAD,
                "GITHUB_REPOSITORY": "example/project",
                "GITHUB_EVENT_PATH": "event.json",
                "GITHUB_SERVER_URL": "https://github.com",
            },
        )

    def statuses(self):
        return (self.work / "statuses").read_text(encoding="utf-8").splitlines()

    def test_edit_removing_marker_revokes_pass(self):
        self.publish(summary(), action="created")
        self.publish(summary().removeprefix(MARKER), old=summary())
        self.assertEqual(self.statuses(), ["success", "failure"])

    def test_rejects_bad_results_and_manual_edits(self):
        self.publish(summary(commit_sha="b" * 40))
        self.publish(summary(status="running"))
        self.publish(summary(has_any_findings=True))
        self.publish(summary(status="failed"))
        self.publish(summary(), sender={"id": 7})
        self.publish(summary(), action="deleted")
        self.publish("Unrelated comment")
        self.assertEqual(self.statuses(), ["pending"] * 2 + ["failure"] * 4)
