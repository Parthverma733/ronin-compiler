from dataclasses import dataclass


@dataclass(frozen=True)
class Instruction:
    op: str
    arg: object | None = None
    line: int | None = None
    column: int | None = None

    def __repr__(self):
        if self.arg is None:
            return self.op
        return f"{self.op} {self.arg}"

