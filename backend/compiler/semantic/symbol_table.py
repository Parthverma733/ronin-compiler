from dataclasses import dataclass

from ..utils.errors import SemanticError
from .types import UNKNOWN, Type


@dataclass
class Symbol:
    name: str
    type: Type = UNKNOWN
    declared_line: int | None = None
    declared_column: int | None = None


class Scope:
    def __init__(self, parent=None):
        self.parent = parent
        self.symbols: dict[str, Symbol] = {}

    def declare(self, sym: Symbol):
        if sym.name in self.symbols:
            prev = self.symbols[sym.name]
            raise SemanticError(
                f"Duplicate declaration of '{sym.name}' (previously declared at line {prev.declared_line})",
                line=sym.declared_line,
                column=sym.declared_column,
            )
        self.symbols[sym.name] = sym

    def resolve(self, name: str) -> Symbol | None:
        scope = self
        while scope is not None:
            if name in scope.symbols:
                return scope.symbols[name]
            scope = scope.parent
        return None


class SymbolTable:
    def __init__(self):
        self.current = Scope(parent=None)

    def push(self):
        self.current = Scope(parent=self.current)

    def pop(self):
        if self.current.parent is None:
            return
        self.current = self.current.parent

    def declare(self, name: str, typ: Type, line=None, column=None):
        self.current.declare(Symbol(name=name, type=typ, declared_line=line, declared_column=column))

    def resolve(self, name: str) -> Symbol | None:
        return self.current.resolve(name)

    def snapshot(self):
        # For debugging: walk outward and collect scopes.
        scopes = []
        scope = self.current
        while scope is not None:
            scopes.append({k: str(v.type) for k, v in scope.symbols.items()})
            scope = scope.parent
        return scopes

