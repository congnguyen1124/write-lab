"""Local-only drafts and immutable grading snapshots."""
import json
import re
import sqlite3
import time
import unicodedata
from pathlib import Path

from .demo import sample_set
from .domain import MODELS, SAMPLE, Exam, UserError, half_band, words

EXAM_MS = 60 * 60 * 1000


def now_ms():
    return time.time_ns() // 1000000


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def normal(value):
    value = unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
    return "".join(ch for ch in value if not unicodedata.combining(ch))


class Store:
    def __init__(self, folder: Path):
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.folder = folder
        self.db = sqlite3.connect(folder / "writing.sqlite3")
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS prefs(name TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS tests(
            id INTEGER PRIMARY KEY, exam TEXT NOT NULL, answers TEXT NOT NULL,
            elapsed TEXT NOT NULL, current TEXT NOT NULL, updated INTEGER NOT NULL,
            source TEXT NOT NULL, topic TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS grades(
            id INTEGER PRIMARY KEY, test_id INTEGER NOT NULL REFERENCES tests(id),
            task TEXT NOT NULL, answers TEXT NOT NULL, result TEXT NOT NULL,
            target REAL NOT NULL, model TEXT NOT NULL, created INTEGER NOT NULL);
        CREATE INDEX IF NOT EXISTS by_test ON grades(test_id, id DESC);
        CREATE TABLE IF NOT EXISTS reviewed_notes(
            grade_id INTEGER NOT NULL REFERENCES grades(id) ON DELETE CASCADE,
            note_id TEXT NOT NULL, PRIMARY KEY(grade_id, note_id));
        CREATE TABLE IF NOT EXISTS exam_timers(
            test_id INTEGER PRIMARY KEY REFERENCES tests(id), deadline INTEGER NOT NULL,
            submitted_at INTEGER, snapshot TEXT);
        CREATE TABLE IF NOT EXISTS hints(
            test_id INTEGER NOT NULL REFERENCES tests(id), task TEXT NOT NULL,
            content TEXT NOT NULL, PRIMARY KEY(test_id, task));
        """)
        if not self.db.execute("SELECT 1 FROM tests LIMIT 1").fetchone():
            self.create(SAMPLE, "sample", "")
        else:
            # Upgrade existing bundled exercises locally without replacing a saved hint.
            with self.db:
                for task, entry in sample_set().entries("offline", 7.0).items():
                    self.db.execute("""INSERT OR IGNORE INTO hints(test_id, task, content)
                        SELECT id, ?, ? FROM tests WHERE source='sample'""", (task, dump(entry)))

    def pref(self, name, default=None):
        row = self.db.execute("SELECT value FROM prefs WHERE name=?", (name,)).fetchone()
        return json.loads(row[0]) if row else default

    def set_pref(self, name, value):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO prefs VALUES(?,?)", (name, dump(value)))

    def config(self):
        return self.pref("settings", {"model": MODELS[0], "target": 7.0})

    def create(self, exam: Exam, source: str, topic: str, hints=None):
        if hints is None:
            hints = sample_set().entries("offline", 7.0) if source == "sample" else {}
        with self.db:
            row = self.db.execute(
                "INSERT INTO tests(exam,answers,elapsed,current,updated,source,topic) VALUES(?,?,?,?,?,?,?)",
                (exam.model_dump_json(), dump({"1": [""] * 4, "2": [""] * 4}),
                 dump({"1": 0, "2": 0}), "1", time.time_ns() // 1000000, source, topic),
            )
            self.db.executemany("INSERT INTO hints(test_id,task,content) VALUES(?,?,?)",
                                [(row.lastrowid, t, dump(entry)) for t, entry in hints.items()])
        return self.load(row.lastrowid)

    def load(self, test_id=None):
        if test_id is None:
            test_id = self.pref("active", 1)
        row = self.db.execute("SELECT * FROM tests WHERE id=?", (test_id,)).fetchone()
        if row is None:
            raise UserError("Không tìm thấy bài luyện này.")
        item = dict(row)
        for name in ("exam", "answers", "elapsed"):
            item[name] = json.loads(item[name])
        self.set_pref("active", test_id)
        item["grades"] = {"1": [], "2": []}
        reviewed = {}
        for mark in self.db.execute("""SELECT grade_id,note_id FROM reviewed_notes
                                      JOIN grades ON grades.id=grade_id WHERE test_id=?""", (test_id,)):
            reviewed.setdefault(mark["grade_id"], []).append(mark["note_id"])
        for row in self.db.execute("SELECT * FROM grades WHERE test_id=? ORDER BY id DESC", (test_id,)):
            grade = dict(row)
            grade["reviewed"] = reviewed.get(grade["id"], [])
            for name in ("answers", "result"):
                grade[name] = json.loads(grade[name])
            item["grades"][grade["task"]].append(grade)
        item["overall"] = self.overall(item)
        item["timer"] = self.timer(test_id)
        item["hints"] = {r["task"]: json.loads(r["content"]) for r in self.db.execute(
            "SELECT task,content FROM hints WHERE test_id=?", (test_id,))}
        return item

    def mark_note(self, grade_id, note_id, checked):
        if not re.fullmatch(r"(issues|expressions|grammar)-[0-9]{1,6}", note_id) or type(checked) is not bool:
            raise UserError("Mục ghi chú không hợp lệ.")
        with self.db:
            if not self.db.execute("SELECT 1 FROM grades WHERE id=?", (grade_id,)).fetchone():
                raise UserError("Không tìm thấy lần chấm này.")
            if checked:
                self.db.execute("INSERT OR IGNORE INTO reviewed_notes VALUES(?,?)", (grade_id, note_id))
            else:
                self.db.execute("DELETE FROM reviewed_notes WHERE grade_id=? AND note_id=?", (grade_id, note_id))
        return checked

    def _freeze(self, test_id, at, early=False):
        # An inactive or closed window cannot run a callback. Materialise the
        # deadline snapshot on the first read or before any later draft change.
        self.db.execute("""
            UPDATE exam_timers SET snapshot=(SELECT answers FROM tests WHERE id=?),
                submitted_at=MIN(deadline,?)
            WHERE test_id=? AND snapshot IS NULL AND (deadline<=? OR ?)
        """, (test_id, at, test_id, at, early))

    def timer(self, test_id, action="status"):
        now = now_ms()
        with self.db:
            if action == "start":
                self.db.execute("INSERT OR IGNORE INTO exam_timers(test_id,deadline) VALUES(?,?)",
                                (test_id, now + EXAM_MS))
            self._freeze(test_id, now, action == "submit")
            row = self.db.execute("SELECT * FROM exam_timers WHERE test_id=?", (test_id,)).fetchone()
        if not row:
            return None
        return {"deadline": row["deadline"], "submitted": row["submitted_at"],
                "snapshot": json.loads(row["snapshot"]) if row["snapshot"] else None}

    def save_hints(self, test_id, task, result, question, model, target):
        entry = {"result": result.model_dump(), "question": question, "model": model, "target": target}
        with self.db:
            row = self.db.execute("SELECT content FROM hints WHERE test_id=? AND task=?",
                                  (test_id, task)).fetchone()
            if row:
                previous = json.loads(row["content"])
                entry["original"] = previous.get("original", previous)
            self.db.execute("INSERT OR REPLACE INTO hints VALUES(?,?,?)", (test_id, task, dump(entry)))
        return entry

    @staticmethod
    def overall(item):
        grades = item["grades"]
        if not all(grades.values()):
            return None
        return half_band((grades["1"][0]["result"]["mean"] + 2 * grades["2"][0]["result"]["mean"]) / 3)

    def save(self, test_id, revision, answers, elapsed, current, edited_at=None):
        if current not in ("1", "2") or set(answers) != {"1", "2"} or set(elapsed) != {"1", "2"}:
            raise UserError("Bản nháp không hợp lệ.")
        for task, sections in answers.items():
            if len(sections) != 4 or not all(isinstance(x, str) for x in sections):
                raise UserError("Cần đủ bốn ô soạn thảo.")
            if not isinstance(elapsed[task], int) or elapsed[task] < 0:
                raise UserError("Thời gian không hợp lệ.")
        with self.db:
            now = now_ms()
            # A final keystroke may still be waiting for the debounce callback.
            event_time = edited_at if isinstance(edited_at, int) and 0 <= now - edited_at <= 1500 else now
            self._freeze(test_id, event_time)
            result = self.db.execute(
                """UPDATE tests SET answers=?, elapsed=?, current=?, updated=?, revision=revision+1
                   WHERE id=? AND revision=?""",
                (dump(answers), dump(elapsed), current, time.time_ns() // 1000000, test_id, revision),
            )
            if not result.rowcount:
                raise UserError("Bài đã thay đổi ở cửa sổ khác. Sao chép nội dung mới trước khi mở lại bài.")
            if event_time != now:
                self._freeze(test_id, now)
        return revision + 1

    def add_grade(self, test_id, task, answers, result, target, model):
        with self.db:
            self.db.execute(
                "INSERT INTO grades(test_id,task,answers,result,target,model,created) VALUES(?,?,?,?,?,?,?)",
                (test_id, task, dump(answers), dump(result), target, model, time.time_ns() // 1000000),
            )
            self.db.execute("UPDATE tests SET updated=? WHERE id=?", (time.time_ns() // 1000000, test_id))
        return self.load(test_id)

    def history(self, query=""):
        search = normal(query.strip()).split()
        history = []
        for row in self.db.execute("""SELECT tests.*,deadline,submitted_at FROM tests
                LEFT JOIN exam_timers ON test_id=tests.id ORDER BY updated DESC,id DESC"""):
            exam, answers = json.loads(row["exam"]), json.loads(row["answers"])
            haystack = normal(" ".join([row["exam"], row["topic"], *answers["1"], *answers["2"]]))
            grades = {}
            for grade in self.db.execute(
                "SELECT task,answers,result FROM grades WHERE test_id=? ORDER BY id DESC", (row["id"],)
            ):
                task = grade["task"]
                if task not in grades:
                    result = json.loads(grade["result"])
                    grades[task] = {"band": result["band"], "mean": result["mean"],
                                    "changed": json.loads(grade["answers"]) != answers[task]}
                if search:
                    haystack += " " + normal(grade["answers"])
            if all(term in haystack for term in search):
                overall = None
                if len(grades) == 2:
                    overall = half_band((grades["1"]["mean"] + 2 * grades["2"]["mean"]) / 3)
                history.append({
                    "id": row["id"], "title": exam["title"], "topic": row["topic"],
                    "kind": exam["chart"]["kind"], "essay_type": exam["essay_type"],
                    "updated": row["updated"], "grades": grades, "overall": overall,
                    "deadline": row["deadline"], "submitted": row["submitted_at"],
                    "counts": {k: words(v) for k, v in answers.items()}, "source": row["source"],
                })
        return history
