from dataclasses import dataclass


@dataclass(frozen=True)
class Type:
    name: str

    def __str__(self):
        return self.name


INT = Type("int")
FLOAT = Type("float")
BOOL = Type("bool")
STRING = Type("string")
UNKNOWN = Type("unknown")


def is_numeric(t: Type) -> bool:
    return t in (INT, FLOAT)


def unify_numeric(a: Type, b: Type) -> Type:
    if a == UNKNOWN:
        return b
    if b == UNKNOWN:
        return a
    if a == FLOAT or b == FLOAT:
        return FLOAT
    return INT

