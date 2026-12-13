"""Compile tiny owned scripts twice and record hashes/diffs. No opcode claims."""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ex5lab.binary.compare import compare_binaries
from ex5lab.binary.inspect import inspect_file
from ex5lab.compiler.env import discover_metaeditor, discover_mql5_include
from ex5lab.compiler.version import query_file_version_windows
from ex5lab.experiment.compile_util import compile_target

CASES = ["empty", "ret3", "ret5", "ret7", "ret3_print"]
REPEATS = 2


def sanitize(path: str | None) -> str | None:
    if not path:
        return None
    p = Path(path)
    try:
        rel = p.resolve().relative_to(ROOT)
        return rel.as_posix()
    except ValueError:
        name = p.name
        parent = p.parent.name
        return f"<local>/{parent}/{name}"


def main() -> int:
    me = discover_metaeditor()
    inc = discover_mql5_include()
    if not me.get("exists") or not me.get("path"):
        print("MetaEditor not found")
        return 1
    if not inc.get("exists") or not inc.get("path"):
        print("official MQL5 include not found")
        return 1
    metaeditor = Path(me["path"])
    include = Path(inc["path"])
    ver = query_file_version_windows(metaeditor)
    staging = include / "Scripts" / "ex5lab_cases"
    staging.mkdir(parents=True, exist_ok=True)
    out_root = ROOT / "reports" / "collab_6410"
    out_root.mkdir(parents=True, exist_ok=True)

    src_dir = ROOT / "examples" / "cases"
    builds: dict[str, list[dict]] = {}

    for name in CASES:
        src = src_dir / f"{name}.mq5"
        staged = staging / f"{name}.mq5"
        shutil.copy2(src, staged)
        builds[name] = []
        for i in range(1, REPEATS + 1):
            dest = out_root / f"{name}_build{i}.ex5"
            rec = compile_target(
                staged,
                out_ex5=dest,
                metaeditor=metaeditor,
                include=include,
            )
            rec["case"] = name
            rec["build"] = i
            rec["source_sha256"] = __import__("hashlib").sha256(src.read_bytes()).hexdigest()
            rec["compiler_file_version"] = ver.get("version_observed")
            rec["os"] = "windows_native"
            rec["metaeditor_path_sanitized"] = sanitize(str(metaeditor))
            rec["include_sanitized"] = sanitize(str(include))
            rec["target"] = sanitize(rec.get("target"))
            rec["command"] = [
                sanitize(rec["command"][0]) if rec.get("command") else None,
                *(rec["command"][1:] if rec.get("command") else []),
            ]
            rec["log_path"] = sanitize(rec.get("log_path"))
            rec["output_ex5"] = sanitize(rec.get("output_ex5"))
            rec["include"] = "<official_mql5>"
            rec["metaeditor"] = "<official_metaeditor64>"
            rec["stdout"] = (rec.get("stdout") or "")[:200]
            rec["stderr"] = (rec.get("stderr") or "")[:200]
            builds[name].append(rec)
            print(
                f"{name} build{i} status={rec['status']} size={rec['ex5_size']} "
                f"sha={rec['ex5_sha256']} log={rec['log_result_line']}"
            )
            time.sleep(0.4)

    comparisons = []
    pairs = [
        ("empty_recompile", "empty_build1.ex5", "empty_build2.ex5"),
        ("ret3_recompile", "ret3_build1.ex5", "ret3_build2.ex5"),
        ("ret5_recompile", "ret5_build1.ex5", "ret5_build2.ex5"),
        ("ret7_recompile", "ret7_build1.ex5", "ret7_build2.ex5"),
        ("ret3_print_recompile", "ret3_print_build1.ex5", "ret3_print_build2.ex5"),
        ("empty_vs_ret3", "empty_build1.ex5", "ret3_build1.ex5"),
        ("ret3_vs_ret5", "ret3_build1.ex5", "ret5_build1.ex5"),
        ("ret3_vs_ret7", "ret3_build1.ex5", "ret7_build1.ex5"),
        ("ret5_vs_ret7", "ret5_build1.ex5", "ret7_build1.ex5"),
        ("ret3_vs_ret3_print", "ret3_build1.ex5", "ret3_print_build1.ex5"),
    ]
    for label, a, b in pairs:
        pa, pb = out_root / a, out_root / b
        if not pa.is_file() or not pb.is_file():
            comparisons.append({"label": label, "error": "missing_ex5"})
            continue
        cmp = compare_binaries(str(pa), str(pb), include_per_file_inspect=False)
        comparisons.append(
            {
                "label": label,
                "identical": cmp["identical"],
                "a_size": cmp["a"]["size_bytes"],
                "b_size": cmp["b"]["size_bytes"],
                "a_sha256": cmp["a"]["sha256"],
                "b_sha256": cmp["b"]["sha256"],
                "matching_bytes": cmp["matching_bytes"],
                "differing_bytes_in_overlap": cmp["differing_bytes_in_overlap"],
                "size_delta_b_minus_a": cmp["size_delta_b_minus_a"],
                "common_region_count": len(cmp["common_regions"]),
                "differing_region_count": len(cmp["differing_regions"]),
                "differing_regions_head": cmp["differing_regions"][:12],
                "note": "Byte regions are observations only. Not opcodes.",
            }
        )

    inspections = {}
    for name in CASES:
        p = out_root / f"{name}_build1.ex5"
        if not p.is_file():
            continue
        ins = inspect_file(str(p))
        inspections[name] = {
            "size_bytes": ins["size_bytes"],
            "sha256": ins["sha256"],
            "shannon_entropy": ins["shannon_entropy"],
            "magic_prefix": ins["magic_prefix"],
            "printable_strings_head": ins["printable_strings"]["strings"][:12],
            "utf16le_head": ins.get("utf16le_strings", {}).get("strings", [])[:12],
        }

    summary = {
        "schema": "ex5lab.collab_6410.v1",
        "recorded_utc": datetime.now(timezone.utc).isoformat(),
        "compiler": {
            "product": "MetaEditor 5",
            "file_version": ver.get("version_observed"),
            "os": "windows_native",
            "wine": False,
            "source": me.get("source"),
        },
        "decoder_available": False,
        "builds": {
            k: [
                {
                    "build": r["build"],
                    "status": r["status"],
                    "ex5_size": r["ex5_size"],
                    "ex5_sha256": r["ex5_sha256"],
                    "log_result_line": r["log_result_line"],
                    "fresh_mtime_confirmed": r["fresh_mtime_confirmed"],
                    "source_sha256": r["source_sha256"],
                }
                for r in v
            ]
            for k, v in builds.items()
        },
        "comparisons": comparisons,
        "inspections": inspections,
        "claims": [
            "No opcode table is asserted from these diffs.",
            "Recompile pairs measure build noise.",
            "ret3 vs ret5 is one-edit contrast only if recompile noise is smaller and repeatable.",
        ],
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("wrote", (out_root / "summary.json").as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
