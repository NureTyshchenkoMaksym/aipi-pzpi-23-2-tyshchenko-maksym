"""Command-line retrieval, raw ranked distances for inspection."""

import argparse
import json

from .config import Config
from .runtime import build_store


def main():
    p = argparse.ArgumentParser()
    p.add_argument("query")
    p.add_argument("--tag", default=None)
    a = p.parse_args()
    cfg = Config.from_env()
    store = build_store(cfg)
    print(json.dumps(store.raw_search(a.query, cfg.top_k, a.tag), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
