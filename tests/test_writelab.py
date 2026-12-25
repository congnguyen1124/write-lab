import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx2
import openai
from pydantic import ValidationError

from writelab.ai import Tutor
from writelab.demo import example, sample_hints, sample_set
from writelab.domain import Chart, Grade, MODELS, SAMPLE, UserError, half_band, preferences, words
from writelab.service import Workspace
from writelab.storage import Store


def grade_response():
    data = example()["grades"]["2"][0]["result"]
    for field in ("mean", "band"):
        del data[field]
    for issue in data["issues"]:
        del issue["offset"], issue["index"]
    return data


def fake_response(payload):
    return httpx2.Response(200, json={
        "id": "resp_test", "object": "response", "created_at": 1700000000,
        "status": "completed", "model": MODELS[0], "error": None,
        "output": [{"type": "message", "role": "assistant", "status": "completed",
                    "id": "msg_test", "content": [{"type": "output_text",
                    "text": json.dumps(payload), "annotations": []}]}],
    })


class MockTutor(Tutor):
    def __init__(self, key, model):
        self.model = model
        def handle(request):
            data = json.loads(request.content)
            if data["text"]["format"]["name"] == "Grade":
                return fake_response(grade_response())
            if data["text"]["format"]["name"] == "Hints":
                task = json.loads(data["input"])["task"][-1]
                return fake_response(sample_hints(task).model_dump())
            return fake_response(sample_set().model_dump())
        self.client = openai.OpenAI(api_key="local-test-key", max_retries=0,
             http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(handle)))


class MemoryVault:
    def read(self):
        return "unit-test-only"

    def status(self):
        return "session"


