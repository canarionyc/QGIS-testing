"""Export a deduplicated, non-flooding manual review queue of misplaced Google Maps pins.

Only includes distinct Google Maps `place_id`s visually confirmed as misplaced
(excludes Gobierno de Canarias VV registry geocoding drifts, which belong to
Registro General Turistico, not Google Maps). Includes a `reported_date` column
so the user never submits duplicate reports.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

AUDIT_JSON = Path(
    r"c:\dev\QGIS-testing\QGIS_projects\urban_aerial_police\coastal_corridor\enp_vv_audit\enp_vacation_audit_all_coastal_enps.json"
)
OUT_CSV = AUDIT_JSON.parent / "misplaced_pins_google_maps_queue.csv"
OUT_MD = AUDIT_JSON.parent / "misplaced_pins_google_maps_queue.md"


def main() -> int:
    data = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    seen_pids = set()
    rows = []
    for r in data["records"]:
        if r.get("listing_status") != "suspected_misplaced_pin":
            continue
        pid = str(r.get("place_id") or "").strip()
        if not pid or pid in seen_pids:
            continue
        seen_pids.add(pid)
        rows.append(
            {
                "place_id": pid,
                "enp_name": r.get("enp_name", ""),
                "display_name": r.get("display_name", ""),
                "lat": r.get("lat", ""),
                "lon": r.get("lon", ""),
                "google_maps_uri": r.get("google_maps_uri", ""),
                "verified_reason": r.get("visual_review_note", ""),
                "reported_date": "",
                "report_status": "PENDING_MANUAL_REVIEW",
            }
        )

    # Preserve any previously marked reported_date if CSV already exists
    prev_status = {}
    if OUT_CSV.exists():
        with OUT_CSV.open("r", encoding="utf-8", newline="") as f:
            for pr in csv.DictReader(f):
                if pr.get("reported_date"):
                    prev_status[pr["place_id"]] = (pr["reported_date"], pr.get("report_status", "REPORTED"))
    for row in rows:
        if row["place_id"] in prev_status:
            row["reported_date"], row["report_status"] = prev_status[row["place_id"]]

    fields = [
        "place_id",
        "enp_name",
        "display_name",
        "lat",
        "lon",
        "google_maps_uri",
        "verified_reason",
        "reported_date",
        "report_status",
    ]
    with OUT_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    lines = [
        "# Deduplicated Google Maps Misplaced Pins — Manual Review Queue",
        "",
        f"Unique Google Maps `place_id`s visually verified as misplaced: **{len(rows)}** (excludes official Gobierno de Canarias VV registry geocoding drifts).",
        "",
        "> Google Maps provides no public API to submit map edits, and automated UI submissions violate Google Maps Terms of Service. Use this deduplicated tracker (keyed by `place_id` with `reported_date`) to submit each legitimate fix once without repeating reports.",
        "",
        "| # | ENP | Listing Name | Coords | Open in Google Maps | Verified Reason | Status |",
        "|---:|:---|:---|:---|:---|:---|:---|",
    ]
    for i, row in enumerate(rows, start=1):
        lines.append(
            f"| {i} | {row['enp_name']} | **{row['display_name']}** | `{row['lat']}, {row['lon']}` | "
            f"[Open Pin]({row['google_maps_uri']}) | {row['verified_reason']} | `{row['report_status']}` |"
        )
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Exported {len(rows)} unique Google Maps misplaced pins -> {OUT_CSV}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
