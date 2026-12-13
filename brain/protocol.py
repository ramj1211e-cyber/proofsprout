from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Identifier = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")]
Text = Annotated[str, Field(min_length=1, max_length=4000)]
Items = Annotated[
    list[Annotated[str, Field(min_length=1, max_length=1000)]], Field(max_length=20)
]


class Model(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_max_length=4000, str_strip_whitespace=True
    )


class Unit(Model):
    title: str = Field(min_length=1, max_length=160)
    problem: Text
    cause: Text
    solution: Text
    test: Text
    expected: Text
    source: Text
    license: Literal["Apache-2.0", "MIT", "CC0-1.0"]
    language: str = ""
    framework: str = ""
    os: str = ""
    version: str = ""
    category: str = ""
    signature: str = ""
    code: str = ""
    steps: Items = []
    dependencies: Items = []
    failures: Items = []
    side_effects: Items = []


class Submission(Model):
    unit: Unit
    digest: str = Field(pattern="^[0-9a-f]{64}$")
    consent: Literal[True]
    rights: Literal[True]


class Feedback(Model):
    language: str = Field("", max_length=60)
    framework: str = Field("", max_length=60)
    os: str = Field("", max_length=60)
    version: str = Field("", max_length=60)
    attempt: str = Field("", max_length=260)
    revision: int | None = Field(None, ge=1)
    id: Identifier
    kind: Literal["success", "failure", "outdated", "security", "verification"]
    detail: str = Field(min_length=1, max_length=2000)
    consent: Literal[True]


class Command(Model):
    action: Literal[
        "publish",
        "verify",
        "reject",
        "dispute",
        "deprecate",
        "delete",
        "resolve",
        "create_user",
        "role",
        "limit",
        "merge",
        "alternative",
        "approve",
        "revise",
    ]
    id: Identifier
    value: str = ""
    unit: Unit | None = None


class Evidence(Model):
    kind: str
    detail: str


class Link(Model):
    relation: str
    id: Identifier
    title: str


class Record(Unit):
    okp: Literal["1.0"] = "1.0"
    id: Identifier
    status: Literal[
        "UNVERIFIED",
        "TEST_VERIFIED",
        "COMMUNITY_VERIFIED",
        "MAINTAINER_VERIFIED",
        "DISPUTED",
        "DEPRECATED",
        "REJECTED",
    ]
    created_at: str
    updated_at: str
    revision: int
    successes: int
    failures_count: int
    stale: bool
    trust: int = Field(ge=0, le=100)
    history: list[int]
    related: list[Link]
    evidence: list[Evidence]
