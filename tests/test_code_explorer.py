from nina.interfaces.desktop.views.code_graph import CodeGraphViewModel


def test_code_explorer_exposes_real_index_and_navigable_dependency(qapp, tmp_path):
    package = tmp_path / "sample"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "assistant.py").write_text("from . import tools\n", encoding="utf-8")
    (package / "tools.py").write_text("def summarize(): pass\n", encoding="utf-8")
    explorer = CodeGraphViewModel(package)
    explorer.refresh()
    assert explorer.moduleCount == 3
    assert explorer.edgeCount == 1
    explorer.inspect("sample.assistant")
    assert explorer.details["uses"] == ["sample.tools"]
    explorer.inspect("sample.tools")
    assert explorer.details["symbols"] == ["summarize"]
    assert explorer.details["usedBy"] == ["sample.assistant"]


def test_component_diagram_covers_every_branch(qapp):
    from pathlib import Path

    view = CodeGraphViewModel(Path("src/nina"))
    view.refresh()
    overview = view.diagram("")
    assert len(overview["nodes"]) == 10
    pending = [(node, []) for node in overview["nodes"]]
    seen = set()
    while pending:
        node, parents = pending.pop()
        key = node["name"]
        assert key not in seen and key in view.modules
        seen.add(key)
        branch = view.diagram(key)
        assert [p["name"] for p in branch["trail"]] == parents + [key]
        assert node["count"] == len(branch["nodes"])
        pending.extend((child, parents + [key]) for child in branch["nodes"])
    assert len(seen) == overview["total"]
    assert any(name.endswith(".voice.wake_phrase") for name in seen)
