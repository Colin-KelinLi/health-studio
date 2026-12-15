"""Start the Health Studio server: `uv run health-studio`."""

import argparse
import logging
from pathlib import Path

import uvicorn

from health_studio.server import create_app

DEFAULT_HISTORY_PATH = Path.home() / ".local" / "share" / "health-studio" / "history.jsonl"


def main() -> None:
    parser = argparse.ArgumentParser(description="Score health metrics in the browser.")
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Bind address. The server has no login: keep 127.0.0.1 unless you trust the network.",
    )
    parser.add_argument("--port", type=int, default=8010, help="TCP port.")
    parser.add_argument(
        "--history-path",
        type=Path,
        default=DEFAULT_HISTORY_PATH,
        help="JSON Lines file that holds the entered metrics.",
    )
    arguments = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
    )
    logging.getLogger(__name__).info("the history file is %s", arguments.history_path)
    uvicorn.run(create_app(arguments.history_path), host=arguments.host, port=arguments.port)


if __name__ == "__main__":
    main()
