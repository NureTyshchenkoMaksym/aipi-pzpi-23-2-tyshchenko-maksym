import argparse
import html
import json
import re
from pathlib import Path

from kb.vault import VaultError, read_note_file

LINK = re.compile(r"\[\[([^\]]+)\]\]")
SOURCE = re.compile(r'<(?:fragment|note) source="([^"]+)"')


def sources_from_events(events):
    refs = set()
    for event in events:
        observation = event.get("observation") or ""
        refs.update(html.unescape(match) for match in SOURCE.findall(observation))
    return refs


def check_citations(answer, events, root):
    sources = sources_from_events(events)
    links = list(dict.fromkeys(f"[[{x}]]" for x in LINK.findall(answer)))
    valid, invalid = [], []
    for link in links:
        target = link[2:-2]
        path, _, heading = target.partition("#")
        try:
            n = read_note_file(root, path)
            # Exact fragment must be retrieved; whole-note read authorizes its headings.
            authorized = link in sources or f"[[{path}]]" in sources
            exists = not heading or heading in n.headings
        except VaultError:
            authorized = exists = False
        (valid if authorized and exists else invalid).append(link)
    return {
        "valid": valid,
        "invalid": invalid,
        "total": len(links),
        "fraction": len(valid) / len(links) if links else None,
        "grounded": bool(links) and not invalid,
        "refusal": not links
        and not sources
        and ("немає" in answer.casefold() or "не знайдено" in answer.casefold()),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("trace", nargs="+")
    p.add_argument("--vault", required=True)
    a = p.parse_args()
    for f in a.trace:
        data = json.loads(Path(f).read_text(encoding="utf-8"))
        print(
            json.dumps(
                {
                    "trace": f,
                    **check_citations(
                        data.get("state", {}).get("answer", data.get("answer", "")),
                        data["events"],
                        Path(a.vault),
                    ),
                },
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    main()
