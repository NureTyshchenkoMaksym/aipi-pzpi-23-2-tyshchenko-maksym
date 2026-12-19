"""Run five KB questions and five MAS requests on the configured Gemini model."""
from pathlib import Path
from workbench.service import SAMPLES,build_service
from eval.run_demo import QUERIES
import uuid

def main():
    svc=build_service("cloud")
    session=uuid.uuid4().hex
    for q in QUERIES:
        print("chat",svc.ask(session,q)["status"],flush=True)
    for item in SAMPLES:
        print("team",item["id"],svc.generate(session,item["request"])["status"],flush=True)
    path=Path("runs")/"journal_cloud.csv"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(svc.journal_csv())
    print(path)
if __name__=="__main__": main()
