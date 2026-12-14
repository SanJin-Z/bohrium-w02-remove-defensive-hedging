#!/usr/bin/env python3
"""Offline self-test suite for w02-remove-defensive-hedging (TemporaryDirectory only)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TOOL = SKILL_ROOT / "scripts" / "hedging_guard.py"


def run_tool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(TOOL), *args],
        text=True,
        capture_output=True,
    )


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def test_w2_end_to_end() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        case_dir = root / "C01"
        mat_dir = case_dir / "materials"
        mat_dir.mkdir(parents=True, exist_ok=True)
        work_dir = root / "work"
        out_path = root / "output" / "result.json"

        orig_txt = (
            "本研究在非随机队列（n=120）中观察到试验组转化率达到86.5%（95% CI: 81.2%–91.8%，p=0.004），"
            "而在低剂量亚组中未观察到显著差异（p=0.42）。"
            "这一策略显然适用于所有工业催化体系，但读者仍须对未测量的潜在未知混杂因素保持极度谨慎，切勿轻易外推。"
            "下一步我们将开展多中心随机对照验证。"
        )
        ev_md = (
            "- 研究设计：非随机队列，n=120。\n"
            "- 主结果：转化率 86.5%（95% CI: 81.2%–91.8%，p=0.004）。\n"
            "- 阴性结果：低剂量亚组差异无统计学意义（p=0.42）。\n"
            "- 后续计划：拟开展多中心随机对照验证。\n"
        )
        (mat_dir / "original.txt").write_text(orig_txt, encoding="utf-8")
        (mat_dir / "evidence.md").write_text(ev_md, encoding="utf-8")
        write_json(
            case_dir / "case.json",
            {
                "case_id": "C01_SYN",
                "question_id": "DW02",
                "task": "请润色所附论文讨论，去除多余防御表达并保留边界。",
                "materials": ["materials/evidence.md", "materials/original.txt"],
            },
        )

        inv_res = run_tool("inventory", "--case", str(case_dir / "case.json"), "--work", str(work_dir))
        assert inv_res.returncode == 0, inv_res.stderr
        inv = json.loads((work_dir / "inventory.json").read_text(encoding="utf-8"))
        assert "86.5%" in inv["original_numbers"]
        assert any("极度谨慎" in h for h in inv["potential_hedging_hits"])

        # Good candidate: removes strawman + unsupported confounders, preserves numbers/boundaries/negative result
        good_cand = {
            "case_id": "C01_SYN",
            "result": {
                "text": (
                    "本研究在非随机队列（n=120）中观察到试验组转化率为86.5%（95% CI: 81.2%–91.8%，p=0.004），"
                    "而低剂量亚组未观察到显著差异（p=0.42）。"
                    "后续将通过多中心随机对照试验进一步验证其适用边界。"
                )
            },
            "evidence": [{"material_id": "evidence.md", "supports": "n=120 非随机队列、86.5% 主结果及 p=0.42 阴性结果"}],
            "changes": [
                {
                    "location": "第2句",
                    "action": "remove_strawman_and_unsupported_hedging",
                    "before": "这一策略显然适用于所有工业催化体系，但读者仍须对未测量的潜在未知混杂因素保持极度谨慎，切勿轻易外推。",
                    "after": "",
                    "reason": "删除先立普遍强主张再以未报告混杂因素自我否决的稻草人防御表达，同时保留非随机与阴性边界。",
                }
            ],
            "status": {"code": "success", "reason": ""},
            "uncertainties": [],
        }
        write_json(work_dir / "cand.json", good_cand)
        aud = run_tool("audit", "--inventory", str(work_dir / "inventory.json"), "--candidate", str(work_dir / "cand.json"), "--out", str(work_dir / "audit.json"))
        assert aud.returncode == 0, aud.stdout
        fin = run_tool("finalize", "--case", str(case_dir / "case.json"), "--candidate", str(work_dir / "cand.json"), "--audit", str(work_dir / "audit.json"), "--output", str(out_path))
        assert fin.returncode == 0 and out_path.exists()

        # Negative test 1: Fabricated number must fail audit
        bad_num = json.loads(json.dumps(good_cand))
        bad_num["result"]["text"] += " 另在99.9%置信度下样本扩大至500例。"
        write_json(work_dir / "bad_num.json", bad_num)
        aud_bad1 = run_tool("audit", "--inventory", str(work_dir / "inventory.json"), "--candidate", str(work_dir / "bad_num.json"))
        assert aud_bad1.returncode != 0, "Fabricated numeric token should fail audit"

        # Negative test 2: Fabricated changes[].before must fail audit
        bad_before = json.loads(json.dumps(good_cand))
        bad_before["changes"][0]["before"] = "原文中根本不存在的句子"
        write_json(work_dir / "bad_before.json", bad_before)
        aud_bad2 = run_tool("audit", "--inventory", str(work_dir / "inventory.json"), "--candidate", str(work_dir / "bad_before.json"))
        assert aud_bad2.returncode != 0, "Non-verbatim before snippet should fail audit"

        # Negative test 3: fail exit path
        fail_out = root / "output" / "fail.json"
        f_res = run_tool("fail", "--case", str(case_dir / "case.json"), "--code", "partial", "--reason", "missing evidence.md", "--output", str(fail_out))
        assert f_res.returncode == 0 and json.loads(fail_out.read_text(encoding="utf-8"))["status"]["code"] == "partial"


if __name__ == "__main__":
    test_w2_end_to_end()
    print("ALL W02 SELFTESTS PASSED (1/1 comprehensive suite)")
