"""Whole-app tests: card discovery, auth, and a streamed quote over real HTTP."""

import json

from starlette.testclient import TestClient

from app.auth import API_KEY_HEADER
from app.card import DURATION_EXTENSION_URI
from app.main import build_app
from app.settings import load_settings

CARD_PATH = "/.well-known/agent-card.json"
VERSION_HEADERS = {"A2A-Version": "1.0", "Accept": "text/event-stream"}


def stream_body(text: str, context: list[str] | None = None) -> dict:
    message: dict = {"messageId": "m1", "role": "ROLE_USER", "parts": [{"text": text}]}
    if context is not None:
        message["metadata"] = {"permittedContext": context}
    return {
        "jsonrpc": "2.0",
        "id": "1",
        "method": "SendStreamingMessage",
        "params": {"message": message},
    }


def client(**env: str) -> TestClient:
    return TestClient(
        build_app(load_settings({"A2A_ALLOW_ANONYMOUS": "1", "STEP_DELAY_SECONDS": "0", **env}))
    )


def frames(response) -> list[dict]:
    return [
        json.loads(line[len("data: ") :])
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


def test_card_names_the_supplier_and_its_skill():
    card = client().get(CARD_PATH).json()
    assert card["name"] == "Harbor Parts Supply"
    assert card["skills"][0]["id"] == "parts-quote"
    assert card["capabilities"]["streaming"] is True


def test_card_declares_a_duration_that_follows_the_step_delay():
    card = client(STEP_DELAY_SECONDS="4").get(CARD_PATH).json()
    declared = [
        e for e in card["capabilities"]["extensions"] if e["uri"] == DURATION_EXTENSION_URI
    ]
    assert declared[0]["params"]["typicalSeconds"] == 21.0


def test_rpc_requires_the_api_key():
    authed = TestClient(build_app(load_settings({"A2A_API_KEY": "k", "STEP_DELAY_SECONDS": "0"})))
    body = stream_body("controller for a 2021 cargo bike")
    assert authed.get(CARD_PATH).status_code == 200
    assert authed.post("/", json=body, headers=VERSION_HEADERS).status_code == 401
    ok = authed.post("/", json=body, headers={**VERSION_HEADERS, API_KEY_HEADER: "k"})
    assert ok.status_code == 200


def test_a_quote_streams_progress_then_the_quote_then_completes():
    out = frames(
        client().post(
            "/", json=stream_body("Motor controller for a 2021 cargo bike"), headers=VERSION_HEADERS
        )
    )
    assert "task" in out[0]["result"]
    progress = [
        f["result"]["statusUpdate"]["status"]["message"]["parts"][0]["text"]
        for f in out
        if "statusUpdate" in f["result"]
        and f["result"]["statusUpdate"]["status"].get("message")
    ]
    assert progress[:2] == ["Reading the request", "Matching the bike: 2021 cargo bike"]
    artifact = next(
        f["result"]["artifactUpdate"]["artifact"] for f in out if "artifactUpdate" in f["result"]
    )
    assert artifact["name"] == "quote.md"
    assert "HPS-MC-4820" in artifact["parts"][0]["text"]
    assert out[-1]["result"]["statusUpdate"]["status"]["state"] == "TASK_STATE_COMPLETED"


def test_disclosed_context_supplies_the_bike_details():
    out = frames(
        client().post(
            "/",
            json=stream_body("A motor controller, please.", ["It's a 2024 Driftwood Haul."]),
            headers=VERSION_HEADERS,
        )
    )
    artifact = next(
        f["result"]["artifactUpdate"]["artifact"] for f in out if "artifactUpdate" in f["result"]
    )
    assert "HPS-MC-4825" in artifact["parts"][0]["text"]
    assert "HPS-MC-4820" not in artifact["parts"][0]["text"]


def test_healthz():
    assert client().get("/healthz").json() == {"status": "ok"}
