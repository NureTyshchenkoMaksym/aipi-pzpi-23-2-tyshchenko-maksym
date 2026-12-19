"""Repeatable local benchmark; no calls to Gemini, no human ratings."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from statistics import mean
from workbench.service import SAMPLES, build_service
from kb.vault import validate_vault

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"evidence"
QUERIES=["Помилки клієнта 400 401 403 404","Параметри та пагінація каталогу",
         "ETag та If-Match","Успішні відповіді 200 201 204","Схеми та перевірка даних"]
def main():
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as tmp:
        svc=build_service("demo",Path(tmp))
        results=[]
        validation=validate_vault(svc.vault)
        before=svc.store.collection.count()
        for q in QUERIES:
            results.append(svc.ask("experiment-chat",q))
        for i in range(2):
            for sample in SAMPLES:
                r=svc.generate("experiment-team",sample["request"],revision=(i==1 and sample["id"]=="R1"))
                assert r["status"]=="approved",r
                results.append(r)
        approved=results[5]
        (OUT/"testrail_sample.csv").write_bytes(svc.export(approved["id"],"experiment-team"))
        note,indexed=svc.save(approved["id"],"experiment-team",True)
        (OUT/"inbox_sample.md").write_text((svc.vault/note).read_text(encoding="utf-8"),encoding="utf-8")
        rows=svc.history()
        summary={"vault":validation,"chunks_initial":before,"chunks_after_demo_save":svc.store.collection.count(),
                 "demo_note_indexed":indexed,"total":len(rows),"gemini_runs":0,"human_ratings":0}
        for kind in ("chat","team"):
            group=[r for r in rows if r["kind"]==kind]
            summary[kind]={"runs":len(group),"avg_seconds":mean(r["seconds"] for r in group),
                "avg_fixture_calls":mean(r["fixture_calls"] for r in group),
                "avg_sources":mean(r["sources"] for r in group),
                "avg_embedding_calls":mean(r["embedding_calls"] for r in group),
                "success":sum(r["status"] in ("ok","approved") for r in group)}
        (OUT/"journal_demo.csv").write_bytes(svc.journal_csv())
        (OUT/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
        (OUT/"run_traces.json").write_text(json.dumps(results,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
        print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
