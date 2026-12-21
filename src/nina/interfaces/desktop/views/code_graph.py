"""Read-only Qt presentation of Nina's existing static dependency graph."""

from PySide6.QtCore import Property, QObject, Signal, Slot

from nina.sps.layers.knowledge.modules.code_knowledge_graph.indexing import index_python_package
from nina.sps.layers.knowledge.modules.code_knowledge_graph.models import ModuleNode


def hierarchy():
    from nina.sps.architecture import SPS_LAYERS

    rows = {}

    def walk(node, name, label, depth, description):
        prefix = name + (".modules" if depth == 0 else "")
        children = [prefix + "." + child.key for child in node.subcomponents]
        rows[name] = dict(
            name=name, title=label, depth=depth, children=children, description=description
        )
        for child, path in zip(node.subcomponents, children, strict=True):
            walk(child, path, child.key.replace("_", " ").title(), depth + 1, description)

    for layer in SPS_LAYERS:
        walk(
            layer,
            "nina.sps.layers." + layer.key,
            layer.layer_id + "  " + layer.name,
            0,
            layer.responsibility,
        )
    return rows


class CodeGraphViewModel(QObject):
    changed = Signal()
    selectionChanged = Signal()

    def __init__(self, package, parent=None):
        super().__init__(parent)
        self._package = package
        self._tree = hierarchy()
        self._nodes = {}
        self._incoming = {}
        self._outgoing = {}
        self._edges = 0
        self._issues = 0
        self._details = {}
        self._revision_label = ""
        self._statuses = {}

    @Property(str, notify=changed)
    def revisionLabel(self):
        return self._revision_label

    @Property("QVariantMap", notify=changed)
    def moduleStatuses(self):
        return self._statuses

    def load_snapshot(self, graph, statuses, snapshot_id):
        self._revision_label = snapshot_id
        self._statuses = statuses
        self._nodes = {
            row["name"]: ModuleNode(row["name"], row["path"], tuple(row["symbols"]))
            for row in graph["modules"]
        }
        self._incoming, self._outgoing = {}, {}
        for edge in graph["dependencies"]:
            self._incoming.setdefault(edge["target"], []).append(edge["source"])
            self._outgoing.setdefault(edge["source"], []).append(edge["target"])
        self._edges, self._issues = len(graph["dependencies"]), len(graph["issues"])
        self.changed.emit()
        self.inspect(next((n for n, status in statuses.items()
                           if status != "unchanged" and n in self._nodes), next(iter(self._nodes), "")))

    @Property("QStringList", notify=changed)
    def modules(self):
        return list(self._nodes)

    @Property(int, notify=changed)
    def moduleCount(self):
        return len(self._nodes)

    @Property(int, notify=changed)
    def edgeCount(self):
        return self._edges

    @Property(int, notify=changed)
    def issueCount(self):
        return self._issues

    @Property("QVariantMap", notify=selectionChanged)
    def details(self):
        return self._details

    @Slot(str, result="QVariantMap")
    def diagram(self, name):
        """Return one level of the SPS map and its full ancestry in manifest order."""
        def card(key):
            row = self._tree[key]
            return {
                "name": key,
                "title": row["title"],
                "count": len(row["children"]),
                "depth": row["depth"],
            }

        trail = [
            card(key) for key in self._tree if key == name or name.startswith(key + ".")
        ]
        children = (
            self._tree[name]["children"]
            if name in self._tree
            else [key for key, row in self._tree.items() if not row["depth"]]
        )
        return {"trail": trail, "nodes": [card(key) for key in children], "total": len(self._tree)}

    @Property("QStringList", constant=True)
    def expandableNames(self):
        return [name for name, row in self._tree.items() if row["children"]]

    @Slot(str, "QStringList", result="QVariantList")
    def branches(self, query, expanded):
        query = query.strip().lower().replace("_", " ")
        matches = [k for k, v in self._tree.items() if query in v["title"].lower()]
        visible = set()
        for name, row in self._tree.items():
            if query:
                if any(key == name or key.startswith(name + ".") for key in matches):
                    visible.add(name)
            elif not row["depth"] or name in visible:
                visible.add(name)
                if name in expanded:
                    visible.update(row["children"])
        rows = []
        # Track later siblings at each depth so connector lines end at the last child.
        later = set()
        for name, row in reversed(self._tree.items()):
            if name not in visible:
                continue
            depth = row["depth"]
            later = {level for level in later if level <= depth}
            rows.append(dict(row, last=depth not in later))
            later.add(depth)
        rows.reverse()
        guides = []
        for row in rows:
            guides = guides[:row["depth"]]
            row["guides"] = guides.copy()
            guides.append(not row["last"])
        return rows

    @Slot()
    def refresh(self):
        self._revision_label = ""
        self._statuses = {}
        previous = self._details.get("name", "")
        graph = index_python_package(self._package)
        self._nodes = {node.name: node for node in graph.modules}
        self._incoming, self._outgoing = {}, {}
        for edge in graph.dependencies:
            self._incoming.setdefault(edge.target, []).append(edge.source)
            self._outgoing.setdefault(edge.source, []).append(edge.target)
        self._edges, self._issues = len(graph.dependencies), len(graph.issues)
        self.changed.emit()
        self.inspect(
            previous
            if previous in self._nodes
            else next((n for n in self._tree if n in self._nodes), next(iter(self._nodes), ""))
        )

    @Slot(str)
    def inspect(self, name):
        node = self._nodes.get(name)
        self._details = (
            {
                **self._tree.get(name, {}),
                "name": name,
                "changeStatus": self._statuses.get(name, ""),
                "path": node.path,
                "symbols": list(node.symbols),
                "uses": self._outgoing.get(name, []),
                "usedBy": self._incoming.get(name, []),
            }
            if node
            else {}
        )
        self.selectionChanged.emit()
