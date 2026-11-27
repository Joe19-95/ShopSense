"""Capture Learn Mode replays from the existing milestone tests and evaluation files."""
import argparse
import json
from pathlib import Path

import pytest

from ui.replay_values import ReplayValues


class Outcomes:
    def __init__(self):
        self.reports = {}

    def pytest_runtest_logreport(self, report):
        if report.when == "call" or report.failed or report.skipped:
            self.reports[report.nodeid] = report.outcome

    def for_selector(self, selector):
        return {
            test: result for test, result in self.reports.items()
            if test == selector or test.startswith(selector + "[")
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--output", type=Path, default=Path("ui/dist/milestones.json"))
    args = parser.parse_args()
    repo = args.repo.resolve()
    config = json.loads(Path(__file__).with_name("milestone_lessons.json").read_text(encoding="utf-8"))
    examples = config["examples"]
    selectors = sorted({example["test"] for example in examples.values()})
    observed = Outcomes()
    values = ReplayValues(examples)
    result = pytest.main(
        ["--rootdir", str(repo), "-q", "-p", "no:cacheprovider", *[str(repo / spec) for spec in selectors]],
        plugins=[observed, values],
    )
    if result != pytest.ExitCode.OK:
        raise SystemExit(result)
    sources = dict(config["files"])
    for key, example in examples.items():
        reports = observed.for_selector(example["test"])
        if not reports or any(result != "passed" for result in reports.values()):
            raise RuntimeError(f"Missing passing test evidence for {key}: {reports}")
        example["passed"] = len(reports)
        example["cases"] = list(reports)
        example["runs"] = values.values[key]
        sources[example["test"].split("::", 1)[0]] = example["test"].split("::", 1)[0]

    config["sources"] = {
        key: {"path": path, "text": (repo / path).read_text(encoding="utf-8-sig")}
        for key, path in sources.items()
    }
    entries = repo / "data" / "shopsense" / "eval"
    config["golden"] = json.loads((entries / "m4_golden_questions.json").read_text(encoding="utf-8"))
    config["evaluation"] = json.loads((entries / "m4_hybrid_reranked.json").read_text(encoding="utf-8"))
    if args.output.is_file():
        saved = json.loads(args.output.read_text(encoding="utf-8"))
        later = {key: value for key, value in saved["milestones"].items() if key in {"7", "8"}}
        config["milestones"].update(later)
        for lesson in later.values():
            config["sources"].update({key: saved["sources"][key] for key in lesson["sourceIds"]})
            for criterion in lesson["criteria"]:
                config["examples"].update({key: saved["examples"][key] for key in criterion["examples"]})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
    print(f"Recorded {len(examples)} examples from {len(observed.reports)} passing tests.")


if __name__ == "__main__":
    main()
