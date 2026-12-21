"""Architecture, static graph and explicit research baseline commands."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .architecture import SPS_ARCHITECTURE_VERSION, SPS_LAYERS
from .layers.knowledge.modules.code_knowledge_graph.indexing import index_python_package


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("components", help="Export the SPS component manifest as JSON.")
    graph = commands.add_parser("code-graph", help="Index local Python code without executing it.")
    graph.add_argument(
        "package",
        type=Path,
        nargs="?",
        default=Path(__file__).resolve().parents[1],
        help="Python package directory (defaults to Nina's own package).",
    )
    baseline = commands.add_parser("freeze-baseline", help="Freeze a disposable task baseline locally.")
    baseline.add_argument("folder", type=Path, help="Local research evidence directory.")
    commands.add_parser("capabilities", help="Export the active baseline task registry.")
    args = parser.parse_args()
    if args.command == "components":
        result = {
            "architecture_version": SPS_ARCHITECTURE_VERSION,
            "components": [asdict(layer) for layer in SPS_LAYERS],
        }
    elif args.command == "capabilities":
        from .layers.software_dna.modules.capability_registry import TaskCapabilityRegistry

        result = TaskCapabilityRegistry().export()
    elif args.command == "freeze-baseline":
        from .layers.knowledge.modules.snapshot_management.baseline import BaselineStore

        snapshot = BaselineStore(args.folder).freeze()
        result = {
            "snapshot_id": snapshot["snapshot_id"],
            "captured_at": snapshot["captured_at"],
            "source_files": len(snapshot["source"]),
            "graph_modules": len(snapshot["graph"]["modules"]),
            "active_capabilities": len(snapshot["registry"]),
            "verification": snapshot["verification"],
        }
    else:
        try:
            result = index_python_package(args.package).to_dict()
        except ValueError as error:
            parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
