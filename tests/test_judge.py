import csv
import functools
import io
import json
import sys
import time
from pathlib import Path

import anthropic
import httpx2
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import judge

USER_FIELDS = ["name", "url", "brief_fit", "param_control", "adv_suitab", "aud_appeal", "average_score"]


def message(text, stop_reason="end_turn"):
    return 200, {
        "id": "msg_1", "type": "message", "role": "assistant", "model": judge.MODEL,
        "content": [{"type": "thinking", "thinking": "", "signature": "x"}, {"type": "text", "text": text}],
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 1000, "output_tokens": 300},  # $0.004 + $0.006 = $0.01
    }


def reply(scores):
    return message(json.dumps({k: {"evidence": f"saw {k}", "score": s} for k, s in zip(judge.CRITERIA, scores)}))


def error(status):
    return status, {"type": "error", "error": {"type": "some_error", "message": "problem"}}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A throwaway project: rubric, brief, prompt, a base folder and one variation folder."""
    (tmp_path / "rubric.md").write_text("RUBRIC TEXT")
    (tmp_path / "shenanigans-brand-brief.md").write_text("BRIEF TEXT")
    (tmp_path / "prompt.md").write_text("PROMPT TEXT")
    for folder in ("base", "neon"):
        (tmp_path / "outputs" / folder).mkdir(parents=True)
        for name in ("gpt_1.png", "nano_1.png"):
            Image.new("RGB", (80, 100), "yellow").save(tmp_path / "outputs" / folder / name)
    monkeypatch.setattr(judge, "ROOT", tmp_path)
    monkeypatch.setattr(time, "sleep", lambda _: None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.chdir(tmp_path)
    return tmp_path


@pytest.fixture
def api(monkeypatch):
    """The real SDK over a fake transport. Queue of replies; repeats the last one. Records request bodies."""
    class Api:
        def __init__(self):
            self.responses, self.requests = [reply([4, 3, 5, 4])], []

        def handle(self, request):
            assert str(request.url) == "https://api.anthropic.com/v1/messages"
            assert request.headers["authorization"] == "Bearer test-key"
            self.requests.append(json.loads(request.content))
            status, body = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
            return httpx2.Response(status, json=body)

    fake = Api()
    http_client = anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(fake.handle))
    monkeypatch.delenv("ANTHROPIC_BASE_URL", raising=False)
    monkeypatch.setattr(judge.anthropic, "Anthropic", functools.partial(anthropic.Anthropic, http_client=http_client))
    return fake


def rows(project):
    with open(project / "scores.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def log(project):
    return [json.loads(line) for line in (project / "judge_log.jsonl").read_text().splitlines()]


def test_averages_three_runs_and_writes_expected_columns(project, api, capsys):
    api.responses = [reply([4, 3, 5, 4]), reply([4, 4, 5, 4]), reply([5, 4, 5, 4])]
    assert judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"]) == 0

    header = (project / "scores.csv").read_text().splitlines()[0]
    assert header.split(",") == USER_FIELDS + ["tech_quality"]
    expected = {"name": "gpt_1.png", "url": "outputs/neon/gpt_1.png", "brief_fit": 4.33,
                "param_control": 3.67, "adv_suitab": 5.0, "aud_appeal": 4.0, "average_score": 4.25}
    assert rows(project) == [{**{k: str(v) for k, v in expected.items()}, "tech_quality": ""}]
    printed = json.loads(capsys.readouterr().out.strip())
    assert printed == expected
    assert list(printed) == USER_FIELDS


def test_average_uses_unrounded_criteria():
    verdicts = [{k: {"evidence": "", "score": s} for k, s in zip(judge.CRITERIA, run)}
                for run in ([1, 1, 1, 2], [1, 1, 1, 2], [2, 2, 2, 2])]
    # 4/3, 4/3, 4/3, 2 -> exactly 1.5; from rounded values it would be 1.4975
    assert judge.aggregate(verdicts)["average_score"] == 1.5


def test_appends_then_skips_scored_images(project, api):
    judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"])
    assert len(api.requests) == 3
    judge.main(["outputs/neon", "--prompt", "prompt.md"])
    assert len(api.requests) == 6  # only nano_1 is new
    assert [r["name"] for r in rows(project)] == ["gpt_1.png", "nano_1.png"]


def test_force_rescores_but_keeps_human_score(project, api):
    judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"])
    path = project / "scores.csv"
    path.write_text(path.read_text().rstrip() + "5\n")
    api.responses = [reply([1, 1, 1, 1])]
    judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md", "--force"])
    assert len(rows(project)) == 1
    assert rows(project)[0]["tech_quality"] == "5"
    assert rows(project)[0]["average_score"] == "1.0"


def test_same_name_in_different_folders_gets_separate_rows(project, api):
    judge.main(["outputs/neon/gpt_1.png", "outputs/base/gpt_1.png", "--prompt", "prompt.md"])
    assert [r["url"] for r in rows(project)] == ["outputs/neon/gpt_1.png", "outputs/base/gpt_1.png"]


def test_request_is_blind_strict_and_text_first(project, api):
    judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"])
    body = api.requests[0]
    raw = json.dumps(body)
    assert "gpt_1" not in raw and "outputs/" not in raw
    assert body["model"] == "claude-opus-5-5"
    assert body["output_config"]["format"] == {"type": "json_schema", "schema": judge.SCHEMA}
    assert body["output_config"]["effort"] == judge.EFFORT
    content = body["messages"][-1]["content"]
    assert content[0]["type"] == "text"
    for text in ("RUBRIC TEXT", "BRIEF TEXT", "PROMPT TEXT"):
        assert text in content[0]["text"]
    assert [p["type"] for p in content].count("image") == 1


def test_baseline_is_matched_by_model(project, api):
    assert judge.main(["outputs/neon", "--prompt", "prompt.md",
                       "--baseline", "outputs/base", "--target", "lighting"]) == 0
    content = api.requests[0]["messages"][-1]["content"]
    assert [p["type"] for p in content].count("image") == 2
    assert "lighting" in content[0]["text"]
    assert [e["baseline"] for e in log(project)] == ["outputs/base/gpt_1.png", "outputs/base/nano_1.png"]


def test_missing_baseline_stops_before_any_request(project, api):
    (project / "outputs/base/nano_1.png").unlink()
    with pytest.raises(SystemExit):
        judge.main(["outputs/neon", "--prompt", "prompt.md", "--baseline", "outputs/base", "--target", "lighting"])
    assert api.requests == []


@pytest.mark.parametrize("extra", [["--baseline", "outputs/base"], ["--target", "style"]])
def test_baseline_and_target_go_together(project, api, extra):
    with pytest.raises(SystemExit):
        judge.main(["outputs/neon", "--prompt", "prompt.md", *extra])
    assert api.requests == []


def test_retries_bad_replies(project, api):
    api.responses = [error(429), message("not json"), reply([4, 4, 4, 4])]
    assert judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"]) == 0
    assert len(api.requests) == 5


def test_out_of_range_score_is_rejected(project, api):
    api.responses = [reply([9, 4, 4, 4])]
    assert judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"]) == 1
    assert not (project / "scores.csv").exists()


def test_failed_image_leaves_no_row_and_the_rest_continue(project, api):
    api.responses = [error(500)] * 3 + [reply([4, 4, 4, 4])]
    assert judge.main(["outputs/neon", "--prompt", "prompt.md"]) == 1
    assert [r["name"] for r in rows(project)] == ["nano_1.png"]


def test_refusal_is_not_retried(project, api):
    api.responses = [message("", stop_reason="refusal")]
    assert judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"]) == 1
    assert len(api.requests) == 1
    assert not (project / "scores.csv").exists()


def test_model_without_known_price_logs_no_cost(project, api):
    assert judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md", "--model", "claude-other"]) == 0
    assert log(project)[0]["cost_usd"] is None


@pytest.mark.parametrize("status", [401, 402, 403, 404])
def test_account_or_model_error_stops_immediately(project, api, status):
    api.responses = [error(status)]
    with pytest.raises(SystemExit):
        judge.main(["outputs/neon", "--prompt", "prompt.md"])
    assert len(api.requests) == 1


def test_log_keeps_evidence_and_cost(project, api):
    judge.main(["outputs/neon/gpt_1.png", "--prompt", "prompt.md"])
    entry = log(project)[0]
    assert len(entry["runs"]) == 3
    assert entry["runs"][0]["brief_fit"]["evidence"] == "saw brief_fit"
    assert entry["cost_usd"] == pytest.approx(0.03)
    assert set(entry["sha256"]) == {"rubric", "brief", "prompt"}


def test_unexpected_csv_header_is_not_overwritten(project, api):
    (project / "scores.csv").write_text("something,else\n1,2\n")
    with pytest.raises(SystemExit):
        judge.main(["outputs/neon", "--prompt", "prompt.md"])
    assert (project / "scores.csv").read_text() == "something,else\n1,2\n"
    assert api.requests == []


def test_images_are_normalised_to_one_height(tmp_path):
    import base64
    for size in ((1229, 1536), (895, 1120)):
        path = tmp_path / "x.png"
        Image.new("RGBA", size, (0, 0, 0, 0)).save(path)
        image = Image.open(io.BytesIO(base64.b64decode(judge.encode_image(path))))
        assert image.format == "JPEG"
        assert image.height == 1120
        assert image.getpixel((0, 0)) == (255, 255, 255)  # transparency becomes white, not black
