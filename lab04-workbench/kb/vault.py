"""Read Markdown + YAML only; reject paths outside the vault."""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import frontmatter

WIKILINK = re.compile(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]")


class VaultError(ValueError):
    pass


@dataclass(frozen=True)
class Note:
    path: str
    title: str
    tags: tuple[str, ...]
    source: str
    updated: str
    links: tuple[str, ...]
    note_hash: str
    content: str
    draft: bool

    @property
    def headings(self):
        return [m.group(1).strip() for m in re.finditer(r"^##\s+(.+)$", self.content, re.MULTILINE)]


def resolve_note_path(root: Path, name: str) -> Path:
    root = root.resolve()
    if not isinstance(name, str) or not name.strip() or "\\ " in name or "\x00" in name:
        raise VaultError("invalid note path")
    raw = name.strip().replace("\\", "/")
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw) or ".." in Path(raw).parts:
        raise VaultError("path outside vault")
    raw = raw.split("#", 1)[0]
    candidate = Path(raw)
    if not candidate.suffix:
        candidate = candidate.with_suffix(".md")
    if candidate.suffix != ".md" or any(x.startswith((".", "_")) for x in candidate.parts):
        raise VaultError("only regular visible Markdown notes allowed")
    resolved = (root / candidate).resolve()
    if not resolved.is_relative_to(root):
        raise VaultError("path outside vault")
    if resolved.is_file():
        return resolved
    if len(candidate.parts) == 1:
        matches = [
            p.resolve()
            for p in root.rglob(candidate.name)
            if p.is_file()
            and p.resolve().is_relative_to(root)
            and not any(x.startswith((".", "_")) for x in p.relative_to(root).parts)
        ]
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise VaultError("ambiguous note; use relative path")
    raise VaultError("note not found")


def read_note_file(root: Path, name: str) -> Note:
    root = root.resolve()
    path = resolve_note_path(root, name)
    raw = path.read_bytes()
    post = frontmatter.loads(raw.decode("utf-8"))
    tags = post.get("tags", [])
    if isinstance(tags, str):
        tags = [tags]
    tags = tuple(sorted({str(t).strip().lstrip("#") for t in tags if str(t).strip()}))
    inline = tuple(re.findall(r"(?<!\w)#([\w/-]+)", post.content))
    links = tuple(m.group(1) for m in WIKILINK.finditer(post.content))
    return Note(
        path.relative_to(root).as_posix(),
        path.stem,
        tuple(sorted(set(tags + inline))),
        str(post.get("source") or ""),
        str(post.get("updated") or ""),
        links,
        hashlib.sha256(raw).hexdigest(),
        post.content,
        bool(post.get("draft", False)),
    )


def iter_notes(root: Path, *, include_drafts=False):
    root = root.resolve()
    if not root.is_dir():
        raise VaultError(f"vault not found: {root}")
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if any(x.startswith((".", "_")) for x in rel.parts):
            continue
        n = read_note_file(root, rel.as_posix())
        if include_drafts or not n.draft:
            yield n


def validate_vault(root: Path):
    notes = list(iter_notes(root, include_drafts=True))
    paths = {n.path: n for n in notes}
    degrees = {n.path: 0 for n in notes}
    broken = []
    edges = set()
    for n in notes:
        for link in n.links:
            try:
                target = resolve_note_path(root, link).relative_to(root.resolve()).as_posix()
            except VaultError:
                broken.append([n.path, link])
                continue
            if target in paths and target != n.path:
                edges.add(tuple(sorted((n.path, target))))
    for a, b in edges:
        degrees[a] += 1
        degrees[b] += 1
    invalid = [
        n.path
        for n in notes
        if not n.tags
        or not n.source
        or not n.updated
        or len(n.headings) < 2
        or not n.links
        or n.draft
    ]
    return {
        "files": len(notes),
        "completed": sum(not n.draft for n in notes),
        "folders": sorted({str(Path(n.path).parent) for n in notes}),
        "edges": len(edges),
        "isolated": [p for p, d in degrees.items() if d == 0],
        "broken_links": broken,
        "incomplete": invalid,
    }
