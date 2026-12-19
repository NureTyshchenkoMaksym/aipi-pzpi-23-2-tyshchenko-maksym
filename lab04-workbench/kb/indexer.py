"""Incremental index: compare note hash, upsert changed, delete stale fragments."""

import argparse
import json

from .chunker import chunks
from .config import Config
from .runtime import build_store
from .vault import iter_notes, validate_vault


def index_vault(root, store, chunk_chars=1000):
    notes = list(iter_notes(root))
    existing = store.inventory()
    stats = {
        "added": 0,
        "updated": 0,
        "unchanged": 0,
        "deleted": 0,
        "chunks_written": 0,
        "chunks_deleted": 0,
        "embedding_batches": 0,
    }
    start_calls = store.embedder.calls
    live = {n.path for n in notes}
    for note in notes:
        records = existing.get(note.path, [])
        if records and all(h == note.note_hash for _, h in records):
            stats["unchanged"] += 1
            continue
        parts = chunks(note, chunk_chars)
        old = {i for i, _ in records}
        new = {c.id for c in parts}
        if parts:
            stats["chunks_written"] += store.replace(parts)
        stale = old - new
        if stale:
            store.collection.delete(ids=sorted(stale))
            stats["chunks_deleted"] += len(stale)
        stats["updated" if records else "added"] += 1
    for path, records in existing.items():
        if path not in live:
            store.collection.delete(ids=[i for i, _ in records])
            stats["deleted"] += 1
            stats["chunks_deleted"] += len(records)
    stats["embedding_batches"] = store.embedder.calls - start_calls
    stats["total_chunks"] = store.collection.count()
    return stats


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    cfg = Config.from_env()
    if args.check:
        print(json.dumps(validate_vault(cfg.vault), ensure_ascii=False, indent=2))
        return
    # Never index scaffolding as student knowledge.
    validation = validate_vault(cfg.vault)
    if (
        validation["completed"] < 15
        or validation["incomplete"]
        or validation["isolated"]
        or validation["broken_links"]
    ):
        raise SystemExit(
            "Complete and validate 15+ student notes first (python -m kb.indexer --check)"
        )
    store = build_store(cfg)
    print(json.dumps(index_vault(cfg.vault, store, cfg.chunk_chars), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
