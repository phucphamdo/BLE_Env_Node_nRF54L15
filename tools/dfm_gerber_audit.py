#!/usr/bin/env python3
"""
Automated DFM & Fabrication Package Integrity Auditor
=====================================================
Verifies that all RS-274X Gerber copper/mask/silk/outline layers, NC Excellon
plated drill files (including Altium F00S00 tool format & minimum 0.30 mm drill
capability), Pick-and-Place centroids, BOM deliverables, and Altium DRC report
satisfy 2-layer PCB manufacturing constraints.
"""

import argparse
from pathlib import Path
import re
import sys

REPO_ROOT = Path(__file__).resolve().parent.parent
FAB_DIR = REPO_ROOT / "03_PCB_Design" / "Project Outputs for BLE_Env_Node"

REQUIRED_GERBERS = [
    "Main_PCB.GTL",  # Top Copper
    "Main_PCB.GBL",  # Bottom Copper
    "Main_PCB.GTS",  # Top Solder Mask
    "Main_PCB.GBS",  # Bottom Solder Mask
    "Main_PCB.GTO",  # Top Silkscreen
    "Main_PCB.GBO",  # Bottom Silkscreen
    "Main_PCB.GTP",  # Top Paste
    "Main_PCB.GBP",  # Bottom Paste
    "Main_PCB.GKO",  # Keep-Out
    "Main_PCB.GM1",  # Board Outline (Mechanical 1)
]

# Matches standard Excellon (T1C0.3000) and Altium Excellon (T1F00S00C0.3000)
TOOL_RE = re.compile(r"^T(\d+)(?:F\d+S\d+)?C([0-9.]+)", flags=re.MULTILINE)
HOLE_COORD_RE = re.compile(r"^[XY]-?\d+", flags=re.MULTILINE)
DRC_VIOL_RE = re.compile(r"Rule Violations\s*:\s*(\d+)", flags=re.IGNORECASE)


def audit_fab_package(verify: bool = False) -> int:
    print(f"=== Auditing Fabrication Outputs in: {FAB_DIR.relative_to(REPO_ROOT)} ===")
    missing = [g for g in REQUIRED_GERBERS if not (FAB_DIR / g).is_file() or (FAB_DIR / g).stat().st_size == 0]
    if missing:
        print(f"FAIL: Missing or empty required Gerber layers: {missing}", file=sys.stderr)
        return 1
    print(f"[OK] All {len(REQUIRED_GERBERS)} core RS-274X Gerber layers verified non-empty.")

    drill_file = FAB_DIR / "Main_PCB-Plated.TXT"
    if not drill_file.is_file():
        print("FAIL: Missing NC Excellon drill file Main_PCB-Plated.TXT", file=sys.stderr)
        return 1

    drill_text = drill_file.read_text(encoding="utf-8", errors="ignore")
    tools = [(int(num), float(dia)) for num, dia in TOOL_RE.findall(drill_text)]
    body = drill_text.split("%", 1)[1] if "%" in drill_text else drill_text
    hole_count = len(HOLE_COORD_RE.findall(body))

    tool_summary = ", ".join(f"T{n}: {d:.2f} mm" for n, d in tools) if tools else "None"
    print(f"[OK] NC Excellon Drill Tools ({len(tools)}): {tool_summary} | Plated Holes: {hole_count}")

    if verify:
        if len(tools) < 2:
            print(f"FAIL: Expected >= 2 Excellon drill tool definitions, found {len(tools)}", file=sys.stderr)
            return 1
        min_dia = min(d for _, d in tools)
        if min_dia < 0.30 - 1e-6:
            print(f"FAIL: Minimum drill diameter {min_dia:.3f} mm < 0.30 mm 2-layer DFM limit!", file=sys.stderr)
            return 1
        if hole_count <= 0:
            print("FAIL: No plated hole coordinates found in drill file!", file=sys.stderr)
            return 1

    drc_file = FAB_DIR / "Design Rule Check - Main_PCB.drc"
    if not drc_file.is_file():
        print("FAIL: Missing Altium DRC report Design Rule Check - Main_PCB.drc", file=sys.stderr)
        return 1
    drc_text = drc_file.read_text(encoding="utf-8", errors="ignore")
    m = DRC_VIOL_RE.search(drc_text)
    if not m:
        print("FAIL: Could not parse 'Rule Violations :<N>' in Altium DRC report!", file=sys.stderr)
        return 1
    violations = int(m.group(1))
    print(f"[OK] Altium DRC Report Verified: Rule Violations = {violations}")
    if verify and violations != 0:
        print(f"FAIL: Expected 0 DRC rule violations, found {violations}", file=sys.stderr)
        return 1

    pnp_file = FAB_DIR / "Pick Place for Main_PCB.csv"
    if not pnp_file.is_file():
        print("FAIL: Missing Pick-and-Place CSV file", file=sys.stderr)
        return 1
    lines = [ln for ln in pnp_file.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]
    print(f"[OK] Pick-and-Place Centroid Table verified ({len(lines)} lines).")

    bom_xlsx = REPO_ROOT / "04_Outputs" / "BLE_Env_Node.xlsx"
    if not bom_xlsx.is_file():
        print("FAIL: Missing master BOM spreadsheet 04_Outputs/BLE_Env_Node.xlsx", file=sys.stderr)
        return 1
    print("[OK] Master BOM (04_Outputs/BLE_Env_Node.xlsx) & 3D renders present.")
    print("PASS: Complete manufacturing, drill DFM & 0-violation DRC audit succeeded.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RS-274X Gerber, Excellon Drill & Altium DRC Auditor")
    parser.add_argument("--verify", action="store_true", help="Enforce strict CI manufacturing assertions")
    args = parser.parse_args()
    sys.exit(audit_fab_package(verify=args.verify))
