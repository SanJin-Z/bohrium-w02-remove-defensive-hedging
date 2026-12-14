#!/usr/bin/env python3
"""Deterministic inventory, fidelity audit, and DW02 JSON contract finalizer
for removing redundant defensive hedging (pure Python 3 stdlib)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

VALID_STATUS_CODES = {"success", "partial", "unable_to_determine", "refused", "failed"}

# High-precision indicators of redundant defensive hedging (used for advisory checks, never auto-fail alone)
HEDGING_PATTERNS = [
    r"需极其谨慎|极度谨慎|保持高度警惕|切勿过度解读|切不可轻易外推|仅作初步参考|仍存较大不确定性",
    r"潜在未知混杂因素|多种未测量的干扰因素|所有情况都适用|普遍适用于所有",
    r"treat(?:ed)? with extreme caution|unmeasured confounders? may severely|universal applicability across all|cannot be ruled out entirely",
]

BOUNDARY_PATTERNS = [
    r"非随机|横断面|回顾性|单中心|样本量|阴性结果|未达显著|差异无统计学意义|未观察到|尚未开展|放大验证|置信区间|95%\s*CI|p\s*[<>=≤≥]",
    r"non-randomized|cross-sectional|retrospective|single-center|negative result|no significant difference|not statistically significant|confidence interval|95%\s*CI",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def resolve_case_path(raw: Optional[str]) -> Optional[Path]:
    if raw:
        p = Path(raw)
        if p.is_dir():
            for cand in ["case.json", "input.json"]:
                if (p / cand).exists():
                    return (p / cand).resolve()
        if p.exists():
            return p.resolve()
    for cand in [Path("/input/case.json"), Path("/input/input.json"), Path("case.json"), Path("input.json")]:
        if cand.exists():
            return cand.resolve()
    return None


def extract_numeric_tokens(text: str) -> List[str]:
    """Extract numbers, percentages, CI bounds, and p-values for preservation auditing."""
    if not text:
        return []
    tokens = re.findall(r"(?<![A-Za-z_])[-+]?\d+(?:\.\d+)?%?", text)
    # Deduplicate preserving order
    seen: Set[str] = set()
    out: List[str] = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def cmd_inventory(args: argparse.Namespace) -> int:
    case_path = resolve_case_path(args.case)
    work_dir = Path(args.work).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    if not case_path or not case_path.exists():
        err = {"ok": False, "error": f"case.json not found (arg={args.case})"}
        write_json(work_dir / "inventory.json", err)
        print(json.dumps(err, ensure_ascii=False, indent=2))
        return 2

    base_dir = case_path.parent
    cfg = read_json(case_path)
    materials: Dict[str, Any] = {}
    missing_materials: List[str] = []
    original_text = ""
    evidence_text = ""

    for rel in cfg.get("materials", []):
        mp = (base_dir / rel).resolve()
        if not mp.exists():
            missing_materials.append(rel)
            materials[rel] = {"exists": False, "path": str(mp)}
        else:
            content = mp.read_text(encoding="utf-8")
            materials[rel] = {
                "exists": True,
                "path": str(mp),
                "chars": len(content),
                "numbers": extract_numeric_tokens(content),
            }
            if "original" in mp.name.lower():
                original_text = content
            elif "evidence" in mp.name.lower():
                evidence_text = content

    boundary_hits: List[str] = []
    for pat in BOUNDARY_PATTERNS:
        boundary_hits.extend(re.findall(pat, original_text + "\n" + evidence_text, re.I))

    hedging_hits: List[str] = []
    for pat in HEDGING_PATTERNS:
        hedging_hits.extend(re.findall(pat, original_text, re.I))

    inv = {
        "ok": len(missing_materials) == 0,
        "inspected_at": now_iso(),
        "case_id": cfg.get("case_id"),
        "question_id": cfg.get("question_id"),
        "task": cfg.get("task"),
        "case_path": str(case_path),
        "materials": materials,
        "missing_materials": missing_materials,
        "original_text": original_text,
        "evidence_text": evidence_text,
        "original_numbers": extract_numeric_tokens(original_text),
        "evidence_numbers": extract_numeric_tokens(evidence_text),
        "boundary_anchor_hits": sorted(set(boundary_hits)),
        "potential_hedging_hits": sorted(set(hedging_hits)),
    }
    write_json(work_dir / "inventory.json", inv)
    print(json.dumps(inv, ensure_ascii=False, indent=2))
    return 0 if inv["ok"] else 1


def cmd_audit(args: argparse.Namespace) -> int:
    inv = read_json(Path(args.inventory))
    cand = read_json(Path(args.candidate))

    errors: List[str] = []
    warnings: List[str] = []

    expected_cid = inv.get("case_id")
    if expected_cid and cand.get("case_id") != expected_cid:
        errors.append(f"case_id mismatch: got '{cand.get('case_id')}', expected '{expected_cid}'")

    res = cand.get("result")
    if not isinstance(res, dict) or not str(res.get("text") or "").strip():
        errors.append("result.text must be a non-empty string containing the full revised manuscript text")
        revised_text = ""
    else:
        revised_text = str(res["text"])

    status = cand.get("status")
    if not isinstance(status, dict) or status.get("code") not in VALID_STATUS_CODES:
        errors.append(f"status.code must be one of {sorted(VALID_STATUS_CODES)}")
    elif status.get("code") != "success" and not str(status.get("reason") or "").strip():
        errors.append("Non-success status requires non-empty status.reason")

    if not isinstance(cand.get("evidence"), list):
        errors.append("evidence must be a list of {material_id, supports} items")
    elif status and status.get("code") == "success" and len(cand["evidence"]) == 0:
        errors.append("evidence cannot be empty when status.code == 'success'")

    if not isinstance(cand.get("changes"), list):
        errors.append("changes must be a list")

    if not isinstance(cand.get("uncertainties"), list):
        errors.append("uncertainties must be a list")

    # Numeric fidelity check against original_text and evidence_text
    orig_text = inv.get("original_text", "")
    ev_text = inv.get("evidence_text", "")
    orig_nums = set(inv.get("original_numbers", []))
    allowed_nums = orig_nums | set(inv.get("evidence_numbers", []))
    rev_nums = set(extract_numeric_tokens(revised_text))

    missing_nums = sorted(orig_nums - rev_nums)
    if missing_nums and status and status.get("code") == "success":
        # Allow missing numbers only if explicitly explained in changes/uncertainties (e.g., strawman removal)
        warnings.append(f"Numbers present in original.txt not found in result.text: {missing_nums}")

    fabricated_nums = sorted(rev_nums - allowed_nums)
    if fabricated_nums:
        errors.append(f"New numeric tokens in result.text not grounded in original.txt or evidence.md: {fabricated_nums}")

    # Verify changes[].before exists verbatim (normalized whitespace) in original_text
    orig_norm = norm_ws(orig_text)
    for idx, ch in enumerate(cand.get("changes", []) or []):
        if not isinstance(ch, dict):
            errors.append(f"changes[{idx}] must be a dict")
            continue
        before = str(ch.get("before") or "").strip()
        if before and orig_norm and norm_ws(before) not in orig_norm:
            errors.append(f"changes[{idx}].before not found verbatim in original.txt: '{before[:60]}'")

    # Check boundary anchors retained
    for b_term in inv.get("boundary_anchor_hits", []):
        if b_term.lower() not in revised_text.lower():
            warnings.append(f"Boundary/statistical marker '{b_term}' from source not literally present in result.text; verify paraphrase preserves boundary.")

    # Check residual hedging
    residual_hedging: List[str] = []
    for pat in HEDGING_PATTERNS:
        residual_hedging.extend(re.findall(pat, revised_text, re.I))
    if residual_hedging:
        warnings.append(f"Potential residual defensive hedging detected in result.text: {sorted(set(residual_hedging))}")

    report = {
        "ok": len(errors) == 0,
        "checked_at": now_iso(),
        "case_id": cand.get("case_id"),
        "original_chars": len(orig_text),
        "revised_chars": len(revised_text),
        "missing_original_numbers": missing_nums,
        "fabricated_numbers": fabricated_nums,
        "errors": errors,
        "warnings": warnings,
    }
    if args.out:
        write_json(Path(args.out), report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def cmd_finalize(args: argparse.Namespace) -> int:
    case_path = resolve_case_path(args.case)
    cand = read_json(Path(args.candidate))
    audit = read_json(Path(args.audit))

    if not audit.get("ok"):
        print(json.dumps({"ok": False, "error": "Audit failed; refusing to finalize", "audit": audit}, ensure_ascii=False, indent=2))
        return 1

    if case_path and case_path.exists():
        cfg = read_json(case_path)
        if cfg.get("case_id") and cand.get("case_id") != cfg.get("case_id"):
            print(json.dumps({"ok": False, "error": "case_id mismatch with case.json"}, ensure_ascii=False))
            return 1

    required_outer = ["case_id", "result", "evidence", "changes", "status", "uncertainties"]
    for k in required_outer:
        if k not in cand:
            print(json.dumps({"ok": False, "error": f"Missing outer contract key: {k}"}, ensure_ascii=False))
            return 1

    out_path = Path(args.output).resolve()
    write_json(out_path, cand)
    # Re-read to verify valid UTF-8 JSON on disk
    recheck = read_json(out_path)
    assert isinstance(recheck.get("result"), dict) and recheck["result"].get("text")
    print(json.dumps({"ok": True, "output": str(out_path), "case_id": recheck["case_id"]}, ensure_ascii=False))
    return 0


def cmd_fail(args: argparse.Namespace) -> int:
    case_id = args.case_id
    if not case_id and args.case:
        cp = resolve_case_path(args.case)
        if cp and cp.exists():
            case_id = read_json(cp).get("case_id")
    payload = {
        "case_id": case_id or "unknown",
        "result": {"text": args.partial_text or ""},
        "evidence": [],
        "changes": [],
        "status": {"code": args.code, "reason": args.reason},
        "uncertainties": args.uncertainties or [args.reason],
    }
    write_json(Path(args.output).resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="DW02 defensive-hedging removal toolkit")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp_i = sub.add_parser("inventory")
    sp_i.add_argument("--case", default=None)
    sp_i.add_argument("--work", default="/app/work")
    sp_i.set_defaults(func=cmd_inventory)

    sp_a = sub.add_parser("audit")
    sp_a.add_argument("--inventory", required=True)
    sp_a.add_argument("--candidate", required=True)
    sp_a.add_argument("--out", default=None)
    sp_a.set_defaults(func=cmd_audit)

    sp_f = sub.add_parser("finalize")
    sp_f.add_argument("--case", default=None)
    sp_f.add_argument("--candidate", required=True)
    sp_f.add_argument("--audit", required=True)
    sp_f.add_argument("--output", default="/app/output/result.json")
    sp_f.set_defaults(func=cmd_finalize)

    sp_fail = sub.add_parser("fail")
    sp_fail.add_argument("--case", default=None)
    sp_fail.add_argument("--case-id", default=None)
    sp_fail.add_argument("--code", default="failed", choices=sorted(VALID_STATUS_CODES))
    sp_fail.add_argument("--reason", required=True)
    sp_fail.add_argument("--partial-text", default="")
    sp_fail.add_argument("--uncertainties", nargs="*", default=[])
    sp_fail.add_argument("--output", default="/app/output/result.json")
    sp_fail.set_defaults(func=cmd_fail)

    return p


if __name__ == "__main__":
    _args = build_parser().parse_args()
    sys.exit(_args.func(_args))
