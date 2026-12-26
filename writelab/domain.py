"""Validated writing data shared by storage, the OpenAI client and the UI."""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ROOT = Path(__file__).resolve().parent.parent
MODELS = ["gpt-5.4-mini", "gpt-6.1-terra", "gpt-6.3-astra", "gpt-5.4"]
CRITERIA = ("TA", "CC", "LX", "GR")
SECTIONS = {
    "1": ["Introduction", "Overview", "Body 1", "Body 2"],
    "2": ["Introduction", "Body 1", "Body 2", "Conclusion"],
}
INSTRUCTIONS = {
    "1": "Summarise the information by selecting and reporting the main features, and make comparisons where relevant.",
    "2": "Give reasons for your answer and include any relevant examples from your own knowledge or experience.",
}


class UserError(Exception):
    """A safe, actionable message for the user."""


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @model_validator(mode="after")
    def no_blanks(self):
        for key, value in self.__dict__.items():
            if isinstance(value, str) and not value and key != "original":
                raise ValueError("empty field")
        return self


class Series(Strict):
    name: str
    values: list[float]


class Chart(Strict):
    kind: Literal["line", "bar", "table"]
    title: str
    unit: str
    labels: list[str]
    series: list[Series]

    @model_validator(mode="after")
    def valid_chart(self):
        names = [s.name.casefold() for s in self.series]
        labels = [s.casefold() for s in self.labels]
        if not (3 <= len(labels) <= 8 and 2 <= len(names) <= 4):
            raise ValueError("invalid chart size")
        if len(set(names)) != len(names) or len(set(labels)) != len(labels):
            raise ValueError("duplicate label")
        if not all(0 < len(v) <= 28 for v in labels + names) or len(self.title) > 110 or len(self.unit) > 36:
            raise ValueError("invalid chart text")
        if self.kind == "line" and all(label.isdigit() for label in labels):
            steps = [int(b) - int(a) for a, b in zip(labels, labels[1:])]
            if min(steps) <= 0 or len(set(steps)) != 1:
                raise ValueError("time labels must increase at equal intervals")
        cap = 100 if "%" in self.unit or "percent" in self.unit.lower() else 1e9
        for series in self.series:
            if len(series.values) != len(labels):
                raise ValueError("series length mismatch")
            if any(not math.isfinite(v) or not 0 <= v <= cap or round(v, 2) != v for v in series.values):
                raise ValueError("invalid value")
        if len({v for s in self.series for v in s.values}) < 2:
            raise ValueError("constant chart")
        return self


TASK1_FORMATS = {"line": "Line Graph", "bar": "Bar Chart", "table": "Table",
                 "process": "Process Diagram", "map": "Maps"}


def _single_kind(schema):
    # Use the same enum representation as the multi-value chart kinds.
    schema["enum"] = [schema.pop("const")]


class ProcessStage(Strict):
    label: str
    detail: str
    icon: Literal["collect", "transport", "wash", "heat", "cool", "grind", "mix", "filter",
                  "dry", "store", "package", "press", "water", "sun", "grow", "inspect",
                  "factory", "recycle", "cloud", "power"]

    @model_validator(mode="after")
    def check_text(self):
        if len(self.label) > 38 or len(self.detail) > 90:
            raise ValueError("stage label or detail too long")
        return self


class ProcessDiagram(Strict):
    kind: Literal["process"] = Field(json_schema_extra=_single_kind)
    title: str
    cyclic: bool
    stages: list[ProcessStage] = Field(min_length=5, max_length=10)

    @model_validator(mode="after")
    def check_stages(self):
        if len(self.title) > 110 or len({s.label.casefold() for s in self.stages}) != len(self.stages):
            raise ValueError("invalid title or duplicate stages")
        return self


class Site(Strict):
    name: str
    symbol: Literal["houses", "apartments", "school", "shops", "factory", "park", "woods",
                    "farmland", "sports", "parking", "station", "pond", "office", "public", "vacant"]

    @field_validator("name")
    @classmethod
    def short_name(cls, value):
        if len(value) > 26 or "\n" in value:
            raise ValueError("use a short site name")
        return value


class MapPlan(Strict):
    period: str
    north_west: Site
    north: Site
    north_east: Site
    south_west: Site
    south: Site
    south_east: Site
    west_junction: Literal["north", "south", "both", "none"]
    east_junction: Literal["north", "south", "both", "none"]


class MapDiagram(Strict):
    kind: Literal["map"] = Field(json_schema_extra=_single_kind)
    title: str
    main_road: str
    southern_edge: Literal["river", "coast", "railway", "none"]
    before: MapPlan
    after: MapPlan

    @model_validator(mode="after")
    def check_plans(self):
        if len(self.title) > 110 or len(self.main_road) > 32:
            raise ValueError("map label too long")
        if (self.before.period.casefold() == self.after.period.casefold()
                or max(len(self.before.period), len(self.after.period)) > 28):
            raise ValueError("two distinct periods required")
        years = (self.before.period, self.after.period)
        if all(re.fullmatch(r"[0-9]{4}", y) for y in years) and years[0] >= years[1]:
            raise ValueError("map periods out of order")
        positions = ("north_west", "north", "north_east", "south_west", "south", "south_east")
        changes = sum(getattr(self.before, pos).name.casefold() != getattr(self.after, pos).name.casefold()
                      for pos in positions)
        if changes < 2:
            raise ValueError("not enough visible changes between maps")
        return self


class Exam(Strict):
    title: str
    task1: str
    chart: Chart | ProcessDiagram | MapDiagram
    task2: str
    essay_type: str


