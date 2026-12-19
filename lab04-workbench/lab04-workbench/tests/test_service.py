import csv
import io
import pytest
from uuid import uuid4
from workbench.service import SAMPLES,build_service,ConfigurationError
from workbench.exporters import testrail_csv as export_csv, case_rows
from tests.fixtures import GOOD

def test_csv_and_priority():
    rows=list(csv.DictReader(io.StringIO(export_csv(GOOD,"High").decode("utf-8-sig"))))
    assert len(rows)==2 and all(r["Priority"]=="High" for r in rows)
    assert len(case_rows(GOOD))==6

def test_csv_formula_safe():
    import copy
    bad=copy.deepcopy(GOOD)
    bad["cases"][0]["input"]="=1+1"
    assert "'=1+1" in export_csv(bad).decode("utf-8-sig")

def test_journal(svc):
    id=svc.journal.append("journal-test","chat","demo","=bad",status="ok",llm_calls=0,seconds=0.01)
    svc.rate(id,True)
    assert next(r for r in svc.history() if r["id"]==id)["helpful"]==1
    assert "'=bad" in svc.journal_csv().decode("utf-8-sig")

def test_chat_citations(svc):
    r=svc.ask("chat-test","Помилки клієнта 400 401 403 404")
    assert r["status"]=="ok" and r["sources"]
    for s in r["sources"]:
        assert s["uri"].startswith("obsidian://open?path=") and (svc.vault/s["path"]).exists()

def test_chat_no_match(svc):
    r=svc.ask("chat-other","zzqqxxyyzzzzzzzzz")
    assert r["status"]=="no_sources" and not r["sources"]

def test_context_reviewer_hitl(svc):
    session="mas-test"
    r=svc.generate(session,SAMPLES[0]["request"],revision=True)
    assert r["status"]=="approved" and r["sources"]
    nodes=[e["node"] for e in r["trace"]]
    assert nodes.index("retrieve_context@1")<nodes.index("test_author@1")
    assert r["state"]["drafts"]==3 and any("review_lead" in e["author"] for e in r["trace"])
    assert len(svc.preview(r["id"],session))==6
    with pytest.raises(ValueError): svc.save(r["id"],session,False)
    with pytest.raises(ValueError): svc.save(r["id"],"wrong-session",True)
    path,indexed=svc.save(r["id"],session,True)
    original=(svc.vault/path).read_bytes()
    assert path.startswith("Inbox/") and indexed
    with pytest.raises(FileExistsError): svc.save(r["id"],session,True)
    assert (svc.vault/path).read_bytes()==original

def test_demo_unrecognized(svc):
    with pytest.raises(ValueError): svc.generate("demo-invalid","Довільна вимога непідтримуваного функціоналу.")

def test_limit(svc):
    session="limited"
    old=svc.limit
    svc.limit=1
    try:
        svc.ask(session,"HTTP GET")
        assert svc.remaining(session)==0
        with pytest.raises(ValueError): svc.ask(session,"HTTP POST")
    finally: svc.limit=old

def test_no_cloud_key(monkeypatch,tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    with pytest.raises(ConfigurationError): build_service("cloud",tmp_path)

def test_invalid_note(svc):
    from kb.vault import VaultError
    with pytest.raises(VaultError): svc.note("../README.md")

def test_sus():
    from eval.sus import score
    assert score([5,1]*5)==100
    assert score([1,5]*5)==0
    assert score([3]*10)==50
    with pytest.raises(ValueError): score([5]*9)
