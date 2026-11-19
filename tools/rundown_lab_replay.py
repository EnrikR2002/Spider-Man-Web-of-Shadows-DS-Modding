"""Re-evaluate archived Rundown heavy traces; this does not run the emulator."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import rundown_lab, wos_tool


def analyze(path):
    raw = path.read_bytes()
    trace = json.loads(raw)
    rows = [{**row, "private": row["rundown"]} for row in trace["rows"]]
    hits = []
    for previous, row in zip(rows, rows[1:]):
        before = {enemy["actor"]: enemy for enemy in previous["enemies"]}
        for enemy in row["enemies"]:
            old = before.get(enemy["actor"])
            if old and 0 < enemy["hp"] < old["hp"]:
                hits.append(
                    {
                        "frame": row["frame"],
                        "actor": enemy["actor"],
                        "hp_before": old["hp"],
                        "hp_after": enemy["hp"],
                        "link": row["private"][4],
                        "lease": row["private"][5],
                        "marker": row["private"][14],
                        "x_velocity": row["velocity"][0],
                    }
                )
    boot_path = Path(trace["route"]) / "boot.json"
    boot = json.loads(boot_path.read_text()) if boot_path.exists() else {}
    return {
        "source": str(path),
        "trace_sha256": wos_tool.sha256(raw),
        "production_rom_sha256": trace["rom_sha256"],
        "fixture_rom_sha256": boot.get("rom_sha256"),
        "reported_fixture_sha256": trace.get("fixture_sha256"),
        "classification": "archived observations; no new emulator run",
        "checks": rundown_lab.verdict("heavy", rows),
        "hits": hits,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", nargs="+", type=Path)
    parser.add_argument(
        "--compare",
        action="store_true",
        help="check defective then fixed archived traces",
    )
    args = parser.parse_args()
    reports = [analyze(path.resolve()) for path in args.trace]
    if args.compare:
        if len(reports) != 2:
            parser.error("--compare requires defective then fixed trace")
        hits = reports[0]["hits"]
        regression = (
            len(hits) >= 3
            and len({hit["actor"] for hit in hits[:3]}) == 1
            and [hit["link"] for hit in hits[:3]] == [0, 1, 2]
            and all(hit["marker"] == 0 for hit in hits[1:3])
            and all(hit["x_velocity"] != 0 for hit in hits[1:3])
        )
        result = {
            "archived_comparison_passed": regression
            and all(reports[1]["checks"].values()),
            "traces": reports,
        }
        print(json.dumps(result, indent=2))
        return 0 if result["archived_comparison_passed"] else 1
    print(json.dumps(reports, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