TASK2_FORMATS = {
    "opinion": "Opinion",
    "discussion": "Discussion",
    "advantages": "Advantages and Disadvantages",
    "outweigh": "Do the Advantages Outweigh the Disadvantages?",
    "problems": "Problems and Solutions",
    "two_part": "Two-part Question",
    "development": "Positive or Negative Development",
}


class Task2Exam(Strict):
    """A generated, timed essay prompt. There is no dummy Task 1."""
    title: str
    task2: str
    essay_type: str


class ExternalEssay(Strict):
    """A user-provided Task 2 prompt, with no generated Task 1 or chart."""
    title: str
    task2: str
    essay_type: str = "Custom essay"


class Criterion(Strict):
    band: int
    comment: str
    advice: str

    @field_validator("band")
    @classmethod
    def valid_band(cls, value):
        if not 0 <= value <= 9:
            raise ValueError("invalid band")
        return value


class Scores(Strict):
    TA: Criterion
    CC: Criterion
    LX: Criterion
    GR: Criterion


class Issue(Strict):
    label: str
    criterion: Literal["TA", "CC", "LX", "GR"]
    section: Literal["Introduction", "Overview", "Body 1", "Body 2", "Conclusion"]
    original: str
    occurrence: int
    replacement: str
    explanation: str


class Expression(Strict):
    kind: Literal["word", "phrase", "collocation"]
    phrase: str
    meaning: str
    example: str


class GrammarPoint(Strict):
    topic: str
    pattern: str
    explanation: str
    example: str


class Idea(Strict):
    label: str
    detail: str


class Paraphrase(Strict):
    sentence: str
    note: str


class Hints(Strict):
    focus: str
    ideas: list[Idea]
    paraphrases: list[Paraphrase]

    @model_validator(mode="after")
    def complete(self):
        if len(self.ideas) < 2 or not self.paraphrases:
            raise ValueError("incomplete hints")
        return self


class PracticeSet(Strict):
    """One API response supplies both questions and both hidden teaching panels."""
    exam: Exam
    task1_hints: Hints
    task2_hints: Hints

    def entries(self, model, target):
        return {
            task: {"result": help_text.model_dump(), "question": "", "model": model, "target": target}
            for task, help_text in (("1", self.task1_hints), ("2", self.task2_hints))
        }


class Task2Set(Strict):
    exam: Task2Exam
    task2_hints: Hints

    def entries(self, model, target):
        return {"2": {"result": self.task2_hints.model_dump(), "question": "", "model": model, "target": target}}


def read_exam(record):
    if record["source"] == "external":
        return ExternalEssay.model_validate(record["exam"])
    schema = Exam if "task1" in record["exam"] else Task2Exam
    return schema.model_validate(record["exam"])


class Grade(Strict):
    scores: Scores
    summary: str
    issues: list[Issue]
    rewrite: list[str]
    expressions: list[Expression] = Field(min_length=5, max_length=7)
    grammar: list[GrammarPoint] = Field(min_length=2, max_length=4)

    @field_validator("rewrite")
    @classmethod
    def four_paragraphs(cls, value):
        if len(value) != 4 or not all(value):
            raise ValueError("incomplete rewrite")
        return value

    def report(self, task: str, answers: list[str]) -> dict:
        data = self.model_dump()
        data["mean"] = sum(x["band"] for x in data["scores"].values()) / 4
        data["band"] = half_band(data["mean"])
        # Locate only verified passages. Unmatched feedback remains readable
        # but can never overwrite unrelated student text.
        for issue in data["issues"]:
            section = issue["section"]
            index = SECTIONS[task].index(section) if section in SECTIONS[task] else -1
            issue["index"] = index
            issue["offset"] = None
            fragment = issue["original"]
            if index >= 0 and fragment and issue["occurrence"] > 0:
                paragraph = answers[index]
                matches = re.finditer(re.escape(fragment), paragraph)
                for n, match in enumerate(matches, 1):
                    if n == issue["occurrence"]:
                        # JS strings index UTF-16 code units.
                        issue["offset"] = len(paragraph[:match.start()].encode("utf-16-le")) // 2
                        break
        return data


def half_band(value):
    return math.floor(value * 2 + 0.5) / 2


def words(paragraphs):
    return sum(len(re.findall(r"[^\W_]+(?:['’.-][^\W_]+)*", s)) for s in paragraphs)


def preferences(model, target, allowed=MODELS):
    if model not in allowed or target not in [n / 2 for n in range(2, 19)]:
        raise UserError("Hãy chọn một model GPT trong danh sách và band từ 1.0 đến 9.0.")
    return {"model": model, "target": float(target)}


SAMPLE = Exam(
    title="Cycling or Public Transport?",
    task1="The line graph below shows the percentage of commuters who travelled to work by bicycle in three European cities between 2000 and 2020.",
    chart=Chart(
        kind="line", title="Commuters travelling by bicycle", unit="%",
        labels=["2000", "2004", "2008", "2012", "2016", "2020"],
        series=[
            Series(name="Amsterdam", values=[32, 38, 35, 44, 49, 56]),
            Series(name="Copenhagen", values=[22, 25, 32, 35, 42, 46]),
            Series(name="Berlin", values=[12, 18, 16, 22, 26, 24]),
        ],
    ),
    task2="Some people believe that cities should invest more in cycling infrastructure, while others think that improving public transport should be the priority.\n\nDiscuss both views and give your own opinion.",
    essay_type="Discussion",
)
