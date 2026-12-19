"""All use cases through service API; separate demonstration data directory."""
import asyncio
import json
import os
import shutil
import threading
import time
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from app.agent import build_workflow, cloud_model
from app.nodes import request_problem
from kb.embedder import HashEmbedder, GeminiEmbedder
from kb.store import KnowledgeStore
from kb.indexer import index_vault
from kb.vault import read_note_file
from workbench.knowledge import Knowledge
from workbench.journal import Journal
from workbench.exporters import case_rows, testrail_csv, write_approved
from workbench.runner import run_once
from tests.fixtures import happy_model, revision_model
from eval.fixtures import FIXTURES

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = json.loads((ROOT/"eval/requests.json").read_text(encoding="utf-8"))
class ConfigurationError(ValueError): pass

class WorkbenchService:
    def __init__(self, mode, vault, store, journal, knowledge, limit=15):
        self.mode, self.vault, self.store, self.journal, self.knowledge = mode, vault, store, journal, knowledge
        self.limit = limit
        self.lock = threading.RLock()
        self.results = {}

    def remaining(self, session):
        return max(0, self.limit - sum(r["session"] == session for r in self.journal.rows()))

    def _check(self, session, query, team=False):
        if self.remaining(session) <= 0:
            raise ValueError("Ліміт запусків у цій сесії вичерпано.")
        if not query.strip() or len(query) > 2000:
            raise ValueError("Введіть запит (до 2000 символів).")
        if team and request_problem(query):
            raise ValueError(request_problem(query))

    def _record(self, session, kind, query, result, started, before):
        result["id"] = self.journal.append(session, kind, self.mode, query,
            llm_calls=result.get("llm_calls"), fixture_calls=result.get("fixture_calls"),
            embedding_calls=self.store.embedder.calls-before, tokens=result.get("tokens"),
            seconds=round(time.perf_counter()-started,6), status=result["status"],
            sources=len(result.get("sources",[])))
        result["mode"] = self.mode
        return result

    def ask(self, session, query):
        with self.lock:
            self._check(session, query)
            started, before = time.perf_counter(), self.store.embedder.calls
            try:
                result = self.knowledge.answer(query)
                result["llm_calls"] = result.pop("calls")
                result["fixture_calls"] = 0
            except Exception:
                result = {"answer":"Не вдалося отримати відповідь. Перевірте конфігурацію і повторіть.",
                          "sources":[], "status":"error", "tokens":None}
            return self._record(session,"chat",query,result,started,before)

    def generate(self, session, query, on_event=None, revision=False):
        with self.lock:
            self._check(session, query, True)
            if self.mode == "demo":
                sample = next((s for s in SAMPLES if s["request"] == query),None)
                if sample is None:
                    raise ValueError("Демонстраційна модель підтримує лише п’ять наведених навчальних вимог.")
                model = revision_model() if revision and sample["id"]=="R1" else happy_model(FIXTURES[sample["id"]])
            else:
                model = cloud_model()
            started, before = time.perf_counter(), self.store.embedder.calls
            try:
                result = asyncio.run(run_once(build_workflow(model,self.knowledge.search), query,
                                model, "scripted" if self.mode=="demo" else "cloud", on_event))
                result["sources"] = result["state"].get("kb_sources", [])
                result["status"] = result["state"].get("stop_reason","unknown")
                observed = sum(result["calls"].values())
                result["llm_calls"] = observed if self.mode=="cloud" else 0
                result["fixture_calls"] = len(result.get("fixture_calls", [])) if self.mode=="demo" else 0
                result["tokens"] = sum(result["tokens"].values()) if self.mode=="cloud" and result["tokens"] else None
            except Exception as exc:
                result = {"status":"error","state":{},"trace":[],"sources":[],
                          "error":type(exc).__name__,"tokens":None}
            self._record(session,"team",query,result,started,before)
            self.results[result["id"]] = (session,result)
            return result

    def export(self, run_id, session, priority="All"):
        return testrail_csv(self._approved(run_id,session)["state"]["result"],priority)

    def _approved(self, run_id, session):
        owner,result = self.results.get(run_id,(None,None))
        if owner != session or not result or result["status"] != "approved":
            raise ValueError("Немає погодженого результату цієї сесії.")
        return result

    def preview(self, run_id, session, priority="All"):
        return case_rows(self._approved(run_id,session)["state"]["result"],priority)

    def save(self, run_id, session, confirmed):
        with self.lock:
            result = self._approved(run_id,session)
            path = write_approved(self.vault,run_id,result["state"],confirmed,self.mode)
            self.journal.mark_saved(run_id,path)
            try:
                index_vault(self.vault,self.store)
                return path, True
            except Exception:
                return path, False

    def note(self, path):
        return read_note_file(self.vault,path).content

    def history(self):
        return self.journal.rows()

    def journal_csv(self):
        return self.journal.csv_bytes()

    def rate(self, run_id, helpful):
        self.journal.rate(run_id, helpful)

def build_service(mode="cloud", runtime=None, vault=None):
    load_dotenv(ROOT/".env")
    runtime = Path(runtime or ROOT/"runtime").resolve()
    runtime.mkdir(parents=True,exist_ok=True)
    if mode == "demo":
        vault = Path(vault or runtime/"demo-vault").resolve()
        if not vault.exists():
            shutil.copytree(ROOT/"kb-vault",vault)
        embedder = HashEmbedder()
        db, chroma, client = runtime/"demo.db", runtime/"demo-chroma", None
        distance = 0.7619047164916992
        name = "retro_demo"
    elif mode == "cloud":
        if not os.getenv("GEMINI_API_KEY"):
            raise ConfigurationError("Відсутній GEMINI_API_KEY. Заповніть локальний .env або перейдіть у демо.")
        vault = Path(vault or ROOT/os.getenv("OBSIDIAN_VAULT","kb-vault")).resolve()
        if not vault.is_dir():
            raise ConfigurationError("OBSIDIAN_VAULT не знайдено.")
        embedder = GeminiEmbedder(os.getenv("EMBED_MODEL","gemini-embedding-001"),int(os.getenv("EMBED_DIM","768")))
        db = ROOT/os.getenv("WORKBENCH_DB","runtime/workbench.db")
        chroma = ROOT/os.getenv("CHROMA_PATH","chroma_data")
        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"],vertexai=False)
        distance = float(os.getenv("KB_MAX_DISTANCE","0.60"))
        name = os.getenv("CHROMA_COLLECTION","retro_garage_kb")
    else:
        raise ConfigurationError("Невідомий режим.")
    store = KnowledgeStore(chroma,name,embedder)
    index_vault(vault,store)
    knowledge = Knowledge(vault,store,distance,client,os.getenv("GEMINI_MODEL","gemini-3.8-flash"))
    return WorkbenchService(mode,vault,store,Journal(db),knowledge,int(os.getenv("SESSION_RUN_LIMIT","15")))
