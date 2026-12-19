import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT = Path(__file__).resolve().parents[1]


def project_path(value: str) -> Path:
    path = Path(value).expanduser()
    return (PROJECT / path).resolve() if not path.is_absolute() else path.resolve()


@dataclass(frozen=True)
class Config:
    vault: Path
    chroma_path: Path
    collection: str = "retro_garage_kb"
    embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768
    chunk_chars: int = 1000
    top_k: int = 4
    max_distance: float = 0.60
    host: str | None = None
    port: int = 8000

    @classmethod
    def from_env(cls):
        load_dotenv(PROJECT / ".env")
        return cls(
            vault=project_path(os.getenv("KB_VAULT", "../../kb-vault")),
            chroma_path=project_path(os.getenv("CHROMA_PATH", "chroma_data")),
            collection=os.getenv("CHROMA_COLLECTION", "retro_garage_kb"),
            embed_model=os.getenv("EMBED_MODEL", "gemini-embedding-001"),
            embed_dim=int(os.getenv("EMBED_DIM", "768")),
            chunk_chars=int(os.getenv("CHUNK_CHARS", "1000")),
            top_k=int(os.getenv("KB_TOP_K", "4")),
            max_distance=float(os.getenv("KB_MAX_DISTANCE", "0.60")),
            host=os.getenv("CHROMA_HOST") or None,
            port=int(os.getenv("CHROMA_PORT", "8000")),
        )
