#!/usr/bin/env python3
"""
validate_atlas.py — Canonical validator, initializer, STATE.md exporter, and HTML
compiler for the Antigravity `research-map` skill (schema_version "1.0").

Pure Python 3.9+ standard library only (zero third-party dependencies).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure UTF-8 console output on Windows PowerShell / CMD
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

SCHEMA_VERSION = "1.0"

VALID_DOMAINS = {
    "compute_sim",
    "eng_system",
    "humanities_text",
    "lit_scoping",
    "hybrid",
}
VALID_DELTA_KINDS = {"advance", "fold", "lock", "pivot", "blocker"}
VALID_NODE_KINDS = {
    "question",
    "hypothesis",
    "experiment",
    "design",
    "textual_claim",
    "synthesis",
    "milestone",
}
VALID_NODE_STATUSES = {"exploring", "active", "blocked", "locked", "folded"}
VALID_EDGE_RELATIONS = {
    "derives",
    "supports",
    "refutes",
    "tests",
    "supersedes",
    "depends_on",
}
VALID_ANCHOR_KINDS = {
    "metric_run",
    "commit_artifact",
    "primary_text",
    "literature_doi",
    "negative_trace",
}
VALID_SOURCE_TIERS = {"primary", "secondary", "derived"}
VALID_SEVERITIES = {"blocker", "warning", "info"}
VALID_ADR_STATUSES = {"proposed", "accepted", "superseded", "rejected"}

LEDGER_COLUMNS = [
    "ledger_id",
    "timestamp",
    "node_id",
    "phase",
    "action",
    "input_or_edition",
    "outcome_or_metric",
    "decision_impact",
    "anchor_id",
]

HTML_START_MARKER = "/*__ATLAS_DATA_START__*/"
HTML_END_MARKER = "/*__ATLAS_DATA_END__*/"


def _utc_now_iso() -> str:
    return (
        _dt.datetime.now(_dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _is_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _is_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


class FindingCollector:
    def __init__(self) -> None:
        self._items: List[Dict[str, Any]] = []

    def add(
        self,
        severity: str,
        rule_code: str,
        message: str,
        remediation: str,
        node_id: Optional[str] = None,
    ) -> None:
        idx = len(self._items) + 1
        self._items.append(
            {
                "id": f"VF-{idx:03d}",
                "severity": severity,
                "rule_code": rule_code,
                "node_id": node_id,
                "message": message,
                "remediation": remediation,
            }
        )

    @property
    def findings(self) -> List[Dict[str, Any]]:
        return list(self._items)

    def counts(self) -> Tuple[int, int, int]:
        errors = sum(1 for f in self._items if f["severity"] == "blocker")
        warnings = sum(1 for f in self._items if f["severity"] == "warning")
        infos = sum(1 for f in self._items if f["severity"] == "info")
        return errors, warnings, infos

    def build_report(self, target: str, mode: str, strict: bool = False) -> Dict[str, Any]:
        errors, warnings, infos = self.counts()
        passed = errors == 0 and (warnings == 0 if strict else True)
        return {
            "passed": passed,
            "target": target,
            "mode": mode,
            "strict": strict,
            "error_count": errors,
            "warning_count": warnings,
            "info_count": infos,
            "checked_at": _utc_now_iso(),
            "findings": self.findings,
        }


# ---------------------------------------------------------------------------
# Workspace Resolution & File Readers (UTF-8 / BOM-safe)
# ---------------------------------------------------------------------------


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def resolve_target(raw_path: Path) -> Tuple[str, Path]:
    """
    Determine validation mode and canonical path:
      - ("state_md", <STATE.md path>)
      - ("workspace_dir", <.research-map or dir containing atlas.json>)
      - ("atlas_file", <atlas.json path>)
      - ("missing", <raw_path>)
    """
    if not raw_path.exists():
        return ("missing", raw_path)

    if raw_path.is_file():
        if raw_path.suffix.lower() == ".md":
            return ("state_md", raw_path)
        return ("atlas_file", raw_path)

    # raw_path is a directory
    if (raw_path / "atlas.json").is_file():
        return ("workspace_dir", raw_path)
    sub_rm = raw_path / ".research-map"
    if sub_rm.is_dir() and (sub_rm / "atlas.json").is_file():
        return ("workspace_dir", sub_rm)
    if (raw_path / "STATE.md").is_file() and not sub_rm.exists():
        return ("state_md", raw_path / "STATE.md")
    if sub_rm.is_dir():
        return ("workspace_dir", sub_rm)
    return ("workspace_dir", raw_path)


def parse_adr_jsonl(
    adr_path: Path, fc: FindingCollector
) -> List[Dict[str, Any]]:
    adrs: List[Dict[str, Any]] = []
    try:
        raw = _read_text(adr_path)
    except Exception as exc:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Failed to read adr.jsonl ({adr_path}): {exc}",
            "Ensure adr.jsonl is UTF-8 encoded and readable.",
        )
        return adrs

    req_keys = {
        "id",
        "timestamp",
        "title",
        "status",
        "domain",
        "node_ids",
        "context",
        "decision",
        "alternatives_folded",
        "anchor_refs",
        "consequences",
        "interpretation_bound",
    }

    for lineno, line in enumerate(raw.splitlines(), start=1):
        stripped = line.strip()
        if not stripped:
            continue
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError as exc:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"adr.jsonl line {lineno} is not valid JSON: {exc}",
                "Ensure every non-empty line in adr.jsonl is a single valid JSON object.",
            )
            continue
        if not isinstance(obj, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"adr.jsonl line {lineno} must be a JSON object.",
                "Format each line in adr.jsonl as a JSON dictionary.",
            )
            continue
        missing = sorted(req_keys - set(obj.keys()))
        if missing:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"adr.jsonl line {lineno} missing required keys: {', '.join(missing)}.",
                "Include all 12 canonical ADR fields on every line of adr.jsonl.",
            )
        adr_id = obj.get("id")
        if not _is_nonempty_str(adr_id):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"adr.jsonl line {lineno} has empty or non-string 'id'.",
                "Provide a unique string ID such as 'ADR-001'.",
            )
        status = obj.get("status")
        if status not in VALID_ADR_STATUSES:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"ADR '{adr_id or lineno}' has invalid status '{status}'.",
                f"Use one of: {', '.join(sorted(VALID_ADR_STATUSES))}.",
            )
        domain = obj.get("domain")
        if domain not in VALID_DOMAINS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"ADR '{adr_id or lineno}' has invalid domain '{domain}'.",
                f"Use one of: {', '.join(sorted(VALID_DOMAINS))}.",
            )
        for list_field in ("node_ids", "alternatives_folded", "anchor_refs"):
            val = obj.get(list_field)
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"ADR '{adr_id or lineno}' field '{list_field}' must be a list of strings.",
                    f"Set '{list_field}' to a JSON array of strings.",
                )
        for str_field in ("timestamp", "title", "context", "decision", "consequences"):
            if not isinstance(obj.get(str_field), str):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"ADR '{adr_id or lineno}' field '{str_field}' must be a string.",
                    f"Set '{str_field}' to a string value.",
                )
        ib = obj.get("interpretation_bound")
        if ib is not None and not isinstance(ib, str):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"ADR '{adr_id or lineno}' field 'interpretation_bound' must be string or null.",
                "Set 'interpretation_bound' to a boundary statement string or null.",
            )
        adrs.append(obj)

    return adrs


def parse_ledger_tsv(
    ledger_path: Path, fc: FindingCollector
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    try:
        raw = _read_text(ledger_path)
    except Exception as exc:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Failed to read ledger.tsv ({ledger_path}): {exc}",
            "Ensure ledger.tsv is UTF-8 encoded and readable.",
        )
        return rows

    lines = [ln.rstrip("\r") for ln in raw.splitlines() if ln.strip() != ""]
    if not lines:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            "ledger.tsv is empty; missing required 9-column TSV header.",
            "Write the canonical tab-separated header on line 1 of ledger.tsv.",
        )
        return rows

    header = lines[0].split("\t")
    if header != LEDGER_COLUMNS:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"ledger.tsv header mismatch: got {header}, expected {LEDGER_COLUMNS}.",
            "Ensure line 1 of ledger.tsv uses the exact 9 tab-separated column names.",
        )
        return rows

    for lineno, line in enumerate(lines[1:], start=2):
        cols = line.split("\t")
        if len(cols) != len(LEDGER_COLUMNS):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"ledger.tsv line {lineno} has {len(cols)} tab-separated columns (expected 9).",
                "Ensure every ledger row has exactly 9 tab-separated fields.",
            )
            continue
        rec = dict(zip(LEDGER_COLUMNS, cols))
        for req_col in ("ledger_id", "timestamp", "node_id", "phase", "action"):
            if not _is_nonempty_str(rec.get(req_col)):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"ledger.tsv line {lineno} has empty '{req_col}'.",
                    f"Populate '{req_col}' for every row in ledger.tsv.",
                )
        rows.append(rec)

    return rows


# ---------------------------------------------------------------------------
# Workspace / atlas.json Core Validation Engine
# ---------------------------------------------------------------------------


def validate_workspace_bundle(
    mode: str, target_path: Path, fc: FindingCollector
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, str]]]:
    if mode == "workspace_dir":
        base_dir = target_path
        atlas_path = base_dir / "atlas.json"
        adr_path = base_dir / "adr.jsonl"
        ledger_path = base_dir / "ledger.tsv"
        require_companions = True
    else:
        atlas_path = target_path
        base_dir = target_path.parent
        adr_path = base_dir / "adr.jsonl"
        ledger_path = base_dir / "ledger.tsv"
        require_companions = False

    if not atlas_path.is_file():
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Missing required atlas.json at '{atlas_path}'.",
            "Run `validate_atlas.py --init <dir>` or create `.research-map/atlas.json`.",
        )
        return None, [], []

    try:
        atlas = json.loads(_read_text(atlas_path))
    except Exception as exc:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Failed to parse JSON in '{atlas_path}': {exc}",
            "Fix JSON syntax errors in atlas.json.",
        )
        return None, [], []

    if not isinstance(atlas, dict):
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            "Top-level JSON value in atlas.json must be an object.",
            "Ensure atlas.json contains a top-level JSON dictionary.",
        )
        return None, [], []

    adrs: List[Dict[str, Any]] = []
    if adr_path.is_file():
        adrs = parse_adr_jsonl(adr_path, fc)
    elif require_companions:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Missing required adr.jsonl in '{base_dir}'.",
            "Create `.research-map/adr.jsonl` (one JSON object per line).",
        )

    ledger: List[Dict[str, str]] = []
    if ledger_path.is_file():
        ledger = parse_ledger_tsv(ledger_path, fc)
    elif require_companions:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Missing required ledger.tsv in '{base_dir}'.",
            "Create `.research-map/ledger.tsv` with the canonical 9-column header.",
        )

    _validate_atlas_object(
        atlas=atlas,
        adrs=adrs,
        ledger=ledger,
        has_adr_file=adr_path.is_file(),
        has_ledger_file=ledger_path.is_file(),
        fc=fc,
    )
    return atlas, adrs, ledger


def _validate_atlas_object(
    atlas: Dict[str, Any],
    adrs: List[Dict[str, Any]],
    ledger: List[Dict[str, str]],
    has_adr_file: bool,
    has_ledger_file: bool,
    fc: FindingCollector,
) -> None:
    top_required = {
        "schema_version",
        "project",
        "sync_digest",
        "territories",
        "nodes",
        "edges",
        "anchors",
        "audit_findings",
    }
    missing_top = sorted(top_required - set(atlas.keys()))
    if missing_top:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"atlas.json missing required top-level keys: {', '.join(missing_top)}.",
            "Include all 8 canonical top-level keys in atlas.json.",
        )

    if atlas.get("schema_version") != SCHEMA_VERSION:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Unsupported schema_version '{atlas.get('schema_version')}' (expected '{SCHEMA_VERSION}').",
            f"Set schema_version to '{SCHEMA_VERSION}'.",
        )

    # 1. Project & RM-COLD-001
    project = atlas.get("project")
    project_domain = ""
    if not isinstance(project, dict):
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            "atlas.json 'project' must be an object.",
            "Provide a valid 'project' dictionary.",
        )
    else:
        proj_keys = {
            "id",
            "title",
            "domain",
            "north_star",
            "created_at",
            "updated_at",
            "cold_start_summary",
        }
        miss_proj = sorted(proj_keys - set(project.keys()))
        if miss_proj:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"project missing required keys: {', '.join(miss_proj)}.",
                "Populate all required fields in project.",
            )
        for req_s in ("id", "title", "created_at", "updated_at"):
            if not _is_nonempty_str(project.get(req_s)):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"project.{req_s} must be a non-empty string.",
                    f"Provide a non-empty string for project.{req_s}.",
                )
        project_domain = str(project.get("domain", ""))
        if project_domain not in VALID_DOMAINS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Invalid project.domain '{project_domain}'.",
                f"Use one of: {', '.join(sorted(VALID_DOMAINS))}.",
            )
        if not _is_nonempty_str(project.get("north_star")):
            fc.add(
                "blocker",
                "RM-COLD-001",
                "project.north_star is empty; cold-start orientation requires an explicit North Star question.",
                "Write a clear core research question or falsifiable thesis in project.north_star.",
            )
        if not _is_nonempty_str(project.get("cold_start_summary")):
            fc.add(
                "blocker",
                "RM-COLD-001",
                "project.cold_start_summary is empty; 2-minute session recovery cannot proceed without it.",
                "Summarize current global progress, key locked results, and active frontier in project.cold_start_summary.",
            )

    # 2. Collections: territories, nodes, edges, anchors, audit_findings
    territories = atlas.get("territories")
    nodes = atlas.get("nodes")
    edges = atlas.get("edges")
    anchors = atlas.get("anchors")
    audit_findings = atlas.get("audit_findings")

    for cname, cval in (
        ("territories", territories),
        ("nodes", nodes),
        ("edges", edges),
        ("anchors", anchors),
        ("audit_findings", audit_findings),
    ):
        if not isinstance(cval, list):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"atlas.json '{cname}' must be a JSON array.",
                f"Set '{cname}' to a list.",
            )

    territories_list = territories if isinstance(territories, list) else []
    nodes_list = nodes if isinstance(nodes, list) else []
    edges_list = edges if isinstance(edges, list) else []
    anchors_list = anchors if isinstance(anchors, list) else []
    findings_list = audit_findings if isinstance(audit_findings, list) else []

    # Index & uniqueness checks (RM-GRAPH-001)
    territories_by_id: Dict[str, Dict[str, Any]] = {}
    for idx, t in enumerate(territories_list):
        if not isinstance(t, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"territories[{idx}] must be an object.",
                "Format each territory as a dictionary.",
            )
            continue
        t_req = {"id", "title", "question", "order", "color_token", "summary"}
        miss = sorted(t_req - set(t.keys()))
        if miss:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"territories[{idx}] missing keys: {', '.join(miss)}.",
                "Include id, title, question, order, color_token, and summary.",
            )
        tid = t.get("id")
        if not _is_nonempty_str(tid):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"territories[{idx}].id must be a non-empty string.",
                "Assign a unique non-empty territory ID.",
            )
        else:
            if tid in territories_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate territory id '{tid}'.",
                    "Ensure every territory in territories[] has a unique id.",
                )
            territories_by_id[tid] = t
        if not _is_int(t.get("order")):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Territory '{tid or idx}' order must be an integer.",
                "Set territory.order to an integer (e.g. 1, 2, 3).",
            )
        for sf in ("title", "question", "color_token", "summary"):
            if not _is_nonempty_str(t.get(sf)):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Territory '{tid or idx}' field '{sf}' must be a non-empty string.",
                    f"Populate territory.{sf}.",
                )

    anchors_by_id: Dict[str, Dict[str, Any]] = {}
    for idx, anc in enumerate(anchors_list):
        if not isinstance(anc, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"anchors[{idx}] must be an object.",
                "Format each anchor as a dictionary.",
            )
            continue
        a_req = {
            "id",
            "kind",
            "title",
            "locator",
            "quote_or_metric",
            "source_tier",
            "verified",
            "ledger_id",
            "created_at",
        }
        miss = sorted(a_req - set(anc.keys()))
        if miss:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"anchors[{idx}] missing keys: {', '.join(miss)}.",
                "Include all 9 canonical fields on every anchor object.",
            )
        aid = anc.get("id")
        if not _is_nonempty_str(aid):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"anchors[{idx}].id must be a non-empty string.",
                "Assign a unique non-empty anchor ID.",
            )
        else:
            if aid in anchors_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate anchor id '{aid}'.",
                    "Ensure every anchor in anchors[] has a unique id.",
                )
            anchors_by_id[aid] = anc

        if anc.get("kind") not in VALID_ANCHOR_KINDS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Anchor '{aid or idx}' has invalid kind '{anc.get('kind')}'.",
                f"Use one of: {', '.join(sorted(VALID_ANCHOR_KINDS))}.",
            )
        if anc.get("source_tier") not in VALID_SOURCE_TIERS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Anchor '{aid or idx}' has invalid source_tier '{anc.get('source_tier')}'.",
                f"Use one of: {', '.join(sorted(VALID_SOURCE_TIERS))}.",
            )
        if not isinstance(anc.get("verified"), bool):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Anchor '{aid or idx}' field 'verified' must be a boolean.",
                "Set anchor.verified to true or false.",
            )
        for sf in ("title", "created_at"):
            if not _is_nonempty_str(anc.get(sf)):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Anchor '{aid or idx}' field '{sf}' must be a non-empty string.",
                    f"Populate anchor.{sf}.",
                )
        for sf in ("locator", "quote_or_metric"):
            if not isinstance(anc.get(sf), str):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Anchor '{aid or idx}' field '{sf}' must be a string.",
                    f"Set anchor.{sf} to a string.",
                )
        lid = anc.get("ledger_id")
        if lid is not None and not isinstance(lid, str):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Anchor '{aid or idx}' field 'ledger_id' must be string or null.",
                "Set anchor.ledger_id to a ledger row ID string or null.",
            )

    adrs_by_id: Dict[str, Dict[str, Any]] = {}
    for adr in adrs:
        aid = adr.get("id")
        if _is_nonempty_str(aid):
            if aid in adrs_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate ADR id '{aid}' in adr.jsonl.",
                    "Ensure every ADR in adr.jsonl has a unique id.",
                )
            adrs_by_id[aid] = adr

    ledger_by_id: Dict[str, Dict[str, str]] = {}
    for row in ledger:
        lid = row.get("ledger_id", "")
        if _is_nonempty_str(lid):
            if lid in ledger_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate ledger_id '{lid}' in ledger.tsv.",
                    "Ensure every row in ledger.tsv has a unique ledger_id.",
                )
            ledger_by_id[lid] = row

    nodes_by_id: Dict[str, Dict[str, Any]] = {}
    for idx, node in enumerate(nodes_list):
        if not isinstance(node, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"nodes[{idx}] must be an object.",
                "Format each node as a dictionary.",
            )
            continue
        n_req = {
            "id",
            "territory_id",
            "parent_id",
            "title",
            "kind",
            "status",
            "confidence",
            "summary",
            "facets",
            "anchor_refs",
            "adr_refs",
            "fold_meta",
            "lock_meta",
            "next_action",
            "position",
        }
        miss = sorted(n_req - set(node.keys()))
        nid = node.get("id")
        nid_str = nid if _is_nonempty_str(nid) else None
        if miss:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str or idx}' missing required keys: {', '.join(miss)}.",
                "Include all 15 canonical fields on every node object.",
                node_id=nid_str,
            )
        if not nid_str:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"nodes[{idx}].id must be a non-empty string.",
                "Assign a unique non-empty node ID.",
            )
            continue
        if nid_str in nodes_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"Duplicate node id '{nid_str}'.",
                "Ensure every node in nodes[] has a unique id.",
                node_id=nid_str,
            )
        nodes_by_id[nid_str] = node

        if node.get("kind") not in VALID_NODE_KINDS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str}' has invalid kind '{node.get('kind')}'.",
                f"Use one of: {', '.join(sorted(VALID_NODE_KINDS))}.",
                node_id=nid_str,
            )
        if node.get("status") not in VALID_NODE_STATUSES:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str}' has invalid status '{node.get('status')}'.",
                f"Use one of: {', '.join(sorted(VALID_NODE_STATUSES))}.",
                node_id=nid_str,
            )
        conf = node.get("confidence")
        if not _is_num(conf) or not (0.0 <= float(conf) <= 1.0):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str}' confidence '{conf}' must be a number between 0.0 and 1.0.",
                "Set node.confidence in [0.0, 1.0].",
                node_id=nid_str,
            )
        for sf in ("title", "summary"):
            if not _is_nonempty_str(node.get(sf)):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Node '{nid_str}' field '{sf}' must be a non-empty string.",
                    f"Populate node.{sf}.",
                    node_id=nid_str,
                )
        facets = node.get("facets")
        if not isinstance(facets, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str}' facets must be an object.",
                "Provide facets with object, method, anchor_spec, and gate_rule.",
                node_id=nid_str,
            )
        else:
            for fk in ("object", "method", "anchor_spec", "gate_rule"):
                if not _is_nonempty_str(facets.get(fk)):
                    fc.add(
                        "blocker",
                        "RM-SCHEMA-001",
                        f"Node '{nid_str}' facets.{fk} must be a non-empty string.",
                        f"Populate node.facets.{fk}.",
                        node_id=nid_str,
                    )
        for lf in ("anchor_refs", "adr_refs"):
            lval = node.get(lf)
            if not isinstance(lval, list) or not all(isinstance(x, str) for x in lval):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Node '{nid_str}' field '{lf}' must be a list of strings.",
                    f"Set node.{lf} to an array of string IDs.",
                    node_id=nid_str,
                )
        na = node.get("next_action")
        if na is not None and not isinstance(na, str):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_str}' next_action must be string or null.",
                "Set node.next_action to a string or null.",
                node_id=nid_str,
            )
        pos = node.get("position")
        if pos is not None:
            if (
                not isinstance(pos, dict)
                or not _is_num(pos.get("x"))
                or not _is_num(pos.get("y"))
            ):
                fc.add(
                    "blocker",
                    "RM-SCHEMA-001",
                    f"Node '{nid_str}' position must be null or {{'x': number, 'y': number}}.",
                    "Set node.position to null (for auto-layout) or numeric x/y coordinates.",
                    node_id=nid_str,
                )

    # 3. Sync Digest & RM-SYNC-001 / RM-COLD-001
    sync_digest = atlas.get("sync_digest")
    if not isinstance(sync_digest, dict):
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            "atlas.json 'sync_digest' must be an object.",
            "Provide sync_digest with seq, timestamp, l0_pulse, and l1_deltas.",
        )
    else:
        sd_req = {"seq", "timestamp", "l0_pulse", "l1_deltas"}
        miss_sd = sorted(sd_req - set(sync_digest.keys()))
        if miss_sd:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"sync_digest missing keys: {', '.join(miss_sd)}.",
                "Include seq, timestamp, l0_pulse, and l1_deltas in sync_digest.",
            )
        if not _is_int(sync_digest.get("seq")) or int(sync_digest.get("seq", -1)) < 0:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                "sync_digest.seq must be a non-negative integer.",
                "Set sync_digest.seq to 0, 1, 2, ...",
            )
        if not _is_nonempty_str(sync_digest.get("timestamp")):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                "sync_digest.timestamp must be a non-empty ISO-8601 string.",
                "Populate sync_digest.timestamp.",
            )
        if not _is_nonempty_str(sync_digest.get("l0_pulse")):
            fc.add(
                "blocker",
                "RM-COLD-001",
                "sync_digest.l0_pulse is empty; L0 North Star pulse is required.",
                "Write a 1-2 sentence global status pulse in sync_digest.l0_pulse.",
            )
        deltas = sync_digest.get("l1_deltas")
        if not isinstance(deltas, list):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                "sync_digest.l1_deltas must be a list.",
                "Set sync_digest.l1_deltas to an array of at most 3 delta objects.",
            )
        else:
            if len(deltas) > 3:
                fc.add(
                    "blocker",
                    "RM-SYNC-001",
                    f"sync_digest.l1_deltas contains {len(deltas)} items (hard cap is <= 3).",
                    "Distill L1 incremental deltas to the 3 highest-signal state changes; archive older details in ledger.tsv.",
                )
            for didx, delta in enumerate(deltas):
                if not isinstance(delta, dict):
                    fc.add(
                        "blocker",
                        "RM-SCHEMA-001",
                        f"sync_digest.l1_deltas[{didx}] must be an object.",
                        "Format each L1 delta with node_id, kind, summary, and anchor_id.",
                    )
                    continue
                d_nid = delta.get("node_id")
                d_kind = delta.get("kind")
                d_sum = delta.get("summary")
                d_aid = delta.get("anchor_id")
                if d_kind not in VALID_DELTA_KINDS:
                    fc.add(
                        "blocker",
                        "RM-SCHEMA-001",
                        f"sync_digest.l1_deltas[{didx}] has invalid kind '{d_kind}'.",
                        f"Use one of: {', '.join(sorted(VALID_DELTA_KINDS))}.",
                    )
                if not _is_nonempty_str(d_sum):
                    fc.add(
                        "blocker",
                        "RM-SYNC-001",
                        f"sync_digest.l1_deltas[{didx}] has empty summary.",
                        "Provide a concise summary for every L1 delta.",
                        node_id=d_nid if _is_nonempty_str(d_nid) else None,
                    )
                if not _is_nonempty_str(d_nid) or d_nid not in nodes_by_id:
                    fc.add(
                        "blocker",
                        "RM-SYNC-001",
                        f"sync_digest.l1_deltas[{didx}] references unknown node_id '{d_nid}'.",
                        "Ensure every L1 delta points to an existing node in nodes[].",
                    )
                if d_aid is not None and not isinstance(d_aid, str):
                    fc.add(
                        "blocker",
                        "RM-SCHEMA-001",
                        f"sync_digest.l1_deltas[{didx}].anchor_id must be a string.",
                        "Set anchor_id to an existing anchor ID or empty string ''.",
                    )
                elif isinstance(d_aid, str) and d_aid.strip() not in ("", "-"):
                    if d_aid not in anchors_by_id:
                        fc.add(
                            "blocker",
                            "RM-SYNC-001",
                            f"sync_digest.l1_deltas[{didx}] references unknown anchor_id '{d_aid}'.",
                            "Ensure L1 delta anchor_id exists in anchors[] or use '' when not applicable.",
                            node_id=d_nid if _is_nonempty_str(d_nid) else None,
                        )

    # 4. Graph Referential Integrity & DAG Cycle Check (RM-GRAPH-001)
    for nid, node in nodes_by_id.items():
        tid = node.get("territory_id")
        if not _is_nonempty_str(tid) or tid not in territories_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"Node '{nid}' references non-existent territory_id '{tid}'.",
                "Set node.territory_id to a valid territory id in territories[].",
                node_id=nid,
            )
        pid = node.get("parent_id")
        if pid is not None:
            if not _is_nonempty_str(pid) or pid not in nodes_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Node '{nid}' references non-existent parent_id '{pid}'.",
                    "Set node.parent_id to null or an existing node id.",
                    node_id=nid,
                )
            elif pid == nid:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Node '{nid}' cannot be its own parent (parent_id == id).",
                    "Break the self-parent reference on this node.",
                    node_id=nid,
                )

        for aid in node.get("anchor_refs", []) if isinstance(node.get("anchor_refs"), list) else []:
            if aid not in anchors_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Node '{nid}' anchor_refs contains unresolved anchor '{aid}'.",
                    "Add the missing anchor to anchors[] or fix the anchor ID.",
                    node_id=nid,
                )
        if has_adr_file:
            for adrid in node.get("adr_refs", []) if isinstance(node.get("adr_refs"), list) else []:
                if adrid not in adrs_by_id:
                    fc.add(
                        "blocker",
                        "RM-GRAPH-001",
                        f"Node '{nid}' adr_refs contains unresolved ADR '{adrid}'.",
                        "Add the ADR record to adr.jsonl or fix node.adr_refs.",
                        node_id=nid,
                    )

    # Cycle detection on parent_id tree
    reported_cycle_nodes = set()
    for nid in nodes_by_id:
        visited: List[str] = []
        visited_set = set()
        curr: Optional[str] = nid
        while curr is not None and curr in nodes_by_id:
            if curr in visited_set:
                if curr not in reported_cycle_nodes:
                    cycle_start = visited.index(curr)
                    cycle_path = " -> ".join(visited[cycle_start:] + [curr])
                    fc.add(
                        "blocker",
                        "RM-GRAPH-001",
                        f"Cycle detected in node parent_id lineage: {cycle_path}.",
                        "Ensure parent_id pointers form a strict forest (DAG without cycles).",
                        node_id=curr,
                    )
                    reported_cycle_nodes.update(visited[cycle_start:])
                break
            visited.append(curr)
            visited_set.add(curr)
            next_p = nodes_by_id[curr].get("parent_id")
            if not isinstance(next_p, str) or next_p == curr:
                break
            curr = next_p

    # Edges validation
    for eidx, edge in enumerate(edges_list):
        if not isinstance(edge, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"edges[{eidx}] must be an object.",
                "Format each edge with from, to, relation, and label.",
            )
            continue
        e_req = {"from", "to", "relation", "label"}
        miss_e = sorted(e_req - set(edge.keys()))
        if miss_e:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"edges[{eidx}] missing keys: {', '.join(miss_e)}.",
                "Include from, to, relation, and label on every edge.",
            )
        src = edge.get("from")
        dst = edge.get("to")
        rel = edge.get("relation")
        lbl = edge.get("label")
        if rel not in VALID_EDGE_RELATIONS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"edges[{eidx}] has invalid relation '{rel}'.",
                f"Use one of: {', '.join(sorted(VALID_EDGE_RELATIONS))}.",
            )
        if lbl is not None and not isinstance(lbl, str):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"edges[{eidx}].label must be string or null.",
                "Set edge.label to a short string or null.",
            )
        if not _is_nonempty_str(src) or src not in nodes_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"edges[{eidx}].from references unknown node '{src}'.",
                "Point edge.from to a valid node in nodes[].",
            )
        if not _is_nonempty_str(dst) or dst not in nodes_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"edges[{eidx}].to references unknown node '{dst}'.",
                "Point edge.to to a valid node in nodes[].",
            )
        if _is_nonempty_str(src) and src == dst:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"edges[{eidx}] creates a self-loop on node '{src}'.",
                "Connect two distinct nodes in edges[].",
                node_id=src,
            )

    # Anchor -> ledger_id resolution
    if has_ledger_file:
        for aid, anc in anchors_by_id.items():
            lid = anc.get("ledger_id")
            if isinstance(lid, str) and lid.strip() not in ("", "-"):
                if lid not in ledger_by_id:
                    fc.add(
                        "blocker",
                        "RM-GRAPH-001",
                        f"Anchor '{aid}' references non-existent ledger_id '{lid}'.",
                        "Add the corresponding row to ledger.tsv or set anchor.ledger_id to null.",
                    )

    # Ledger -> node_id / anchor_id resolution
    for row in ledger:
        lid = row.get("ledger_id", "?")
        lnid = row.get("node_id", "")
        laid = row.get("anchor_id", "")
        if _is_nonempty_str(lnid) and lnid not in nodes_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"ledger.tsv row '{lid}' references unknown node_id '{lnid}'.",
                "Ensure ledger row node_id matches a node in atlas.json.",
            )
        if _is_nonempty_str(laid) and laid.strip() != "-" and laid not in anchors_by_id:
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"ledger.tsv row '{lid}' references unknown anchor_id '{laid}'.",
                "Add the anchor to atlas.json anchors[] or clear ledger row anchor_id.",
            )

    # ADR -> node_ids / anchor_refs resolution
    for adr in adrs:
        adrid = adr.get("id", "?")
        for anid in adr.get("node_ids", []) if isinstance(adr.get("node_ids"), list) else []:
            if anid not in nodes_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"ADR '{adrid}' node_ids references unknown node '{anid}'.",
                    "Ensure every node_id in adr.jsonl exists in atlas.json nodes[].",
                )
        for aaid in adr.get("anchor_refs", []) if isinstance(adr.get("anchor_refs"), list) else []:
            if aaid not in anchors_by_id:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"ADR '{adrid}' anchor_refs references unknown anchor '{aaid}'.",
                    "Ensure every anchor_ref in adr.jsonl exists in atlas.json anchors[].",
                )

    # Audit findings schema check
    seen_finding_ids = set()
    for fidx, af in enumerate(findings_list):
        if not isinstance(af, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"audit_findings[{fidx}] must be an object.",
                "Format each audit finding with id, severity, rule_code, node_id, message, remediation.",
            )
            continue
        af_req = {"id", "severity", "rule_code", "node_id", "message", "remediation"}
        miss_af = sorted(af_req - set(af.keys()))
        if miss_af:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"audit_findings[{fidx}] missing keys: {', '.join(miss_af)}.",
                "Include all 6 fields on every audit_findings entry.",
            )
        af_id = af.get("id")
        if _is_nonempty_str(af_id):
            if af_id in seen_finding_ids:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate audit_findings id '{af_id}'.",
                    "Use unique IDs in audit_findings[].",
                )
            seen_finding_ids.add(af_id)
        if af.get("severity") not in VALID_SEVERITIES:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"audit_findings[{fidx}] has invalid severity '{af.get('severity')}'.",
                "Use blocker, warning, or info.",
            )
        af_nid = af.get("node_id")
        if af_nid is not None and (not isinstance(af_nid, str) or af_nid not in nodes_by_id):
            fc.add(
                "blocker",
                "RM-GRAPH-001",
                f"audit_findings[{fidx}] references unknown node_id '{af_nid}'.",
                "Set audit_findings[].node_id to null or an existing node ID.",
            )

    # 5. Epistemic Hard Gates on Nodes: RM-LOCK-001/002, RM-FOLD-001/002, RM-HUM-001/002
    ledger_nodes = {r.get("node_id") for r in ledger if _is_nonempty_str(r.get("node_id"))}

    for nid, node in nodes_by_id.items():
        status = node.get("status")
        kind = node.get("kind")
        anchor_refs = node.get("anchor_refs") if isinstance(node.get("anchor_refs"), list) else []
        lock_meta = node.get("lock_meta")
        fold_meta = node.get("fold_meta")

        # Validate optional lock_meta / fold_meta shape even when not locked/folded
        if lock_meta is not None and not isinstance(lock_meta, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid}' lock_meta must be an object or null.",
                "Set lock_meta to null or {locked_at, adr_id, gate_passed}.",
                node_id=nid,
            )
        if fold_meta is not None and not isinstance(fold_meta, dict):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid}' fold_meta must be an object or null.",
                "Set fold_meta to null or {folded_at, fold_reason, salvage_value}.",
                node_id=nid,
            )

        if status == "locked":
            # RM-LOCK-001: 无锚点不锁定
            if len(anchor_refs) < 1:
                fc.add(
                    "blocker",
                    "RM-LOCK-001",
                    f"Locked node '{nid}' has zero anchor_refs (无锚点不锁定).",
                    "Attach at least one verified anchor with exact locator and quote_or_metric before locking.",
                    node_id=nid,
                )
            else:
                for aid in anchor_refs:
                    anc = anchors_by_id.get(aid)
                    if anc is None:
                        fc.add(
                            "blocker",
                            "RM-LOCK-001",
                            f"Locked node '{nid}' references missing anchor '{aid}'.",
                            "Define the anchor in anchors[] with verified=true, locator, and quote_or_metric.",
                            node_id=nid,
                        )
                        continue
                    if anc.get("verified") is not True:
                        fc.add(
                            "blocker",
                            "RM-LOCK-001",
                            f"Locked node '{nid}' cites unverified anchor '{aid}' (verified != true).",
                            "Verify the source directly and set anchor.verified = true before locking.",
                            node_id=nid,
                        )
                    if not _is_nonempty_str(anc.get("locator")):
                        fc.add(
                            "blocker",
                            "RM-LOCK-001",
                            f"Locked node '{nid}' anchor '{aid}' has empty locator.",
                            "Record the exact edition/page, artifact path, commit, or DOI in anchor.locator.",
                            node_id=nid,
                        )
                    if not _is_nonempty_str(anc.get("quote_or_metric")):
                        fc.add(
                            "blocker",
                            "RM-LOCK-001",
                            f"Locked node '{nid}' anchor '{aid}' has empty quote_or_metric.",
                            "Record verbatim textual quotation or measured numerical metric in anchor.quote_or_metric.",
                            node_id=nid,
                        )

            # RM-LOCK-002: 锁定必过门控 (lock_meta + accepted ADR + decision + interpretation_bound)
            resolved_adr: Optional[Dict[str, Any]] = None
            if not isinstance(lock_meta, dict):
                fc.add(
                    "blocker",
                    "RM-LOCK-002",
                    f"Locked node '{nid}' is missing lock_meta.",
                    "Populate node.lock_meta with locked_at, adr_id, and gate_passed.",
                    node_id=nid,
                )
            else:
                locked_at = lock_meta.get("locked_at")
                adr_id = lock_meta.get("adr_id")
                gate_passed = lock_meta.get("gate_passed")
                if not _is_nonempty_str(locked_at):
                    fc.add(
                        "blocker",
                        "RM-LOCK-002",
                        f"Locked node '{nid}' lock_meta.locked_at is empty.",
                        "Record the ISO-8601 lock timestamp in lock_meta.locked_at.",
                        node_id=nid,
                    )
                if (
                    not isinstance(gate_passed, list)
                    or len(gate_passed) < 1
                    or not all(_is_nonempty_str(g) for g in gate_passed)
                ):
                    fc.add(
                        "blocker",
                        "RM-LOCK-002",
                        f"Locked node '{nid}' lock_meta.gate_passed must list >= 1 passed gate rule.",
                        "Record passed gate codes/criteria in lock_meta.gate_passed.",
                        node_id=nid,
                    )
                if not _is_nonempty_str(adr_id):
                    fc.add(
                        "blocker",
                        "RM-LOCK-002",
                        f"Locked node '{nid}' lock_meta.adr_id is empty.",
                        "Reference an accepted ADR in lock_meta.adr_id.",
                        node_id=nid,
                    )
                elif not has_adr_file:
                    fc.add(
                        "blocker",
                        "RM-LOCK-002",
                        f"Locked node '{nid}' requires accepted ADR '{adr_id}', but adr.jsonl is missing.",
                        "Create adr.jsonl with an accepted ADR covering this locked node.",
                        node_id=nid,
                    )
                else:
                    cand_adr = adrs_by_id.get(adr_id)
                    if cand_adr is None:
                        fc.add(
                            "blocker",
                            "RM-LOCK-002",
                            f"Locked node '{nid}' lock_meta.adr_id '{adr_id}' does not exist in adr.jsonl.",
                            "Add the accepted ADR record to adr.jsonl.",
                            node_id=nid,
                        )
                    else:
                        resolved_adr = cand_adr
                        if cand_adr.get("status") != "accepted":
                            fc.add(
                                "blocker",
                                "RM-LOCK-002",
                                f"Locked node '{nid}' references ADR '{adr_id}' with status '{cand_adr.get('status')}' (must be 'accepted').",
                                "Accept the ADR after passing domain gates before locking the node.",
                                node_id=nid,
                            )
                        adr_nids = cand_adr.get("node_ids") if isinstance(cand_adr.get("node_ids"), list) else []
                        if nid not in adr_nids:
                            fc.add(
                                "blocker",
                                "RM-LOCK-002",
                                f"ADR '{adr_id}' does not list locked node '{nid}' in its node_ids.",
                                f"Include '{nid}' in ADR '{adr_id}' node_ids.",
                                node_id=nid,
                            )
                        if not _is_nonempty_str(cand_adr.get("decision")):
                            fc.add(
                                "blocker",
                                "RM-LOCK-002",
                                f"ADR '{adr_id}' backing locked node '{nid}' has an empty decision.",
                                "Write the explicit decision commitment in the ADR.",
                                node_id=nid,
                            )
                        if not _is_nonempty_str(cand_adr.get("interpretation_bound")):
                            fc.add(
                                "blocker",
                                "RM-LOCK-002",
                                f"ADR '{adr_id}' backing locked node '{nid}' is missing interpretation_bound.",
                                "Specify explicit validity/extrapolation boundaries in ADR.interpretation_bound.",
                                node_id=nid,
                            )

            # RM-HUM-001 & RM-HUM-002: Humanities & Textual Claim Epistemic Gates
            if project_domain == "humanities_text" or kind == "textual_claim":
                resolved_ancs = [anchors_by_id[a] for a in anchor_refs if a in anchors_by_id]
                primary_verified = [
                    a
                    for a in resolved_ancs
                    if a.get("source_tier") == "primary" and a.get("verified") is True
                ]
                if len(primary_verified) == 0:
                    fc.add(
                        "blocker",
                        "RM-HUM-001",
                        f"Humanities/textual locked node '{nid}' lacks any verified primary source anchor (严禁仅凭二手论著或衍生推论锁定史实).",
                        "Anchor the claim in at least one verified primary source (source_tier='primary') with exact edition/juan/page locus.",
                        node_id=nid,
                    )
                elif len(primary_verified) == 1:
                    bound_text = ""
                    if resolved_adr is not None and isinstance(resolved_adr.get("interpretation_bound"), str):
                        bound_text = resolved_adr["interpretation_bound"].strip()
                    if len(bound_text) < 15:
                        fc.add(
                            "blocker",
                            "RM-HUM-002",
                            f"Single-primary-source locked node '{nid}' (孤证) lacks a substantive ADR interpretation_bound (>= 15 chars).",
                            "Add corroborating independent primary evidence OR write a >=15-char interpretation_bound in the accepted ADR strictly separating literal record from inference.",
                            node_id=nid,
                        )
                    else:
                        fc.add(
                            "info",
                            "RM-HUM-002",
                            f"单一原典孤证已由阐释边界限定：节点 '{nid}' 仅凭 1 条一手史料锁定，已由 ADR 阐释边界严格限定推论范围。",
                            "若后续检索到出土文献、碑刻或平行正史互证，可追加第二条 primary 锚点进一步提升稳健度。",
                            node_id=nid,
                        )

        elif status == "folded":
            # RM-FOLD-001: 折叠必留痕—死因与回收
            if not isinstance(fold_meta, dict):
                fc.add(
                    "blocker",
                    "RM-FOLD-001",
                    f"Folded node '{nid}' is missing fold_meta (折叠必留痕).",
                    "Populate node.fold_meta with folded_at, fold_reason (>= 10 chars), and salvage_value.",
                    node_id=nid,
                )
            else:
                folded_at = fold_meta.get("folded_at")
                fold_reason = fold_meta.get("fold_reason")
                salvage_value = fold_meta.get("salvage_value")
                if not _is_nonempty_str(folded_at):
                    fc.add(
                        "blocker",
                        "RM-FOLD-001",
                        f"Folded node '{nid}' fold_meta.folded_at is empty.",
                        "Record the ISO-8601 fold timestamp in fold_meta.folded_at.",
                        node_id=nid,
                    )
                if not isinstance(fold_reason, str) or len(fold_reason.strip()) < 10:
                    fc.add(
                        "blocker",
                        "RM-FOLD-001",
                        f"Folded node '{nid}' fold_meta.fold_reason must be at least 10 characters explaining why the branch failed.",
                        "Write a specific >=10-character falsification/failure diagnosis in fold_meta.fold_reason.",
                        node_id=nid,
                    )
                if not _is_nonempty_str(salvage_value):
                    fc.add(
                        "blocker",
                        "RM-FOLD-001",
                        f"Folded node '{nid}' fold_meta.salvage_value is empty.",
                        "Document reusable constraints, negative boundaries, or methodological lessons in fold_meta.salvage_value.",
                        node_id=nid,
                    )

            # RM-FOLD-002: 折叠必有证据留痕
            has_valid_anchor = any(aid in anchors_by_id for aid in anchor_refs)
            has_ledger_trace = nid in ledger_nodes
            if not (has_valid_anchor or has_ledger_trace):
                fc.add(
                    "blocker",
                    "RM-FOLD-002",
                    f"Folded node '{nid}' has neither a valid anchor_ref nor a matching node_id row in ledger.tsv (折叠必有证据留痕).",
                    "Link a negative_trace/primary_text anchor in anchor_refs OR log the falsifying run/collation in ledger.tsv.",
                    node_id=nid,
                )


# ---------------------------------------------------------------------------
# Pure-Chat Fallback STATE.md Validator & Exporter
# ---------------------------------------------------------------------------


def _parse_frontmatter(md_text: str) -> Tuple[Optional[Dict[str, str]], str]:
    lines = md_text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, md_text
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return None, md_text
    fm: Dict[str, str] = {}
    for line in lines[1:end_idx]:
        s = line.strip()
        if not s or s.startswith("#") or ":" not in s:
            continue
        k, v = s.split(":", 1)
        val = v.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        fm[k.strip()] = val
    body = "\n".join(lines[end_idx + 1 :])
    return fm, body


def _split_h2_sections(body: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {}
    current: Optional[str] = None
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1).strip()
            sections.setdefault(current, [])
        elif current is not None:
            sections[current].append(line)
    return sections


def _find_section(sections: Dict[str, List[str]], prefix: str) -> Optional[List[str]]:
    for title, lines in sections.items():
        if title.lower().startswith(prefix.lower()):
            return lines
    return None


def _extract_tag(text: str, tag: str) -> Optional[str]:
    m = re.search(rf"\[{re.escape(tag)}:([^\]]*)\]", text)
    return m.group(1).strip() if m else None


def _parse_anchor_tokens(raw_val: Optional[str]) -> List[Dict[str, Any]]:
    if not raw_val or raw_val.strip().lower() in ("", "-", "none", "null"):
        return []
    out: List[Dict[str, Any]] = []
    # Split on commas outside parentheses
    parts = re.split(r",(?![^\(]*\))", raw_val)
    for part in parts:
        tok = part.strip()
        if not tok or tok.lower() in ("-", "none", "null"):
            continue
        m = re.match(r"^([^\(\s]+)(?:\(([^\)]*)\))?$", tok)
        if m:
            aid = m.group(1).strip()
            meta_raw = (m.group(2) or "").lower()
            meta_tokens = {x.strip() for x in meta_raw.split(",") if x.strip()}
            unverified = (
                "unverified" in meta_tokens
                or "verified=false" in meta_tokens
                or "false" in meta_tokens
            )
            tier = None
            for t_cand in ("primary", "secondary", "derived"):
                if t_cand in meta_tokens:
                    tier = t_cand
                    break
            out.append({"id": aid, "tier": tier, "verified": not unverified})
        else:
            out.append({"id": tok, "tier": None, "verified": True})
    return out


def _parse_adr_tokens(raw_val: Optional[str]) -> List[Dict[str, str]]:
    if not raw_val or raw_val.strip().lower() in ("", "-", "none", "null"):
        return []
    out: List[Dict[str, str]] = []
    parts = re.split(r",(?![^\(]*\))", raw_val)
    for part in parts:
        tok = part.strip()
        if not tok or tok.lower() in ("-", "none", "null"):
            continue
        m = re.match(r"^([^\(\s]+)(?:\(([^\)]*)\))?$", tok)
        if m:
            adrid = m.group(1).strip()
            st = (m.group(2) or "accepted").strip().lower() or "accepted"
            out.append({"id": adrid, "status": st})
        else:
            out.append({"id": tok, "status": "accepted"})
    return out


def validate_state_md(md_path: Path, fc: FindingCollector) -> None:
    try:
        raw = _read_text(md_path)
    except Exception as exc:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Failed to read STATE.md ({md_path}): {exc}",
            "Ensure STATE.md is UTF-8 encoded and readable.",
        )
        return

    fm, body = _parse_frontmatter(raw)
    if fm is None:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            "STATE.md is missing YAML frontmatter delimited by '---'.",
            "Add canonical YAML frontmatter (schema_version, mode, domain, title, north_star, updated_at).",
        )
        return

    if fm.get("schema_version") != SCHEMA_VERSION:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"STATE.md schema_version '{fm.get('schema_version')}' must be '{SCHEMA_VERSION}'.",
            f"Set schema_version: \"{SCHEMA_VERSION}\" in STATE.md frontmatter.",
        )
    if fm.get("mode") != "state_md":
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"STATE.md frontmatter mode '{fm.get('mode')}' must be 'state_md'.",
            "Set mode: \"state_md\" in STATE.md frontmatter.",
        )
    domain = fm.get("domain", "")
    if domain not in VALID_DOMAINS:
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"STATE.md frontmatter has invalid domain '{domain}'.",
            f"Use one of: {', '.join(sorted(VALID_DOMAINS))}.",
        )
    for req_fm in ("title", "updated_at"):
        if not _is_nonempty_str(fm.get(req_fm)):
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"STATE.md frontmatter '{req_fm}' must be non-empty.",
                f"Populate '{req_fm}' in STATE.md frontmatter.",
            )
    if not _is_nonempty_str(fm.get("north_star")):
        fc.add(
            "blocker",
            "RM-COLD-001",
            "STATE.md frontmatter 'north_star' is empty.",
            "Write the core North Star research question in STATE.md frontmatter.",
        )

    sections = _split_h2_sections(body)
    required_prefixes = [
        "L0 Pulse",
        "L1 Deltas",
        "Territories & Frontier Nodes",
        "Folded Dead-Ends",
        "Locked Claims & ADRs",
        "Recent Ledger Tail",
    ]
    for pref in required_prefixes:
        if _find_section(sections, pref) is None:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"STATE.md missing required section '## {pref}'.",
                f"Include the '## {pref}' section in STATE.md.",
            )

    # L0 Pulse check (RM-COLD-001)
    l0_lines = _find_section(sections, "L0 Pulse") or []
    l0_text = " ".join(
        ln.strip() for ln in l0_lines if ln.strip() and not ln.strip().startswith("<!--")
    ).strip()
    if not l0_text:
        fc.add(
            "blocker",
            "RM-COLD-001",
            "STATE.md '## L0 Pulse' section is empty.",
            "Write a 1-2 line North Star progress pulse under '## L0 Pulse'.",
        )

    # Collect ledger rows from Recent Ledger Tail table
    ledger_nodes_in_md = set()
    ledger_lines = _find_section(sections, "Recent Ledger Tail") or []
    for ln in ledger_lines:
        s = ln.strip()
        if not s.startswith("|") or re.match(r"^\|\s*[-:]+\s*\|", s):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) >= 3 and cells[0] != "ledger_id" and cells[2]:
            ledger_nodes_in_md.add(cells[2])

    # Parse nodes across Frontier, Folded, and Locked sections
    known_node_ids = set()

    def _collect_top_bullets(lines: List[str]) -> List[Tuple[str, List[str]]]:
        items: List[Tuple[str, List[str]]] = []
        for ln in lines:
            if not ln.strip() or ln.strip().startswith("<!--"):
                continue
            if re.match(r"^(?:[-*+]|\d+\.)\s+", ln):
                items.append((ln.strip(), []))
            elif re.match(r"^\s{2,}(?:[-*+])\s+", ln) and items:
                items[-1][1].append(ln.strip())
        return items

    frontier_items = _collect_top_bullets(_find_section(sections, "Territories & Frontier Nodes") or [])
    folded_items = _collect_top_bullets(_find_section(sections, "Folded Dead-Ends") or [])
    locked_items = _collect_top_bullets(_find_section(sections, "Locked Claims & ADRs") or [])

    def _is_placeholder_bullet(line: str) -> bool:
        cleaned = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line).strip().lower()
        return cleaned in ("_none_", "none", "(none)", "（暂无）", "暂无", "-")

    all_section_items = (
        [("frontier", it) for it in frontier_items]
        + [("folded", it) for it in folded_items]
        + [("locked", it) for it in locked_items]
    )

    for sec_kind, (headline, sublines) in all_section_items:
        if _is_placeholder_bullet(headline):
            continue
        nid = _extract_tag(headline, "NODE")
        status_tag = _extract_tag(headline, "STATUS")
        kind_tag = _extract_tag(headline, "KIND") or ""

        if sec_kind == "folded" and not status_tag:
            status_tag = "folded"
        elif sec_kind == "locked" and not status_tag:
            status_tag = "locked"

        if not nid:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node bullet missing [NODE:<id>] tag in STATE.md: '{headline[:80]}'.",
                "Prefix every node bullet with [NODE:<id>] and [STATUS:<status>].",
            )
            nid_ref = None
        else:
            if nid in known_node_ids:
                fc.add(
                    "blocker",
                    "RM-GRAPH-001",
                    f"Duplicate [NODE:{nid}] entry across sections in STATE.md.",
                    "List each node once in its canonical status section in STATE.md.",
                    node_id=nid,
                )
            known_node_ids.add(nid)
            nid_ref = nid

        if status_tag not in VALID_NODE_STATUSES:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"Node '{nid_ref or '?'}' in STATE.md has invalid [STATUS:{status_tag}].",
                f"Use one of: {', '.join(sorted(VALID_NODE_STATUSES))}.",
                node_id=nid_ref,
            )
            continue

        anc_tokens = _parse_anchor_tokens(_extract_tag(headline, "ANCHOR"))
        adr_tokens = _parse_adr_tokens(_extract_tag(headline, "ADR"))
        ledger_tok = _extract_tag(headline, "LEDGER")
        has_ledger_tag = bool(
            ledger_tok and ledger_tok.strip().lower() not in ("", "-", "none", "null")
        ) or (nid_ref in ledger_nodes_in_md if nid_ref else False)

        # Extract optional indented "- Bound: ..." line
        bound_text = ""
        for sub in sublines:
            bm = re.match(r"^(?:[-*+])\s*Bound\s*:\s*(.*)$", sub, flags=re.IGNORECASE)
            if bm:
                bound_text = bm.group(1).strip()

        if status_tag == "locked":
            # RM-LOCK-001
            if len(anc_tokens) < 1:
                fc.add(
                    "blocker",
                    "RM-LOCK-001",
                    f"Locked node '{nid_ref or '?'}' in STATE.md lacks [ANCHOR:...] reference (无锚点不锁定).",
                    "Attach at least one verified [ANCHOR:<id>(primary,verified)] tag to every locked node.",
                    node_id=nid_ref,
                )
            elif any(not a["verified"] for a in anc_tokens):
                fc.add(
                    "blocker",
                    "RM-LOCK-001",
                    f"Locked node '{nid_ref or '?'}' in STATE.md cites an unverified anchor.",
                    "Verify all anchors before marking a node [STATUS:locked].",
                    node_id=nid_ref,
                )

            # RM-LOCK-002
            accepted_adrs = [a for a in adr_tokens if a["status"] == "accepted"]
            if len(accepted_adrs) < 1:
                fc.add(
                    "blocker",
                    "RM-LOCK-002",
                    f"Locked node '{nid_ref or '?'}' in STATE.md lacks an accepted [ADR:<id>(accepted)] tag.",
                    "Link an accepted ADR via [ADR:ADR-001(accepted)] before locking.",
                    node_id=nid_ref,
                )
            if not _is_nonempty_str(bound_text):
                fc.add(
                    "blocker",
                    "RM-LOCK-002",
                    f"Locked node '{nid_ref or '?'}' in STATE.md is missing an indented '- Bound: <interpretation_bound>' line.",
                    "Add an indented '- Bound: ...' line under the locked node specifying its validity bound.",
                    node_id=nid_ref,
                )

            # RM-HUM-001 / RM-HUM-002
            if domain == "humanities_text" or kind_tag == "textual_claim":
                primary_ancs = [
                    a for a in anc_tokens if a["tier"] == "primary" and a["verified"]
                ]
                if len(primary_ancs) == 0:
                    fc.add(
                        "blocker",
                        "RM-HUM-001",
                        f"Humanities/textual locked node '{nid_ref or '?'}' in STATE.md has no verified primary anchor (e.g. [ANCHOR:ANC-001(primary,verified)]).",
                        "Cite at least one verified primary source anchor (primary,verified) before locking.",
                        node_id=nid_ref,
                    )
                elif len(primary_ancs) == 1:
                    if len(bound_text) < 15:
                        fc.add(
                            "blocker",
                            "RM-HUM-002",
                            f"Single-primary-source locked node '{nid_ref or '?'}' in STATE.md requires '- Bound:' >= 15 chars.",
                            "Expand '- Bound:' to >= 15 characters clearly delimiting literal text vs inference.",
                            node_id=nid_ref,
                        )
                    else:
                        fc.add(
                            "info",
                            "RM-HUM-002",
                            f"单一原典孤证已由阐释边界限定（STATE.md 节点 '{nid_ref or '?'}'）。",
                            "可继续补充平行一手史料或出土文献互证。",
                            node_id=nid_ref,
                        )

        elif status_tag == "folded":
            # Extract FoldReason: ... | Salvage: ... (stop only at '|' or known inline tags or EOL)
            tag_boundary = r"(?:\||\[(?:ANCHOR|LEDGER|NODE|STATUS|TERRITORY|KIND|ADR|DELTA):|$)"
            fr_match = re.search(
                rf"FoldReason\s*:\s*(.*?)(?=\s*{tag_boundary})",
                headline,
                flags=re.IGNORECASE,
            )
            sv_match = re.search(
                rf"Salvage\s*:\s*(.*?)(?=\s*{tag_boundary})",
                headline,
                flags=re.IGNORECASE,
            )
            fold_reason = fr_match.group(1).strip() if fr_match else ""
            salvage_val = sv_match.group(1).strip() if sv_match else ""
            if len(fold_reason) < 10:
                fc.add(
                    "blocker",
                    "RM-FOLD-001",
                    f"Folded node '{nid_ref or '?'}' in STATE.md lacks 'FoldReason: <>=10 chars>'.",
                    "Include '| FoldReason: <specific >=10 char failure reason>' on the folded node bullet.",
                    node_id=nid_ref,
                )
            if not salvage_val:
                fc.add(
                    "blocker",
                    "RM-FOLD-001",
                    f"Folded node '{nid_ref or '?'}' in STATE.md lacks non-empty 'Salvage: <...>'.",
                    "Include '| Salvage: <reusable constraint or lesson>' on the folded node bullet.",
                    node_id=nid_ref,
                )
            if len(anc_tokens) < 1 and not has_ledger_tag:
                fc.add(
                    "blocker",
                    "RM-FOLD-002",
                    f"Folded node '{nid_ref or '?'}' in STATE.md lacks both [ANCHOR:...] and [LEDGER:...] trace.",
                    "Attach [ANCHOR:<id>] or [LEDGER:<id>] to preserve verifiable evidence of the dead end.",
                    node_id=nid_ref,
                )

    # L1 Deltas check (RM-SYNC-001) after collecting known_node_ids
    delta_bullets = [
        it
        for it in _collect_top_bullets(_find_section(sections, "L1 Deltas") or [])
        if not _is_placeholder_bullet(it[0])
    ]
    if len(delta_bullets) > 3:
        fc.add(
            "blocker",
            "RM-SYNC-001",
            f"STATE.md '## L1 Deltas' contains {len(delta_bullets)} items (hard cap is <= 3).",
            "Keep at most 3 high-signal L1 deltas in STATE.md.",
        )
    for idx, (dline, _) in enumerate(delta_bullets):
        dnid = _extract_tag(dline, "NODE")
        dkind = _extract_tag(dline, "DELTA")
        if dkind is not None and dkind not in VALID_DELTA_KINDS:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                f"STATE.md L1 delta #{idx + 1} has invalid [DELTA:{dkind}].",
                f"Use one of: {', '.join(sorted(VALID_DELTA_KINDS))}.",
            )
        if not dnid:
            fc.add(
                "blocker",
                "RM-SYNC-001",
                f"STATE.md L1 delta #{idx + 1} is missing [NODE:<id>] reference.",
                "Tag every L1 delta bullet with [DELTA:<kind>] and [NODE:<id>].",
            )
        elif known_node_ids and dnid not in known_node_ids:
            fc.add(
                "blocker",
                "RM-SYNC-001",
                f"STATE.md L1 delta #{idx + 1} references unknown node '{dnid}'.",
                "Ensure [NODE:<id>] in L1 Deltas matches a node listed in STATE.md.",
            )


def render_state_md(
    atlas: Dict[str, Any],
    adrs: List[Dict[str, Any]],
    ledger: List[Dict[str, str]],
) -> str:
    proj = atlas.get("project", {})
    sync = atlas.get("sync_digest", {})
    territories = sorted(
        atlas.get("territories", []), key=lambda t: t.get("order", 0)
    )
    nodes = atlas.get("nodes", [])
    anchors_by_id = {a["id"]: a for a in atlas.get("anchors", []) if "id" in a}
    adrs_by_id = {a["id"]: a for a in adrs if "id" in a}
    ledger_by_node: Dict[str, List[str]] = {}
    for row in ledger:
        nid = row.get("node_id", "")
        lid = row.get("ledger_id", "")
        if nid and lid:
            ledger_by_node.setdefault(nid, []).append(lid)

    def _oneline(val: Any) -> str:
        return re.sub(r"[\r\n]+", " ", str(val if val is not None else "")).strip()

    def _q(val: Any) -> str:
        s = _oneline(val).replace("\\", "\\\\").replace('"', '\\"')
        return f'"{s}"'

    lines: List[str] = [
        "---",
        f'schema_version: "{SCHEMA_VERSION}"',
        'mode: "state_md"',
        f"project_id: {_q(proj.get('id', ''))}",
        f"domain: {_q(proj.get('domain', ''))}",
        f"title: {_q(proj.get('title', ''))}",
        f"north_star: {_q(proj.get('north_star', ''))}",
        f"cold_start_summary: {_q(proj.get('cold_start_summary', ''))}",
        f"sync_seq: {sync.get('seq', 0)}",
        f"updated_at: {_q(proj.get('updated_at', _utc_now_iso()))}",
        "---",
        "",
        "## L0 Pulse",
        _oneline(sync.get("l0_pulse", "")),
        "",
        "## L1 Deltas (Max 3)",
    ]

    deltas = sync.get("l1_deltas", [])
    if not deltas:
        lines.append("- _None_")
    else:
        for d in deltas:
            aid = _oneline(d.get("anchor_id")) or "-"
            lines.append(
                f"- [DELTA:{_oneline(d.get('kind', 'advance'))}] [NODE:{_oneline(d.get('node_id', ''))}] "
                f"{_oneline(d.get('summary', ''))} [ANCHOR:{aid}]"
            )

    lines.extend(["", "## Territories & Frontier Nodes"])
    frontier_nodes = [
        n for n in nodes if n.get("status") in ("exploring", "active", "blocked")
    ]
    if not frontier_nodes:
        lines.append("- _None_")
    else:
        for terr in territories:
            tid = _oneline(terr.get("id", ""))
            tnodes = [n for n in frontier_nodes if n.get("territory_id") == tid]
            if not tnodes:
                continue
            lines.append(
                f"### [{tid}] {_oneline(terr.get('title', ''))} — {_oneline(terr.get('question', ''))}"
            )
            for n in tnodes:
                arefs = ",".join(n.get("anchor_refs", [])) or "-"
                adrrefs = ",".join(n.get("adr_refs", [])) or "-"
                conf = float(n.get("confidence", 0.0))
                lines.append(
                    f"- [NODE:{_oneline(n['id'])}] [STATUS:{_oneline(n['status'])}] [KIND:{_oneline(n['kind'])}] "
                    f"**{_oneline(n['title'])}** (conf: {conf:.2f}) — {_oneline(n['summary'])} "
                    f"[ANCHOR:{arefs}] [ADR:{adrrefs}]"
                )

    lines.extend(["", "## Folded Dead-Ends (Archive)"])
    folded_nodes = [n for n in nodes if n.get("status") == "folded"]
    if not folded_nodes:
        lines.append("- _None_")
    else:
        for n in folded_nodes:
            fm = n.get("fold_meta") or {}
            reason = _oneline(fm.get("fold_reason", "")).replace("|", "／")
            salvage = _oneline(fm.get("salvage_value", "")).replace("|", "／")
            arefs = ",".join(n.get("anchor_refs", [])) or "-"
            lrefs = ",".join(ledger_by_node.get(n["id"], [])) or "-"
            lines.append(
                f"- [NODE:{_oneline(n['id'])}] [STATUS:folded] [TERRITORY:{_oneline(n.get('territory_id', ''))}] "
                f"**{_oneline(n['title'])}** | FoldReason: {reason} | Salvage: {salvage} "
                f"[ANCHOR:{arefs}] [LEDGER:{lrefs}]"
            )

    lines.extend(["", "## Locked Claims & ADRs"])
    locked_nodes = [n for n in nodes if n.get("status") == "locked"]
    if not locked_nodes:
        lines.append("- _None_")
    else:
        for n in locked_nodes:
            anc_parts: List[str] = []
            for aid in n.get("anchor_refs", []):
                anc = anchors_by_id.get(aid)
                if anc:
                    vflag = "verified" if anc.get("verified") is True else "unverified"
                    anc_parts.append(f"{aid}({anc.get('source_tier', 'primary')},{vflag})")
                else:
                    anc_parts.append(aid)
            anc_str = ",".join(anc_parts) or "-"

            lm = n.get("lock_meta") or {}
            adr_id = lm.get("adr_id", "")
            adr_obj = adrs_by_id.get(adr_id)
            if adr_id and adr_obj:
                adr_str = f"{adr_id}({adr_obj.get('status', 'accepted')})"
                bound = _oneline(adr_obj.get("interpretation_bound"))
            elif adr_id:
                adr_str = adr_id
                bound = ""
            else:
                adr_str = "-"
                bound = ""

            lines.append(
                f"- [NODE:{_oneline(n['id'])}] [STATUS:locked] [TERRITORY:{_oneline(n.get('territory_id', ''))}] "
                f"[KIND:{_oneline(n.get('kind', ''))}] **{_oneline(n['title'])}** — {_oneline(n['summary'])} "
                f"[ANCHOR:{anc_str}] [ADR:{adr_str}]"
            )
            if bound:
                lines.append(f"  - Bound: {bound}")

    lines.extend(
        [
            "",
            "## Recent Ledger Tail",
            "| ledger_id | timestamp | node_id | phase | action | input_or_edition | outcome_or_metric | decision_impact | anchor_id |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )
    for row in ledger[-8:]:
        escaped_cells = [
            _oneline(row.get(col, "")).replace("|", "\\|")
            for col in LEDGER_COLUMNS
        ]
        lines.append("| " + " | ".join(escaped_cells) + " |")

    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Workspace Starter Initializer (--init)
# ---------------------------------------------------------------------------

DOMAIN_PRESETS: Dict[str, Dict[str, Any]] = {
    "compute_sim": {
        "default_title": "Numerical & Kernel Scaling Investigation",
        "default_north_star": "Which algorithmic and precision regime achieves target accuracy and throughput across scale without numerical instability?",
        "territory_title": "Baseline & Scaling Frontier",
        "territory_question": "How do accuracy, latency, and stability scale across candidate configurations?",
        "color_token": "cobalt",
        "root_facets": {
            "object": "Target model/simulation kernel across sequence lengths and random seeds",
            "method": "Controlled multi-seed benchmark & ablation sweep against dense reference",
            "anchor_spec": "Reproducible metric_run artifact with seed, config hash, mean±std error, and throughput",
            "gate_rule": ">=3 seeds verified, zero NaN divergence, relative error within tolerance, accepted ADR",
        },
        "child_kind": "hypothesis",
        "child_title": "Primary Candidate Regime Hypothesis",
        "child_summary": "Initial testable scaling hypothesis awaiting controlled baseline benchmark run.",
    },
    "eng_system": {
        "default_title": "System Architecture & Reliability Trade-off Exploration",
        "default_north_star": "Which system architecture satisfies end-to-end latency, throughput, and fault-recovery SLAs under minimal operational complexity?",
        "territory_title": "Core Architecture & Failure Boundaries",
        "territory_question": "Where are the bottleneck and failure-isolation boundaries across candidate designs?",
        "color_token": "ochre",
        "root_facets": {
            "object": "End-to-end service pipeline, state store, and fault-handling boundary",
            "method": "Prototype benchmark + fault-injection stress test against SLA targets",
            "anchor_spec": "commit_artifact + metric_run recording P50/P99 latency, throughput, and recovery time",
            "gate_rule": "P99 SLA met under fault load, rollback path verified, accepted ADR with blast-radius bound",
        },
        "child_kind": "design",
        "child_title": "Candidate Architecture Prototype A",
        "child_summary": "Primary architectural design option queued for minimal benchmark & failure-injection validation.",
    },
    "humanities_text": {
        "default_title": "传世文献与出土材料互证考辨课题",
        "default_north_star": "核心史实或文本命题在一手原典与平行材料中的确切纪年、文本源流及可推论边界何在？",
        "territory_title": "原典本证与异文考辨",
        "territory_question": "各传世善本与出土文献对该命题的记载有何异同，何者为第一手本证？",
        "color_token": "jade",
        "root_facets": {
            "object": "传世点校本/善本原典卷叶与相关出土文书、碑刻材料",
            "method": "版本对读、史源排比、他书互证与孤证/默证审视",
            "anchor_spec": "primary_text 锚点，载明书名·篇卷·版本·页码/叶次及逐字原文摘录",
            "gate_rule": "严禁仅凭二手论著锁定（RM-HUM-001）；孤证须在ADR明确限定阐释边界（RM-HUM-002）",
        },
        "child_kind": "textual_claim",
        "child_title": "待考核心文本/史实假说支线",
        "child_summary": "初步检索所得待核命题，尚待核查一手原典点校本卷叶及平行史料互证。",
    },
    "lit_scoping": {
        "default_title": "Literature Scoping & Research Problem Formulation",
        "default_north_star": "What genuine methodological gap remains open against the strongest recent baselines, and is a tractable thesis viable?",
        "territory_title": "Landscape Taxonomy & Strongest Baselines",
        "territory_question": "How do competing paradigms compare under fair evaluation, and where do they systematically fail?",
        "color_token": "plum",
        "root_facets": {
            "object": "Core corpus of seed papers, forward/backward snowball citations, and SOTA benchmarks",
            "method": "Systematic scoping matrix, strongest-baseline comparison, and contradiction synthesis",
            "anchor_spec": "literature_doi anchors with exact DOI/arXiv ID, table/section locator, and verbatim claim/metric",
            "gate_rule": "Strongest baselines covered (anti-strawman), open gap verified, kill-switch feasibility passed",
        },
        "child_kind": "synthesis",
        "child_title": "Candidate Gap & Problem Formulation",
        "child_summary": "Initial gap hypothesis awaiting forward/backward citation snowball verification.",
    },
    "hybrid": {
        "default_title": "Cross-Disciplinary Hybrid Research Exploration",
        "default_north_star": "How do empirical/computational evidence and primary textual/domain evidence converge to answer the core research question?",
        "territory_title": "Foundational Framing & Evidence Alignment",
        "territory_question": "Which primary sources and empirical runs jointly constrain the core hypothesis?",
        "color_token": "cobalt",
        "root_facets": {
            "object": "Joint primary corpus and computational/empirical evaluation pipeline",
            "method": "Dual-track empirical verification and source-tier epistemic auditing",
            "anchor_spec": "Verified primary_text / metric_run / literature_doi anchors with exact locators",
            "gate_rule": "All referenced anchors verified + accepted ADR with explicit cross-domain interpretation_bound",
        },
        "child_kind": "hypothesis",
        "child_title": "Initial Cross-Domain Working Hypothesis",
        "child_summary": "Starter working branch awaiting empirical and primary-source anchoring.",
    },
}


def init_workspace(
    raw_dir: Path,
    domain: str,
    title: Optional[str],
    north_star: Optional[str],
) -> Path:
    if domain not in VALID_DOMAINS:
        raise ValueError(
            f"Invalid domain '{domain}'. Expected one of: {', '.join(sorted(VALID_DOMAINS))}."
        )

    rm_dir = raw_dir if raw_dir.name == ".research-map" else (raw_dir / ".research-map")
    rm_dir.mkdir(parents=True, exist_ok=True)

    preset = DOMAIN_PRESETS[domain]
    now = _utc_now_iso()
    proj_title = (title or "").strip() or preset["default_title"]
    proj_ns = (north_star or "").strip() or preset["default_north_star"]
    slug = re.sub(r"[^a-z0-9]+", "-", proj_title.lower()).strip("-")[:28] or domain

    atlas: Dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "project": {
            "id": f"proj-{slug}",
            "title": proj_title,
            "domain": domain,
            "north_star": proj_ns,
            "created_at": now,
            "updated_at": now,
            "cold_start_summary": (
                f"Workspace initialized under '{domain}' paradigm. Root question N-Q1 is active "
                f"and initial candidate branch N-H1 is queued for first evidence collection."
            ),
        },
        "sync_digest": {
            "seq": 1,
            "timestamp": now,
            "l0_pulse": f"Initialized '{proj_title}'; ready to collect first verified anchors on N-Q1 / N-H1.",
            "l1_deltas": [
                {
                    "node_id": "N-Q1",
                    "kind": "advance",
                    "summary": "Initialized research map charter, starter territory T-01, and root question N-Q1.",
                    "anchor_id": "",
                }
            ],
        },
        "territories": [
            {
                "id": "T-01",
                "title": preset["territory_title"],
                "question": preset["territory_question"],
                "order": 1,
                "color_token": preset["color_token"],
                "summary": "Initial core territory established at workspace initialization.",
            }
        ],
        "nodes": [
            {
                "id": "N-Q1",
                "territory_id": "T-01",
                "parent_id": None,
                "title": proj_ns[:90],
                "kind": "question",
                "status": "active",
                "confidence": 0.5,
                "summary": f"Root research question governing '{proj_title}'.",
                "facets": preset["root_facets"],
                "anchor_refs": [],
                "adr_refs": ["ADR-000"],
                "fold_meta": None,
                "lock_meta": None,
                "next_action": "Execute initial baseline run / primary source sweep and mint ANC-001.",
                "position": None,
            },
            {
                "id": "N-H1",
                "territory_id": "T-01",
                "parent_id": "N-Q1",
                "title": preset["child_title"],
                "kind": preset["child_kind"],
                "status": "exploring",
                "confidence": 0.35,
                "summary": preset["child_summary"],
                "facets": preset["root_facets"],
                "anchor_refs": [],
                "adr_refs": [],
                "fold_meta": None,
                "lock_meta": None,
                "next_action": "Gather first verifiable anchor or fold with documented reason if falsified.",
                "position": None,
            },
        ],
        "edges": [
            {
                "from": "N-Q1",
                "to": "N-H1",
                "relation": "derives",
                "label": "initial hypothesis",
            }
        ],
        "anchors": [],
        "audit_findings": [],
    }

    starter_adr = {
        "id": "ADR-000",
        "timestamp": now,
        "title": f"Research Charter & Epistemic Gate Protocol ({domain})",
        "status": "proposed",
        "domain": domain,
        "node_ids": ["N-Q1"],
        "context": f"Project '{proj_title}' initialized with North Star: {proj_ns}",
        "decision": "Enforce Research-Map v1.0 hard epistemic gates: no lock without verified anchors & accepted ADR, no fold without >=10-char failure reason & salvage trace, L1 deltas <= 3.",
        "alternatives_folded": [],
        "anchor_refs": [],
        "consequences": "All downstream hypotheses, experiments, and textual claims maintain reproducible provenance.",
        "interpretation_bound": "Initial charter only; no substantive empirical or textual conclusions are locked yet.",
    }

    starter_ledger_row = {
        "ledger_id": "L-001",
        "timestamp": now,
        "node_id": "N-Q1",
        "phase": "init",
        "action": "Initialize .research-map workspace",
        "input_or_edition": f"domain={domain}",
        "outcome_or_metric": "Created atlas.json, adr.jsonl, ledger.tsv, and STATE.md",
        "decision_impact": "Activated root question N-Q1 and initial branch N-H1",
        "anchor_id": "",
    }

    _write_text(
        rm_dir / "atlas.json",
        json.dumps(atlas, ensure_ascii=False, indent=2) + "\n",
    )
    _write_text(
        rm_dir / "adr.jsonl",
        json.dumps(starter_adr, ensure_ascii=False) + "\n",
    )
    ledger_tsv_text = (
        "\t".join(LEDGER_COLUMNS)
        + "\n"
        + "\t".join(starter_ledger_row[c] for c in LEDGER_COLUMNS)
        + "\n"
    )
    _write_text(rm_dir / "ledger.tsv", ledger_tsv_text)
    issues_path = rm_dir / "issues.json"
    if not issues_path.exists():
        _write_text(issues_path, '{"version": 1, "nodes": {}, "issues": []}\n')
    state_md_text = render_state_md(atlas, [starter_adr], [starter_ledger_row])
    _write_text(rm_dir / "STATE.md", state_md_text)
    return rm_dir


# ---------------------------------------------------------------------------
# HTML Compiler (--render)
# ---------------------------------------------------------------------------


def compile_html(
    atlas: Dict[str, Any],
    adrs: List[Dict[str, Any]],
    ledger: List[Dict[str, str]],
    report: Dict[str, Any],
    template_path: Path,
    out_html_path: Path,
    issues: Optional[Dict[str, Any]] = None,
    project_base: str = "./",
) -> None:
    if not template_path.is_file():
        raise FileNotFoundError(
            f"HTML template not found at '{template_path}'. Ensure assets/atlas-template.html exists or pass --template."
        )
    template_html = _read_text(template_path)
    if issues is not None:
        from interactive_atlas import add_interactive_ui

        template_html = add_interactive_ui(template_html, project_base)
    start_idx = template_html.find(HTML_START_MARKER)
    end_idx = template_html.find(
        HTML_END_MARKER,
        start_idx + len(HTML_START_MARKER) if start_idx != -1 else 0,
    )
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        raise ValueError(
            f"Template '{template_path}' does not contain valid {HTML_START_MARKER} ... {HTML_END_MARKER} markers."
        )

    compiled: Dict[str, Any] = dict(atlas)
    if issues is not None:
        compiled["issues_ledger"] = issues
    compiled["adrs"] = adrs
    compiled["ledger"] = ledger
    compiled["validation"] = {
        "passed": report["passed"],
        "error_count": report["error_count"],
        "warning_count": report["warning_count"],
        "checked_at": report["checked_at"],
        "findings": report["findings"],
    }

    raw_json = json.dumps(compiled, ensure_ascii=False, indent=2)
    # Prevent premature </script> termination or HTML comment injection inside <script>
    # using 100% RFC 8259-compliant JSON escapes (<\/script and \u003c!--).
    safe_json = re.sub(
        r"</(?i:script)", lambda m: "<\\/" + m.group(0)[2:], raw_json
    ).replace("<!--", "\\u003c!--")

    rendered = (
        template_html[: start_idx + len(HTML_START_MARKER)]
        + " "
        + safe_json
        + " "
        + template_html[end_idx:]
    )
    _write_text(out_html_path, rendered)


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------


def _print_human_report(report: Dict[str, Any], extra_notes: List[str]) -> None:
    status_tag = "PASS" if report["passed"] else "FAIL"
    print(
        f"[{status_tag}] research-map validation ({report['mode']}) — {report['target']}"
    )
    print(
        f"       blockers={report['error_count']}  warnings={report['warning_count']}  info={report['info_count']}"
    )
    for f in report["findings"]:
        sev = f["severity"].upper()
        nid_part = f" [node={f['node_id']}]" if f.get("node_id") else ""
        print(f"  - [{sev}] {f['rule_code']}{nid_part}: {f['message']}")
        if sev in ("BLOCKER", "WARNING"):
            print(f"      Remediation: {f['remediation']}")
    for note in extra_notes:
        print(f"  * {note}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="validate_atlas.py",
        description="Validate, initialize, export STATE.md, or render HTML for a Research-Map workspace.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        help="Path to project dir, .research-map/ dir, atlas.json, or STATE.md",
    )
    parser.add_argument(
        "--init",
        dest="init_dir",
        nargs="?",
        const="__USE_POS_PATH__",
        metavar="DIR",
        help="Initialize a valid .research-map/ workspace in DIR",
    )
    parser.add_argument(
        "--domain",
        default="compute_sim",
        choices=sorted(VALID_DOMAINS),
        help="Research paradigm for --init (default: compute_sim)",
    )
    parser.add_argument(
        "--title",
        default=None,
        help="Project title for --init",
    )
    parser.add_argument(
        "--north-star",
        dest="north_star",
        default=None,
        help="Core North Star research question for --init",
    )
    parser.add_argument(
        "--render",
        dest="render_out",
        nargs="?",
        const="__DEFAULT_HTML__",
        metavar="OUT_HTML",
        help="Compile ATLAS_DATA into standalone HTML file",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Render the dense, connected map with issue branches even without issues.json",
    )
    parser.add_argument(
        "--template",
        dest="template_path",
        default=None,
        help="Custom path to atlas-template.html (default: ../assets/atlas-template.html)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Render HTML even when blocker validation errors exist",
    )
    parser.add_argument(
        "--export-state-md",
        dest="export_state_md",
        nargs="?",
        const="__DEFAULT_STATE_MD__",
        metavar="OUT_MD",
        help="Export canonical STATE.md from a .research-map/ workspace",
    )
    parser.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit machine-readable JSON validation report",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warning findings as validation failures",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    extra_notes: List[str] = []

    # Handle --init mode
    if args.init_dir is not None:
        raw_init = args.path if args.init_dir == "__USE_POS_PATH__" else args.init_dir
        if not raw_init:
            parser.error("--init requires a target directory path.")
        init_target = Path(raw_init).resolve()
        try:
            rm_dir = init_workspace(
                raw_dir=init_target,
                domain=args.domain,
                title=args.title,
                north_star=args.north_star,
            )
        except Exception as exc:
            if args.as_json:
                print(
                    json.dumps(
                        {"passed": False, "error": str(exc)}, ensure_ascii=False, indent=2
                    )
                )
            else:
                print(f"[FAIL] Initialization failed: {exc}", file=sys.stderr)
            return 1

        extra_notes.append(f"Initialized .research-map workspace at: {rm_dir}")
        target_for_validation = rm_dir
    else:
        if not args.path:
            parser.error("A target <path> (or --init <dir>) is required.")
        target_for_validation = Path(args.path).resolve()

    mode, resolved_path = resolve_target(target_for_validation)
    fc = FindingCollector()
    atlas_obj: Optional[Dict[str, Any]] = None
    issues: Optional[Dict[str, Any]] = None
    issues_invalid = False
    adrs_list: List[Dict[str, Any]] = []
    ledger_list: List[Dict[str, str]] = []

    if mode == "missing":
        fc.add(
            "blocker",
            "RM-SCHEMA-001",
            f"Target path does not exist: '{resolved_path}'.",
            "Pass an existing workspace directory, .research-map/ directory, atlas.json, or STATE.md.",
        )
    elif mode == "state_md":
        if args.render_out is not None or args.export_state_md is not None:
            fc.add(
                "blocker",
                "RM-SCHEMA-001",
                "--render and --export-state-md require a .research-map/ workspace directory, not a standalone STATE.md file.",
                "Pass the workspace directory containing .research-map/atlas.json.",
            )
        else:
            validate_state_md(resolved_path, fc)
    else:
        atlas_obj, adrs_list, ledger_list = validate_workspace_bundle(
            mode, resolved_path, fc
        )
        workspace = resolved_path if resolved_path.is_dir() else resolved_path.parent
        issues_path = workspace / "issues.json"
        if atlas_obj is not None and (issues_path.exists() or args.interactive):
            from interactive_atlas import read_issues

            try:
                issues = read_issues(issues_path, atlas_obj)
            except (OSError, ValueError) as exc:
                issues_invalid = True
                fc.add("blocker", "RM-ISSUES-001", str(exc),
                       "Correct issues.json and validate it against the current atlas.")

    report = fc.build_report(
        target=str(resolved_path),
        mode=mode,
        strict=args.strict,
    )

    # Handle --export-state-md
    if args.export_state_md is not None and atlas_obj is not None:
        base_rm_dir = resolved_path if resolved_path.is_dir() else resolved_path.parent
        out_md = (
            base_rm_dir / "STATE.md"
            if args.export_state_md == "__DEFAULT_STATE_MD__"
            else Path(args.export_state_md).resolve()
        )
        md_content = render_state_md(atlas_obj, adrs_list, ledger_list)
        _write_text(out_md, md_content)
        report["exported_state_md"] = str(out_md)
        extra_notes.append(f"Exported STATE.md to: {out_md}")

    # Handle --render
    render_failed = False
    if args.render_out is not None:
        if atlas_obj is None or issues_invalid:
            render_failed = True
        elif report["error_count"] > 0 and not args.force:
            extra_notes.append(
                "Skipped HTML render due to blocker validation errors (pass --force to override)."
            )
            render_failed = True
        else:
            base_rm_dir = (
                resolved_path if resolved_path.is_dir() else resolved_path.parent
            )
            out_html = (
                base_rm_dir / "atlas.html"
                if args.render_out == "__DEFAULT_HTML__"
                else Path(args.render_out).resolve()
            )
            default_tpl = (
                Path(__file__).resolve().parent.parent
                / "assets"
                / "atlas-template.html"
            )
            tpl_path = (
                Path(args.template_path).resolve()
                if args.template_path
                else default_tpl
            )
            try:
                enhanced = issues is not None and (not args.template_path or args.interactive)
                project_base = "./"
                if enhanced:
                    from interactive_atlas import project_base_url

                    project_base = project_base_url(base_rm_dir, out_html)
                compile_html(
                    atlas=atlas_obj,
                    adrs=adrs_list,
                    ledger=ledger_list,
                    report=report,
                    template_path=tpl_path,
                    out_html_path=out_html,
                    issues=issues if enhanced else None,
                    project_base=project_base,
                )
                report["rendered_html"] = str(out_html)
                extra_notes.append(f"Rendered interactive Atlas HTML to: {out_html}")
            except Exception as exc:
                render_failed = True
                report["render_error"] = str(exc)
                extra_notes.append(f"Render error: {exc}")

    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        _print_human_report(report, extra_notes)

    if render_failed:
        return 1
    if args.render_out is not None and args.force:
        return 0
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
