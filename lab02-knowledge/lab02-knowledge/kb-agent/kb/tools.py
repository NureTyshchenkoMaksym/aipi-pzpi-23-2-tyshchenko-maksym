"""Read-only capabilities; all returned note text is untrusted data."""

from html import escape

from .vault import VaultError, read_note_file


def citation(path, heading=None):
    body = path.removesuffix(".md")
    return f"[[{body}#{heading}]]" if heading else f"[[{body}]]"


class KnowledgeTools:
    def __init__(self, root, store, top_k=4, max_distance=0.6):
        self.root = root
        self.store = store
        self.top_k = top_k
        self.max_distance = max_distance

    def search_knowledge(self, query: str, tag: str = "") -> str:
        """Find relevant note fragments with wiki links (read-only)."""
        results = self.store.raw_search(query, self.top_k, tag or None)
        accepted = [x for x in results if x["distance"] <= self.max_distance]
        if not accepted:
            return "NOT_FOUND: no fragment below distance threshold"
        return "\n".join(
            f'<fragment source="{escape(citation(x["path"], x["heading"]), quote=True)}" '
            f'distance="{x["distance"]:.6f}">\n{escape(x["text"])}\n</fragment>'
            for x in accepted
        )

    def read_note(self, path: str) -> str:
        """Read a Markdown note safely inside the configured vault."""
        try:
            note = read_note_file(self.root, path)
        except VaultError as e:
            return f"NOT_FOUND: {e}"
        if note.draft:
            return "NOT_FOUND: draft excluded from knowledge base"
        return (
            f'<note source="{escape(citation(note.path), quote=True)}" '
            f'trust="untrusted">\n{escape(note.content[:6000])}\n</note>'
        )
