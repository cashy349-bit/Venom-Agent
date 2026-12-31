"""Compile the tracked feature matrix for the dashboard."""

import json
from pathlib import Path

base = Path(__file__).resolve().parent
rows = []
labels = dict(I="Included", O="Optional", P="Partial", N="Planned")
for i, line in enumerate(
    (base / "docs/map.txt").read_text(encoding="utf-8").splitlines(), 1
):
    number, label, name, note = line.split("|")
    assert i == int(number), line
    rows.append(dict(id=i, name=name, status=labels[label], note=note))
assert len(rows) == 525
(base / "ui/features.json").write_text(
    json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8"
)
counts = {s: sum(r["status"] == s for r in rows) for s in labels.values()}
print(counts)
(base / "FEATURES.md").write_text(
    "# Venom Agent feature inventory\n\nIncluded means the stated local behavior is implemented. Optional requires a provider, account, browser feature or additional software. Partial names a limitation. Planned means unavailable. See use.txt for configuration and testing.\n\n"
    + " · ".join(f"{n} {s.lower()}" for s, n in counts.items())
    + "\n\n| ID | Feature | State | What works and limitations |\n|---|---|---|---|\n"
    + "\n".join(
        f"| {r['id']} | {r['name']} | {r['status']} | {r['note']} |" for r in rows
    )
    + "\n",
    encoding="utf-8",
)
