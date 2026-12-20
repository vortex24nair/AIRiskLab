"""Print the parameter reference table (Markdown) used in README.md."""
from dataclasses import fields
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from model.params import GROUPS, PROV_NAME, Params  # noqa: E402

rows = {g: [] for g in GROUPS}
for f in fields(Params):
    m = f.metadata
    rng = "—" if m["lo"] is None else f'{m["lo"]:g} – {m["hi"]:g}'
    help_ = m["help"].replace("|", "/")
    rows[m["group"]].append(f'| `{f.name}` | {m["label"]} | {f.default} | {rng} | {PROV_NAME[m["prov"]]} | {help_} |')
for g in GROUPS:
    print(f"\n**{g}**\n")
    print("| Name | Label | Default | Range | Provenance | Meaning and source |")
    print("|---|---|---|---|---|---|")
    print("\n".join(rows[g]))
