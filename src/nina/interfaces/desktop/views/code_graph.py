"""Read-only Qt presentation of Nina's existing static dependency graph."""

from PySide6.QtCore import Property, QObject, Signal, Slot

from nina.sps.layers.knowledge.modules.code_knowledge_graph.indexing import index_python_package


class CodeGraphViewModel(QObject):
    changed = Signal()
    selectionChanged = Signal()

    def __init__(self, package, parent=None):
        super().__init__(parent)
        self._package = package
        self._nodes = {}
        self._incoming = {}
        self._outgoing = {}
        self._edges = 0
        self._issues = 0
        self._details = {}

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

    @Slot()
    def refresh(self):
        previous = self._details.get("name", "")
        graph = index_python_package(self._package)
        self._nodes = {node.name: node for node in graph.modules}
        self._incoming, self._outgoing = {}, {}
        for edge in graph.dependencies:
            self._incoming.setdefault(edge.target, []).append(edge.source)
            self._outgoing.setdefault(edge.source, []).append(edge.target)
        self._edges, self._issues = len(graph.dependencies), len(graph.issues)
        self.changed.emit()
        self.inspect(previous if previous in self._nodes else next(iter(self._nodes), ""))

    @Slot(str)
    def inspect(self, name):
        node = self._nodes.get(name)
        self._details = (
            {
                "name": name,
                "path": node.path,
                "symbols": list(node.symbols),
                "uses": self._outgoing.get(name, []),
                "usedBy": self._incoming.get(name, []),
            }
            if node
            else {}
        )
        self.selectionChanged.emit()
