"""Read-only architecture and static graph commands."""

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
    args = parser.parse_args()
    if args.command == "components":
        result = {
            "architecture_version": SPS_ARCHITECTURE_VERSION,
            "components": [asdict(layer) for layer in SPS_LAYERS],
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
