from __future__ import annotations

from ..utils.errors import SemanticError
from .symbol_table import SymbolTable
from .types import BOOL, INT, STRING, UNKNOWN, Type, is_numeric, unify_numeric


class SemanticAnalyzer:
    def __init__(self):
        self.symtab = SymbolTable()

    def analyze(self, ast):
        self._stmt(ast)
        return self.symtab

    # -------------------------
    # Statements
    # -------------------------
    def _stmt(self, node):
        if node is None:
            return

        t = node.node_type
        if t == "Program" or t == "Body":
            # Program/Body nodes hold statements in children
            self.symtab.push()
            for s in node.children:
                self._stmt(s)
            self.symtab.pop()
            return

        if t == "VarDecl":
            name = node.value
            expr = node.children[0] if node.children else None
            expr_type = self._expr(expr)
            self.symtab.declare(name, expr_type, line=node.line, column=node.column)
            return

        if t == "Assign":
            name = node.value
            sym = self.symtab.resolve(name)
            if sym is None:
                raise SemanticError(f"Undefined variable '{name}'", line=node.line, column=node.column)
            rhs_type = self._expr(node.children[0] if node.children else None)
            if sym.type != UNKNOWN and rhs_type != UNKNOWN and sym.type != rhs_type:
                raise SemanticError(
                    f"Type mismatch in assignment to '{name}': {sym.type} = {rhs_type}",
                    line=node.line,
                    column=node.column,
                )
            # allow first assignment to set unknown type
            if sym.type == UNKNOWN:
                sym.type = rhs_type
            return

        if t == "Print":
            self._expr(node.children[0] if node.children else None)
            return

        if t == "IfStmt":
            cond = node.children[0]
            then_body = node.children[1] if len(node.children) > 1 else None
            else_body = node.children[2] if len(node.children) > 2 else None
            ct = self._expr(cond)
            if ct != UNKNOWN and ct != BOOL:
                raise SemanticError("If condition must be bool", line=cond.line, column=cond.column)
            self._stmt(then_body)
            if else_body is not None:
                self._stmt(else_body)
            return

        if t == "WhileStmt":
            cond = node.children[0]
            body = node.children[1] if len(node.children) > 1 else None
            ct = self._expr(cond)
            if ct != UNKNOWN and ct != BOOL:
                raise SemanticError("While condition must be bool", line=cond.line, column=cond.column)
            self._stmt(body)
            return

        if t == "ForStmt":
            # children are subset of [init, cond, update, body]
            self.symtab.push()
            init = None
            cond = None
            update = None
            body = None

            # Best-effort decode based on node types and expected shapes
            if len(node.children) == 4:
                init, cond, update, body = node.children
            elif len(node.children) == 3:
                init, cond, body = node.children
            elif len(node.children) == 2:
                cond, body = node.children
            elif len(node.children) == 1:
                body = node.children[0]

            if init is not None:
                self._stmt(init)
            if cond is not None:
                ct = self._expr(cond)
                if ct != UNKNOWN and ct != BOOL:
                    raise SemanticError("For condition must be bool", line=cond.line, column=cond.column)
            if update is not None:
                # update can be an assignment or an expression
                if getattr(update, "node_type", None) in ["Assign", "VarDecl", "Print", "IfStmt", "WhileStmt", "ForStmt", "Body", "Program"]:
                    self._stmt(update)
                else:
                    self._expr(update)
            if body is not None:
                self._stmt(body)
            self.symtab.pop()
            return

        raise SemanticError(f"Unknown AST statement node '{t}'", line=node.line, column=node.column)

    # -------------------------
    # Expressions
    # -------------------------
    def _expr(self, node) -> Type:
        if node is None:
            return UNKNOWN

        t = node.node_type
        if t == "Number":
            return INT
        if t == "String":
            return STRING
        if t == "Bool":
            return BOOL
        if t == "Identifier":
            sym = self.symtab.resolve(node.value)
            if sym is None:
                raise SemanticError(f"Undefined variable '{node.value}'", line=node.line, column=node.column)
            return sym.type
        if t == "UnaryOp":
            op = node.value
            rt = self._expr(node.children[0] if node.children else None)
            if op == "!":
                if rt != UNKNOWN and rt != BOOL:
                    raise SemanticError("Operator '!' expects bool", line=node.line, column=node.column)
                return BOOL
            if op == "-":
                if rt != UNKNOWN and not is_numeric(rt):
                    raise SemanticError("Unary '-' expects numeric", line=node.line, column=node.column)
                return rt
            return UNKNOWN
        if t == "BinaryOp":
            op = node.value
            lt = self._expr(node.children[0])
            rt = self._expr(node.children[1])

            if op in ["+", "-", "*", "/", "%"]:
                if (lt != UNKNOWN and not is_numeric(lt)) or (rt != UNKNOWN and not is_numeric(rt)):
                    raise SemanticError(f"Operator '{op}' expects numeric operands", line=node.line, column=node.column)
                return unify_numeric(lt, rt)

            if op in ["<", ">", "<=", ">=", "==", "!=", "<>"]:
                # allow comparing numerics or same-type equality
                if op in ["<", ">", "<=", ">="]:
                    if (lt != UNKNOWN and not is_numeric(lt)) or (rt != UNKNOWN and not is_numeric(rt)):
                        raise SemanticError(f"Operator '{op}' expects numeric operands", line=node.line, column=node.column)
                else:
                    if lt != UNKNOWN and rt != UNKNOWN and lt != rt:
                        raise SemanticError(
                            f"Cannot compare {lt} with {rt} using '{op}'",
                            line=node.line,
                            column=node.column,
                        )
                return BOOL

            if op in ["&&", "||"]:
                if (lt != UNKNOWN and lt != BOOL) or (rt != UNKNOWN and rt != BOOL):
                    raise SemanticError(f"Operator '{op}' expects bool operands", line=node.line, column=node.column)
                return BOOL

            raise SemanticError(f"Unknown binary operator '{op}'", line=node.line, column=node.column)

        raise SemanticError(f"Unknown AST expression node '{t}'", line=node.line, column=node.column)

