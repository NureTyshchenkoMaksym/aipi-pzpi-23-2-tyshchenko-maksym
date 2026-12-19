"""Offline ASGI smoke check of ADK's own Playground server, not a browser screenshot."""
import json
import os
from pathlib import Path

from fastapi.testclient import TestClient
from google.adk.cli.fast_api import get_fast_api_app

os.environ["RETRO_SCRIPTED_DEMO"] = "1"
from tests.fixtures import REQUEST


def main():
    app = get_fast_api_app(agents_dir=str(Path.cwd()), web=True, use_local_storage=False,
                           trace_to_cloud=False, otel_to_cloud=False)
    with TestClient(app) as client:
        home = client.get("/")
        listing = client.get("/list-apps")
        print("GET /:", home.status_code, "HTML:", "text/html" in home.headers["content-type"])
        print("GET /list-apps:", listing.status_code, listing.text)
        assert home.status_code == 200 and listing.status_code == 200
        assert "app" in listing.json()
        session = client.post("/apps/app/users/local-demo/sessions", json={})
        print("POST session:", session.status_code)
        session.raise_for_status()
        sid = session.json()["id"]
        result = client.post("/run", json={
            "appName": "app", "userId": "local-demo", "sessionId": sid,
            "newMessage": {"role": "user", "parts": [{"text": REQUEST}]},
        })
        print("POST /run:", result.status_code)
        result.raise_for_status()
        events = result.json()
        assert any("APPROVE" in str(e) or "approved" in str(e) for e in events)
        final = client.get(f"/apps/app/users/local-demo/sessions/{sid}")
        final.raise_for_status()
        state = final.json()["state"]
        assert state["stop_reason"] == "approved" and len(state["result"]["cases"]) == 6
        log = {"mode": "scripted-ASGI", "home": home.status_code, "apps": listing.json(),
               "run": result.status_code, "event_count": len(events), "final_state": state,
               "events": events}
        Path("evidence/playground_asgi.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Final state:", state["stop_reason"], "cases:", len(state["result"]["cases"]),
              "events:", len(events))


if __name__ == "__main__":
    main()
