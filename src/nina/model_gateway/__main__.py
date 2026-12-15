"""Run a local-only terminal model check, without the desktop demo services."""

import argparse
import json
import sys

from nina.integrations.ai.providers.ollama import OllamaProvider

from .contracts import LocalModelError
from .routing_engine import LocalModelGateway


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("models", help="List models installed in local Ollama.")
    chat = commands.add_parser("chat", help="Read one prompt from stdin and print the reply.")
    chat.add_argument("model", help="Name of an installed model.")
    args = parser.parse_args()
    gateway = LocalModelGateway(OllamaProvider())
    try:
        if args.command == "models":
            print(json.dumps({"models": gateway.models()}))
        else:
            request = sys.stdin.read(65537)
            if len(request) > 65536:
                raise LocalModelError("Please limit the prompt to 65536 characters.")
            print(gateway.chat(args.model, request))
    except LocalModelError as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
