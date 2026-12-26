"""Offline bundle check, explicitly invoked by the build script."""
import json
import tempfile
from pathlib import Path

import httpx2
import openai

from .ai import Tutor
from .demo import example, sample_hints, sample_set
from .domain import MODELS, ROOT, SAMPLE
from .storage import Store


def check():
    """Confirm critical resources and the packaged SDK work without a network call."""
    import jwt
    from .plan import ChatGPT
    if "RS256" not in jwt.algorithms.get_default_algorithms():
        raise RuntimeError("Missing OpenID signature support")
    for name in ("ui/index.html", "ui/style.css", "ui/logo.svg", "ui/icons.js",
                 "ui/locale.js", "ui/vi.json", "ui/en.json", "ui/history.js", "ui/find.js", "ui/external.js",
                 "ui/app.js", "ui/browser.js", "ui/review.js", "ui/dialogs.js", "ui/chart.js", "ui/diagrams.js",
                 "ui/hints.js", "ui/exam.js", "ui/notes.js", "ui/connection.js", "ui/router.js", "prompts/exam_generation.md", "prompts/grading.md",
                 "prompts/teacher_profile.md", "prompts/writing_hints.md"):
        if not (ROOT / name).is_file():
            raise RuntimeError(f"Missing {name}")
    with tempfile.TemporaryDirectory() as folder:
        store = Store(Path(folder))
        session = ChatGPT(Path(folder))
        if not session.host().startswith("urn:uuid:") or session.profiles():
            raise RuntimeError("ChatGPT local storage test failed")
        session.http.close()
        if store.load()["exam"]["title"] != SAMPLE.title:
            raise RuntimeError("Storage check failed")
        store.db.close()

    def respond(request):
        data = json.loads(request.content)
        if data["text"]["format"]["name"] == "PracticeSet":
            sample = sample_set().model_dump_json()
        elif data["text"]["format"]["name"] == "Hints":
            sample = sample_hints("1").model_dump_json()
        else:
            grade = example()["grades"]["2"][0]["result"]
            del grade["mean"], grade["band"]
            for issue in grade["issues"]:
                del issue["offset"], issue["index"]
            sample = json.dumps(grade)
        return httpx2.Response(200, json={
            "id": "resp_local", "object": "response", "created_at": 1700000000,
            "status": "completed", "model": MODELS[0], "error": None,
            "output": [{"type": "message", "role": "assistant", "status": "completed",
                        "id": "msg_local", "content": [{"type": "output_text",
                        "text": sample, "annotations": []}]}],
        })

    tutor = Tutor("local-check", MODELS[0])
    tutor.client = tutor.client.with_options(
        http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(respond)))
    bundle = tutor.generate("Local check", "", "line", [])
    if bundle != sample_set():
        raise RuntimeError("Expected both sets of hints with the exam")
    exam = bundle.exam
    hints = tutor.hints(exam, "1", "Help with the overview", 7.0)
    report = tutor.grade(exam, "2", example()["grades"]["2"][0]["answers"], 7.0)
    if not report["grammar"] or not any(e["kind"] == "collocation" for e in report["expressions"]):
        raise RuntimeError("Study notes missing from grade")
    if report["band"] != 6 or exam != SAMPLE or not report["expressions"] or hints != sample_hints("1"):
        raise RuntimeError("API parsing check failed")
    print("WriteLab offline check passed.", flush=True)
