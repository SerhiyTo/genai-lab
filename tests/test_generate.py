import base64
import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import generate

PROJECT = Path(__file__).resolve().parent.parent
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
JPG = b"\xff\xd8\xff\xe0" + b"0" * 32


class Response:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


def image_response(data, media_type=None, cost=0.05):
    item = {"b64_json": base64.b64encode(data).decode()}
    if media_type:
        item["media_type"] = media_type
    return Response(200, {"data": [item], "usage": {"cost": cost}})


class Session:
    """Answers each POST with the next queued response and remembers the request bodies."""

    def __init__(self, responses):
        self.responses, self.bodies = list(responses), []

    def post(self, url, headers, json, timeout):
        self.bodies.append(json)
        return self.responses.pop(0)


@pytest.fixture
def project(tmp_path, monkeypatch):
    (tmp_path / "prompts").mkdir()
    shutil.copy(PROJECT / "prompts" / "master.md", tmp_path / "prompts" / "master.md")
    shutil.copy(PROJECT / "concepts.json", tmp_path / "concepts.json")
    monkeypatch.setattr(generate, "ROOT", tmp_path)
    monkeypatch.setattr(generate.time, "sleep", lambda s: None)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    return tmp_path


def use_session(monkeypatch, session):
    monkeypatch.setattr(generate.requests, "Session", lambda: session)


def master():
    return json.loads((PROJECT / "prompts" / "master.md").read_text(encoding="utf-8"))


def test_ten_concepts_one_base_three_per_parameter():
    concepts = generate.load_concepts(PROJECT / "concepts.json")
    assert len(concepts) == 10
    assert [c["target"] for c in concepts].count(None) == 1
    for target in ("style", "lighting", "composition"):
        assert [c["target"] for c in concepts].count(target) == 3


def test_base_concept_is_the_master_prompt_unchanged():
    prompt = generate.build_prompt(master(), {"id": "c01_base", "target": None, "value": None})
    assert json.loads(prompt) == master()


@pytest.mark.parametrize("target", ["style", "lighting"])
def test_variation_changes_exactly_one_field(target):
    prompt = json.loads(generate.build_prompt(master(), {"id": "x", "target": target, "value": "NEW"}))
    changed = [key for key in master() if prompt[key] != master()[key]]
    assert changed == [target]
    assert prompt[target] == "NEW"


def test_composition_keeps_the_headline_space():
    prompt = json.loads(generate.build_prompt(master(), {"id": "x", "target": "composition", "value": "flat lay"}))
    assert prompt["composition"] == f"flat lay; {generate.HEADLINE_SPACE}"


def test_dry_run_writes_prompts_without_api_calls(project, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    use_session(monkeypatch, Session([]))
    assert generate.main(["--dry-run"]) == 0
    assert len(list((project / "prompts" / "automation").glob("c*.md"))) == 10
    assert not list((project / "prompts").glob("c*.md"))
    assert not (project / "outputs").exists()


def test_generates_two_images_per_model_with_judge_friendly_names(project, monkeypatch):
    session = Session([image_response(PNG, "image/png")] * 2 + [image_response(JPG, "image/jpeg")] * 2)
    use_session(monkeypatch, session)
    assert generate.main(["--only", "c05_neon"]) == 0
    folder = project / "outputs" / "c05_neon"
    assert sorted(p.name for p in folder.iterdir()) == ["gpt_1.png", "gpt_2.png", "nano_1.jpg", "nano_2.jpg"]
    assert [b["model"] for b in session.bodies] == ["openai/gpt-image-2.6-sunburst"] * 2 + ["google/gemini-nano-banana-3"] * 2
    assert all(b["n"] == 1 and b["aspect_ratio"] == "4:5" for b in session.bodies)
    assert "output_compression" not in session.bodies[0]  # OpenRouter rejects it with png
    assert json.loads(session.bodies[0]["prompt"])["lighting"] == "neon night"
    log = [json.loads(line) for line in (project / "generate_log.jsonl").read_text().splitlines()]
    assert len(log) == 4 and log[0]["concept"] == "c05_neon" and log[0]["cost_usd"] == 0.05


def test_extension_from_bytes_when_media_type_is_missing(project, monkeypatch):
    use_session(monkeypatch, Session([image_response(JPG)] * 2))
    assert generate.main(["--only", "c01_base", "--models", "nano"]) == 0
    assert (project / "outputs" / "c01_base" / "nano_1.jpg").read_bytes() == JPG


def test_existing_images_are_skipped(project, monkeypatch):
    folder = project / "outputs" / "c01_base"
    folder.mkdir(parents=True)
    (folder / "gpt_1.png").write_bytes(PNG)
    session = Session([image_response(PNG, "image/png")])
    use_session(monkeypatch, session)
    assert generate.main(["--only", "c01_base", "--models", "gpt"]) == 0
    assert len(session.bodies) == 1  # only gpt_2


def test_server_errors_are_retried(project, monkeypatch):
    session = Session([Response(503, {"error": "busy"}), image_response(PNG, "image/png")] + [image_response(PNG, "image/png")])
    use_session(monkeypatch, session)
    assert generate.main(["--only", "c01_base", "--models", "gpt"]) == 0
    assert len(session.bodies) == 3


def test_bad_request_fails_that_image_and_continues(project, monkeypatch):
    session = Session([Response(400, {"error": "bad"}), image_response(PNG, "image/png")])
    use_session(monkeypatch, session)
    assert generate.main(["--only", "c01_base", "--models", "gpt"]) == 1
    assert [p.name for p in (project / "outputs" / "c01_base").iterdir()] == ["gpt_2.png"]


def test_invalid_key_stops_the_run(project, monkeypatch):
    use_session(monkeypatch, Session([Response(401, {"error": "no key"})]))
    with pytest.raises(SystemExit):
        generate.main(["--only", "c01_base"])


def test_unknown_concept_id_stops_before_any_call(project, monkeypatch):
    use_session(monkeypatch, Session([]))
    with pytest.raises(SystemExit):
        generate.main(["--only", "c99_nope"])
