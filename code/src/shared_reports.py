"""Which storm a state-level figure of a shared report belongs to (5.0.0; Tim's decision of 2026-12-13).

The FCC's combined Ida and Nicholas reports (from 2021-09-15) are split for the cell sites by county: a county only the
second storm's notice added takes that storm's key, a county named for both stays with the first storm, and no figure is
split (docs/decisions.md, 2026-11-22). A cable and wireline figure is printed for a whole state or the whole area, so
the same rule is applied to the state: if every county row of that state in the report has one storm's key, the
figure is that storm's; otherwise it stays with the report's own storm (the manifest's) and is flagged as covering
both storms. Read from the panel, so the rule is exactly the one the cell-site figures follow.
"""
from functools import lru_cache

import pandas as pd

from config import PROCESSED

STATE_CODES = {"Alabama": "AL", "Arkansas": "AR", "Florida": "FL", "Georgia": "GA", "Louisiana": "LA",
               "Mississippi": "MS", "North Carolina": "NC", "South Carolina": "SC", "Tennessee": "TN", "Texas": "TX",
               "Virginia": "VA", "Kentucky": "KY", "West Virginia": "WV"}
CODE_NAMES = {v: k for k, v in STATE_CODES.items()}


@lru_cache(maxsize=None)
def _panel() -> pd.DataFrame:
    p = pd.read_parquet(PROCESSED / "panel.parquet",
                        columns=["doc_id", "state", "storm", "storm_key", "nhc_id", "report_shared_by_storms"])
    return p.assign(code=p.state.map(STATE_CODES).fillna(p.state))


def attribute(doc_id: str, storm: str, storm_key: str, nhc_id: str, geography: str) -> dict:
    """{storm, storm_key, nhc_id, shared_report} for one figure of report doc_id printed for geography (a two-letter
    state code, 'disaster area' or 'none printed'). shared_report is '' unless the report is shared by two storms."""
    p = _panel()
    rows = p[p.doc_id == doc_id]
    own = {"storm": storm, "storm_key": storm_key, "nhc_id": nhc_id}
    if rows.empty or not rows.report_shared_by_storms.any():
        return {**own, "shared_report": ""}
    storms = rows.drop_duplicates("storm_key").sort_values("storm_key")
    both = " and ".join(storms.storm)
    in_state = rows[rows.code == geography].drop_duplicates("storm_key")
    if len(in_state) == 1:
        s = in_state.iloc[0]
        name = CODE_NAMES.get(geography, geography)
        return {"storm": s.storm, "storm_key": s.storm_key, "nhc_id": s.nhc_id,
                "shared_report": f"report shared by {both}; every {name} county in it is {s.storm}'s"}
    what = CODE_NAMES.get(geography, geography) if geography in CODE_NAMES else "the figure"
    return {**own, "shared_report": f"report shared by {both}; {what} covers counties of both storms and is not "
                                    f"split; kept with {storm}"}