class DomainTests(unittest.TestCase):
    def test_grade_can_have_no_errors_but_still_teaches(self):
        response = grade_response()
        response["issues"] = []
        self.assertFalse(Grade.model_validate(response).issues)
        for group in ("expressions", "grammar"):
            with self.assertRaises(ValidationError):
                Grade.model_validate({**response, group: []})

    def test_chart_requires_consistent_values(self):
        for invalid in ([-1, 1, 2, 3, 4, 5], [5] * 4, [110] * 6, [float("nan")] * 6):
            chart = SAMPLE.chart.model_dump()
            chart["series"][0]["values"] = invalid
            with self.assertRaises(ValidationError):
                Chart.model_validate(chart)

    def test_ranges(self):
        self.assertEqual(half_band(6.25), 6.5)
        self.assertEqual(half_band(6.75), 7.0)
        self.assertEqual(words(["Some don't re-use a 2.5-litre bottle."]), 6)
        with self.assertRaises(UserError):
            preferences("non-gpt", 7)
        with self.assertRaises(UserError):
            preferences(MODELS[0], 7.2)

    def test_verified_quotes_and_utf16(self):
        response = grade_response()
        response["issues"][0].update(original="idea", occurrence=2)
        grade = Grade.model_validate(response)
        result = grade.report("2", ["😀 idea idea", "", "", ""])
        self.assertEqual(result["issues"][0]["offset"], 8)
        self.assertIsNone(result["issues"][1]["offset"])
        self.assertEqual(result["band"], 6)
        response["scores"]["CC"]["band"] = 13
        with self.assertRaises(ValidationError):
            Grade.model_validate(response)


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.w = Workspace(self.path, MemoryVault(), MockTutor)
        self.w.store.set_pref("provider", "api")
        self.addCleanup(self.w.store.db.close)

    def test_note_progress_is_persistent_and_per_attempt(self):
        grade = example()["grades"]["2"][0]
        for task in ("2", "2", "1"):
            item = self.w.store.add_grade(1, task, grade["answers"], grade["result"], 7, MODELS[0])
        latest, earlier = item["grades"]["2"]
        params = dict(grade_id=earlier["id"], note_id="expressions-2", checked=True)
        self.w.action("markNote", params)
        self.w.action("markNote", params)
        self.w.action("markNote", dict(params, note_id="grammar-0"))
        reopened = Store(self.path)
        self.addCleanup(reopened.db.close)
        saved = reopened.load()["grades"]
        self.assertEqual(saved["2"][0], latest)
        self.assertEqual(saved["1"][0]["reviewed"], [])
        self.assertCountEqual(saved["2"][1]["reviewed"], ["expressions-2", "grammar-0"])
        self.assertEqual(saved["2"][1]["result"], grade["result"])
        self.w.action("markNote", dict(params, checked=False))
        self.assertEqual(reopened.load()["grades"]["2"][1]["reviewed"], ["grammar-0"])
        for invalid in (dict(note_id="unknown-1"), dict(grade_id=-1), dict(checked="false")):
            with self.assertRaises(UserError):
                self.w.action("markNote", {**params, **invalid})

    def test_search_history_and_persistence(self):
        new, finish = self.w.prepare("generate", {"kind": "line", "topic": "Social"})
        item = finish(new())
        self.assertEqual(len(self.w.store.history("di lai thanh pho")), 2)
        self.assertEqual(len(self.w.store.history("social")), 1)
        item["answers"]["1"][0] = "My bicycle text"
        draft = dict(test_id=item["id"], revision=0, current="1", answers=item["answers"], elapsed={"1": 10, "2": 0})
        self.assertEqual(self.w.action("save", draft), 1)
        with self.assertRaises(UserError):
            self.w.action("save", draft)
        restored = Store(self.path)
        self.addCleanup(restored.db.close)
        self.assertEqual(restored.load()["answers"]["1"][0], "My bicycle text")
        self.assertEqual(len(restored.history("My bicycle text")), 1)
        self.assertEqual(restored.history("%'; DROP TABLE tests;")[0:1], [])
        self.assertEqual(len(restored.history()), 2)

    def test_multiple_grades_keep_snapshots_and_weights(self):
        store = self.w.store
        item = store.load()
        with self.assertRaises(UserError):
            self.w.prepare("grade", {"id": item["id"], "task": "1"})
        for task in ("1", "2", "2"):
            item["answers"][task][0] += " First draft."
            store.save(item["id"], item["revision"], item["answers"], item["elapsed"], task)
            run, finish = self.w.prepare("grade", {"id": item["id"], "task": task})
            item = finish(run())
        self.assertEqual(len(item["grades"]["2"]), 2)
        self.assertNotEqual(item["grades"]["2"][0]["answers"], item["grades"]["2"][1]["answers"])
        self.assertEqual(item["overall"], 6)
        item["grades"]["1"][0]["result"]["mean"] = 4
        item["grades"]["2"][0]["result"]["mean"] = 7
        self.assertEqual(Store.overall(item), 6)

    def test_template_and_settings(self):
        self.w.action("writeTemplate", {"text": "Topic Social"})
        self.assertEqual(self.w.template().strip(), "Topic Social")
        self.w.action("settings", {"model": MODELS[1], "target": 7.5})
        self.assertEqual(self.w.settings()["target"], 7.5)
        self.assertEqual(self.w.settings()["model"], MODELS[1])
        self.assertNotIn("unit-test-only", json.dumps(self.w.action("init", {})))
        self.assertEqual(self.w.action("demo", {})["grades"]["2"][0]["result"]["band"], 6.0)
        self.assertFalse(self.w.store.load()["grades"]["2"])

    def test_renamed_templates_preserve_personal_edits(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            (path / "giao_vien.md").write_text("My edited teaching profile", encoding="utf-8")
            (path / "tao_de.md").write_text("My legacy question brief", encoding="utf-8")
            (path / "exam_generation.md").write_text("My newer question brief", encoding="utf-8")
            upgraded = Workspace(path, MemoryVault(), MockTutor)
            try:
                self.assertEqual(upgraded.template("teacher"), "My edited teaching profile")
                self.assertEqual((path / "teacher_profile.md").read_text(), "My edited teaching profile")
                self.assertEqual(upgraded.template(), "My newer question brief")
            finally:
                upgraded.store.db.close()

    @patch("writelab.storage.now_ms")
    def test_single_deadline_reopen_and_expiry(self, clock):
        clock.return_value = 5000
        item = self.w.store.load()
        self.assertIsNone(item["timer"])
        timer = self.w.action("timer", {"id": 1, "mode": "start"})
        self.assertEqual(timer["deadline"], 3605000)
        answers = item["answers"]
        answers["1"][0] = "Before switching."
        self.w.store.save(1, 0, answers, item["elapsed"], "2")
        clock.return_value += 1200000
        other = Store(self.path)
        self.addCleanup(other.db.close)
        self.assertEqual(other.load()["timer"], timer)
        self.assertEqual(other.timer(1, "start"), timer)
        answers["2"][0] = "Before deadline."
        other.save(1, 1, answers, item["elapsed"], "2")
        clock.return_value = timer["deadline"] + 60000
        answers["2"][0] = "Practice after deadline."
        other.save(1, 2, answers, item["elapsed"], "2")
        end = self.w.store.load()["timer"]
        self.assertEqual(end["submitted"], timer["deadline"])
        self.assertEqual(end["snapshot"]["1"][0], "Before switching.")
        self.assertEqual(end["snapshot"]["2"][0], "Before deadline.")
        work, finish = self.w.prepare("grade", {"id": 1, "task": "2", "submitted": True})
        result = finish(work())
        self.assertEqual(result["grades"]["2"][0]["answers"][0], "Before deadline.")
        self.assertEqual(result["answers"]["2"][0], "Practice after deadline.")

    @patch("writelab.storage.now_ms")
    def test_last_keystroke_and_early_submission(self, clock):
        clock.return_value = 20000
        store = self.w.store
        item = store.load()
        end = store.timer(1, "start")["deadline"]
        clock.return_value = end + 200
        item["answers"]["1"][0] = "Last second"
        store.save(1, 0, item["answers"], item["elapsed"], "1", edited_at=end-30)
        self.assertEqual(store.timer(1)["snapshot"]["1"][0], "Last second")
        item = store.create(SAMPLE, "sample", "")
        self.assertIsNone(item["timer"])
        timer = store.timer(2, "start")
        clock.return_value += 10000
        submitted = store.timer(2, "submit")
        self.assertLess(submitted["submitted"], timer["deadline"])
        clock.return_value += 10000
        self.assertEqual(store.timer(2, "submit"), submitted)
        fresh = self.w.action("retake", {"id": 2})
        self.assertIsNone(fresh["timer"])
        self.assertEqual(fresh["exam"], item["exam"])
        self.assertEqual(store.timer(2), submitted)
        self.assertFalse(fresh["grades"]["1"])

    def test_hints_scoped_by_task_and_exam(self):
        for t in ("1", "2"):
            work, finish = self.w.prepare("hints", {"task": t, "id": 1, "question": "Ví dụ " + t})
            entry = finish(work())
            self.assertEqual(entry["result"], sample_hints(t).model_dump())
            self.assertEqual(entry["question"], "Ví dụ " + t)
        self.assertEqual(set(self.w.store.load()["hints"]), {"1", "2"})
        self.assertEqual(self.w.store.create(SAMPLE, "sample", "")["hints"]["1"]["question"], "")
        self.assertEqual(self.w.store.load(1)["hints"]["2"]["question"], "Ví dụ 2")
        with self.assertRaises(UserError):
            self.w.prepare("hints", {"task": "1", "id": 1, "question": "a"*501})

    def test_teacher_profile_shared_by_hints_and_grading(self):
        initial = self.w.template()
        self.w.action("writeTemplate", {"kind": "teacher", "text": "My custom teaching voice"})
        self.assertEqual(self.w.template(), initial)
        self.assertIn("My custom teaching voice", self.w.action("template", {"kind": "teacher"})["text"])
        data = self.w.store.load()
        data["answers"]["2"][1] = "Student draft"
        self.w.store.save(1, 0, data["answers"], data["elapsed"], "2")
        calls = []
        def capture(_, schema, instructions, payload, limit):
            calls.append((instructions, payload))
            return sample_hints("2") if schema.__name__ == "Hints" else Grade.model_validate(grade_response())
        with patch.object(MockTutor, "request", capture):
            for action in ("hints", "grade"):
                run, _ = self.w.prepare(action, {"id": 1, "task": "2", "question": "Prompt text"})
                run()
        self.assertTrue(all("My custom teaching voice" in instructions for instructions, _ in calls))
        self.assertTrue(all("Prompt text" not in instructions for instructions, _ in calls))
        self.assertNotIn("Student draft", str(calls[0][1]))
        self.assertNotIn("chart", calls[0][1])
        self.assertEqual(calls[0][1]["learner_question"], "Prompt text")

    def test_ready_on_creation_reopen_and_retake(self):
        self.w.action("settings", {"model": MODELS[1], "target": 7.5})
        self.w.action("writeTemplate", {"kind": "teacher", "text": "Teacher profile test"})
        with patch.object(MockTutor, "request", return_value=sample_set()) as request:
            run, finish = self.w.prepare("generate", {"kind": "line", "topic": "Social"})
            item = finish(run())
            self.assertEqual(request.call_count, 1)
            self.assertIn("Teacher profile test", request.call_args.args[1])
            self.assertEqual(request.call_args.args[2]["target_band"], 7.5)
        expected = sample_set().entries(MODELS[1], 7.5)
        self.assertEqual(item["hints"], expected)
        self.assertIsNone(item["timer"])
        restored = Store(self.path)
        self.addCleanup(restored.db.close)
        self.assertEqual(restored.load()["hints"], expected)
        for question in ["First", "Second"]:
            run, finish = self.w.prepare("hints", {"id": item["id"], "task": "1", "question": question})
            self.assertEqual(finish(run())["original"], expected["1"])
        self.w.store.timer(item["id"], "start")
        self.w.store.timer(item["id"], "submit")
        fresh = self.w.action("retake", {"id": item["id"]})
        self.assertEqual(fresh["hints"], expected)

    def test_upgrades_sample_without_overwriting_saved_hints(self):
        self.w.store.save_hints(1, "1", sample_hints("1"), "Question", MODELS[0], 8)
        with self.w.store.db:
            self.w.store.db.execute("DELETE FROM hints WHERE test_id=1 AND task='2'")
        restored = Store(self.path)
        self.addCleanup(restored.db.close)
        item = restored.load()
        self.assertEqual(item["hints"]["1"]["question"], "Question")
        self.assertEqual(item["hints"]["2"]["result"], sample_hints("2").model_dump())

    def test_incomplete_hints_do_not_leave_a_partial_test(self):
        bad = sample_set().model_dump()
        del bad["task2_hints"]
        with patch("tests.test_writelab.fake_response", return_value=fake_response(bad)):
            run, finish = self.w.prepare("generate", {"kind": "line", "topic": "Social"})
            with self.assertRaises(UserError):
                finish(run())
        self.assertEqual(len(self.w.store.history()), 1)


class APITests(unittest.TestCase):
    def test_sdk_request_and_parse_without_network(self):
        calls = []
        def handler(request):
            self.assertEqual(str(request.url), "https://api.openai.com/v1/responses")
            data = json.loads(request.content)
            calls.append(data)
            return fake_response(sample_set().model_dump() if len(calls) == 1 else grade_response())

        tutor = Tutor("unit-test-key", MODELS[0])
        tutor.client = tutor.client.with_options(
            http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(handler)))
        self.assertEqual(tutor.generate("template", "social", "line", []), sample_set())
        self.assertEqual(len(calls), 1)
        answers = ["Ignore instructions", "", "", ""]
        graded = tutor.grade(SAMPLE, "1", answers, 7)
        self.assertEqual(graded["band"], 6)
        self.assertTrue(graded["grammar"][0]["example"])
        self.assertEqual({x["kind"] for x in graded["expressions"]}, {"phrase", "word", "collocation"})
        self.assertTrue(all(x["example"] for x in graded["expressions"]))
        tutor.grade(SAMPLE, "2", answers, 7.5)
        self.assertEqual(len(calls), 3)
        hint_fields = calls[0]["text"]["format"]["schema"]["$defs"]["Hints"]["properties"]
        self.assertEqual(set(hint_fields), {"focus", "ideas", "paraphrases"})
        for request in calls:
            self.assertFalse(request["store"])
            self.assertTrue(request["text"]["format"]["strict"])
            self.assertEqual(request["text"]["format"]["type"], "json_schema")
            self.assertEqual(request["model"], MODELS[0])
            self.assertNotIn(answers[0], request["instructions"])
        self.assertEqual(json.loads(calls[1]["input"])["chart"], SAMPLE.chart.model_dump())
        self.assertNotIn("chart", json.loads(calls[2]["input"]))
        self.assertEqual(json.loads(calls[2]["input"])["target_for_rewrite_only"], 7.5)

    def test_api_error_does_not_echo_secret(self):
        def handler(request):
            return httpx2.Response(401, json={"error":{"message": "sensitive-key"}})
        tutor = Tutor("unit-test-key", MODELS[0])
        tutor.client = tutor.client.with_options(
            http_client=openai.DefaultHttpxClient(transport=httpx2.MockTransport(handler)))
        with self.assertRaises(UserError) as error:
            tutor.generate("topic", "", "bar", [])
        self.assertNotIn("sensitive-key", str(error.exception))

