"""Read-only Qt projections of the actual SPS baseline, events and snapshots."""

import json
import sqlite3
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot

from nina.sps.layers.experience.modules.execution_traces import ResearchLedger
from nina.sps.layers.knowledge.modules.code_knowledge_graph.queries.revision_diff import (
    compare_snapshots, source_diff,
)
from nina.sps.layers.knowledge.modules.code_knowledge_graph.storage.revisions import materialize
from nina.sps.layers.knowledge.modules.snapshot_management.baseline import BaselineStore
from nina.sps.runtime.priority_lifecycle import PriorityLifecycle


class ResearchDashboard(QObject):
    changed = Signal()

    def __init__(self, folder, graph, parent=None):
        super().__init__(parent)
        self.folder = Path(folder) / "research" if folder else None
        self.graph = graph
        self._baseline = None
        self._records = []
        self._timeline = []
        self._caps = []
        self._detail = {}
        self._selected = ""
        self._error = ""
        self._before = self._after = None
        self._diff = {}
        self._source_diff = ""

    @Property("QVariantList", notify=changed)
    def timeline(self):
        return self._timeline

    @Property("QVariantMap", notify=changed)
    def detail(self):
        return self._detail

    @Property(str, notify=changed)
    def selected(self):
        return self._selected

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property(int, notify=changed)
    def activeCount(self):
        return len({r["capability_id"] for r in self._caps if r["lifecycle"] == "active"}) if self._baseline else -1

    @Property("QVariantList", notify=changed)
    def experiments(self):
        return [{**row["event"]["details"], "event_id": row["event_id"],
                 "run_id": row["run_id"], "utc": row["event"]["utc"]}
                for row in self._records if row["event"]["kind"] == "experiment_result"]

    @Property("QVariantMap", notify=changed)
    def comparison(self):
        if not self._diff:
            return {}
        return {
            "before": self._diff["before"], "after": self._diff["after"],
            "files": [{"path": path, "status": status} for path, status in self._diff["files"].items()
                      if status != "unchanged"],
            "changes": {kind: [{"name": name, "status": status} for name, status in values.items()
                               if status != "unchanged"]
                        for kind, values in self._diff.items() if isinstance(values, dict)},
            "counts": {kind: {status: list(values.values()).count(status)
                              for status in ("added", "modified", "removed", "unchanged")}
                       for kind, values in self._diff.items() if isinstance(values, dict)},
        }

    @Property(str, notify=changed)
    def sourceDiff(self):
        return self._source_diff

    def _catalogue(self):
        rows = {}
        if self._baseline:
            for capability in self._baseline["registry"]:
                rows[capability["revision_id"]] = {
                    **capability, "operation": "baseline", "event_id": "baseline",
                    "introduced": self._baseline["captured_at"],
                    "current_revision": capability["revision_id"],
                }
        current = PriorityLifecycle.active_record(self._records)
        current_revision = current["event"]["details"]["resulting_revision_id"] if current else None
        if current:
            try:
                PriorityLifecycle._check_record(current)
            except (ValueError, KeyError):
                current_revision = None
                self._error = "Recorded generated revision failed current verifier; active count excludes it."
        tested_by_run = {}
        for event in self._records:
            kind = event["event"]["kind"]
            detail = event["event"]["details"]
            if kind == "candidate_tested":
                revision = detail["candidate_revision_id"]
                parent = detail.get("parent_capability")
                tested_by_run[event["run_id"]] = revision
                rows[revision] = {
                    "capability_id": detail["capability_id"], "revision_id": revision,
                    "intent": "Task priority classification", "owner": "L8.capability_creation",
                    "origin": "generated", "lifecycle": "tested", "version": parent["version"] + 1 if parent else 1,
                    "parent_revision_id": detail.get("prior_revision_id"),
                    "source_path": detail["source_path"], "source_sha256": detail["source_sha256"],
                    "verification_contract": detail["verification"]["suite"],
                    "operation": detail.get("operation", "create"), "event_id": event["event_id"],
                    "introduced": event["event"]["utc"], "current_revision": current_revision or "",
                }
            elif kind == "priority_activated":
                capability = detail["capability"]
                revision = capability["revision_id"]
                rows[revision] = {
                    **rows.get(revision, {}), **capability,
                    "lifecycle": "active" if revision == current_revision else "superseded",
                    "operation": detail.get("operation", "create"), "event_id": event["event_id"],
                    "introduced": rows.get(revision, {}).get("introduced", event["event"]["utc"]),
                    "current_revision": current_revision or "",
                }
            elif kind in ("candidate_cancelled", "promotion_blocked"):
                revision = tested_by_run.get(event["run_id"])
                if revision in rows and rows[revision]["lifecycle"] == "tested":
                    rows[revision]["lifecycle"] = "rejected"
            elif kind == "priority_reverted" and detail["prior_revision_id"] in rows:
                rows[detail["prior_revision_id"]]["lifecycle"] = "reverted"
        if current_revision in rows:
            rows[current_revision]["lifecycle"] = "active"
        return list(rows.values())

    @Slot()
    def refresh(self):
        self._error = ""
        self._baseline = None
        self._records = []
        self._timeline = []
        self._caps = []
        try:
            if self.folder and (self.folder / "research-baseline.sqlite3").is_file():
                self._baseline = BaselineStore(self.folder).read()
            if self.folder and (self.folder / "research-events.sqlite3").is_file():
                self._records = ResearchLedger(self.folder).records()
            if self._baseline:
                self._timeline.append({"event_id": "baseline", "kind": "Day 0 baseline",
                                       "utc": self._baseline["captured_at"], "status": "Frozen"})
            for row in self._records:
                detail = row["event"]["details"]
                self._timeline.append({
                    "event_id": row["event_id"], "kind": row["event"]["kind"].replace("_", " ").title(),
                    "utc": row["event"]["utc"], "run_id": row["run_id"],
                    "status": detail.get("outcome", detail.get("approval", detail.get("operation", ""))),
                })
            self._caps = self._catalogue()
        except (ValueError, OSError, sqlite3.Error, KeyError):
            self._error = "Research evidence could not be verified. Nothing is projected as valid."
            self._baseline = None
            self._records = self._timeline = self._caps = []
        ids = [row["event_id"] for row in self._timeline]
        self.selectEvent(self._selected if self._selected in ids else (ids[-1] if ids else ""))

    @Slot(str, str, str, str, str, result="QVariantList")
    def capabilities(self, query, origin, lifecycle, operation, version):
        query = query.strip().casefold()
        return [row for row in self._caps if
                (not query or query in (" ".join(str(row.get(k, "")) for k in
                 ("capability_id", "revision_id", "intent", "owner"))).casefold())
                and (not origin or row["origin"] == origin)
                and (not lifecycle or row["lifecycle"] == lifecycle)
                and (not operation or row["operation"] == operation)
                and (not version or str(row["version"]) == version)]

    @Slot(str)
    def selectEvent(self, event_id):
        self._selected = event_id
        self._detail = {}
        self._before = self._after = None
        self._diff = {}
        self._source_diff = ""
        try:
            if event_id == "baseline" and self._baseline:
                base = self._baseline
                self._detail = {
                    "title": "Frozen Day 0 baseline", "utc": base["captured_at"],
                    "summary": f"{len(base['registry'])} active task capabilities; {len(base['source'])} source files.",
                    "why": "Establish a real pre-evolution reference.",
                    "what": "Actual source, static graph, active registry and trusted task fixture.",
                    "when": base["captured_at"], "how": "Explicit immutable local capture.",
                    "evidence": json.dumps(base["verification"], indent=2),
                    "snapshot": base["snapshot_id"],
                }
                self._before = self._after = base
            else:
                row = next((r for r in self._records if r["event_id"] == event_id), None)
                if row:
                    event = row["event"]
                    detail = event["details"]
                    initial = next((r["event"]["details"] for r in self._records
                                    if r["run_id"] == row["run_id"] and r["event"]["kind"] == "growth_decision"), {})
                    story = {**initial, **detail}
                    self._detail = {
                        "title": event["kind"].replace("_", " ").title(), "utc": event["utc"],
                        "run": row["run_id"], "event": row["event_id"],
                        "summary": str(detail.get("outcome", detail.get("approval", detail.get("operation", event["kind"])))),
                        "requirements": json.dumps({**initial.get("requirements", {}), **detail.get("requirements", {})}, indent=2),
                        "verification": json.dumps(detail.get("verification", {}), indent=2),
                        "decision": json.dumps(story.get("decision", {}), indent=2),
                        "source": detail.get("source", ""), "statusPatch": detail.get("status_patch", {}).get("patch", ""),
                        "evidence": json.dumps({k: v for k, v in detail.items() if k not in
                            ("before_snapshot", "active_snapshot", "candidate_snapshot", "active_registry_before", "active_registry_after")}, indent=2),
                    }
                    for key in ("why", "what", "when", "how"):
                        taxonomy = story.get(key, {})
                        self._detail[key] = (
                            f'{taxonomy.get("explanation", "")} ({taxonomy.get("classification", "")})'
                            if taxonomy else ""
                        )
                    if event["kind"] == "priority_reverted":
                        self._detail.update(why="Explicit user rollback", what="Restore an approved checkpoint",
                                            when=event["utc"], how="Atomic restoration; retained history")
                    after = detail.get("active_snapshot", detail.get("candidate_snapshot"))
                    if self._baseline and after and detail.get("before_snapshot"):
                        self._before = materialize(self._baseline, detail["before_snapshot"])
                        self._after = materialize(self._baseline, after)
            if self._before and self._after:
                self._diff = compare_snapshots(self._before, self._after)
        except (ValueError, KeyError, TypeError):
            self._error = "Selected snapshot could not be verified."
            self._before = self._after = None
            self._diff = {}
        self.changed.emit()

    @Slot(str)
    def graphSide(self, side):
        if side == "live":
            self.graph.refresh()
        else:
            snapshot = self._before if side == "before" else self._after
            if snapshot:
                self.graph.load_snapshot(snapshot["graph"], self._diff["modules"], snapshot["snapshot_id"])
        self.changed.emit()

    @Slot(str)
    def inspectSource(self, path):
        if self._before and self._after:
            self._source_diff = source_diff(self._before, self._after, path)
            self.changed.emit()
