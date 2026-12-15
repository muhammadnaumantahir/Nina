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
