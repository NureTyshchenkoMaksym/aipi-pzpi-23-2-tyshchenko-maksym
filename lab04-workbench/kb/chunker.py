import hashlib
import re
from dataclasses import dataclass

from .vault import WIKILINK, Note

HEAD = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str
    embedding_text: str
    path: str
    heading: str
    tags: tuple[str, ...]
    note_hash: str
    index: int


def _pieces(text: str, limit: int):
    # Prefer paragraph boundaries, then split long paragraphs at word boundaries.
    acc = ""
    for para in re.split(r"\n\s*\n", text.strip()):
        para = para.strip()
        if not para:
            continue
        if acc and len(acc) + 2 + len(para) <= limit:
            acc += "\n\n" + para
            continue
        if acc:
            yield acc
            acc = ""
        while len(para) > limit:
            split = para.rfind(" ", 0, limit + 1)
            split = split if split > 0 else limit
            yield para[:split].strip()
            para = para[split:].strip()
        acc = para
    if acc:
        yield acc


def chunks(note: Note, chunk_chars: int = 1000):
    if chunk_chars < 64:
        raise ValueError("chunk_chars must be >= 64")
    stack = []
    section_lines = []
    sections = []

    def flush():
        text = "\n".join(section_lines).strip()
        if text:
            heading = stack[-1][1] if stack else note.title
            chain = " > ".join(h for _, h in stack) or note.title
            sections.append((heading, chain, text))

    fenced = False
    for line in note.content.splitlines():
        if line.strip().startswith(("\x60\x60\x60", "~~~")):
            fenced = not fenced
        m = HEAD.match(line) if not fenced else None
        if m:
            flush()
            section_lines.clear()
            depth, heading = len(m.group(1)), m.group(2)
            stack = [(d, h) for d, h in stack if d < depth]
            stack.append((depth, heading))
        else:
            section_lines.append(line)
    flush()
    result = []
    for heading, chain, body in sections:
        for part in _pieces(body, chunk_chars):
            clean = WIKILINK.sub(lambda m: m.group(2) or m.group(1), part)
            index = len(result)
            cid = hashlib.sha256(f"{note.path}:{index}".encode()).hexdigest()
            context = f"{note.title}\n{chain}\nTags: {' '.join(note.tags)}\n{clean}"
            result.append(
                Chunk(cid, part, context, note.path, heading, note.tags, note.note_hash, index)
            )
    return result
