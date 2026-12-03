from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Commit = Annotated[str, StringConstraints(pattern=r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$")]
Part = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]{1,100}$")]
Identity = Annotated[str, StringConstraints(min_length=1, max_length=200, pattern=r"^[!-~]+$")]
Node = Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class Report(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    complete: Literal[True]
    collected: int = Field(ge=1, le=100000)
    original_first: int | None = Field(ge=1)
    prioritized_first: int | None = Field(ge=1)


class Run(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    commit_sha: Commit
    ci_run_id: Identity
    report: Report
    outcomes: dict[Node, Literal["passed", "skipped", "failed"]] = Field(max_length=100000)

    @model_validator(mode="after")
    def consistent(self):
        r = self.report
        failed = "failed" in self.outcomes.values()
        if len(self.outcomes) != r.collected or any(
                (p is not None) != failed or (p is not None and p > r.collected)
                for p in (r.original_first, r.prioritized_first)):
            raise ValueError("outcomes and report disagree")
        return self
