from __future__ import annotations

from .instruction import Instruction


class IRProgram:
    def __init__(self):
        self.instructions: list[Instruction] = []

    def emit(self, op: str, arg=None, *, line=None, column=None):
        self.instructions.append(Instruction(op, arg, line=line, column=column))

    def extend(self, instrs: list[Instruction]):
        self.instructions.extend(instrs)

    def __iter__(self):
        return iter(self.instructions)

    def dump(self) -> str:
        out = []
        for i, ins in enumerate(self.instructions):
            out.append(f"{i:04d}  {ins!r}")
        return "\n".join(out)


class IRGenerator:
    def __init__(self):
        self.prog = IRProgram()
        self._label_counter = 0

    def new_label(self, prefix="L"):
        self._label_counter += 1
        return f"{prefix}{self._label_counter}"

    def generate(self, ast) -> IRProgram:
        self._stmt(ast)
        self.prog.emit("HALT")
        return self.prog

    # -------------------------
    # Statements
    # -------------------------
    def _stmt(self, node):
        if node is None:
            return
        t = node.node_type

        if t == "Program" or t == "Body":
            for s in node.children:
                self._stmt(s)
            return

        if t == "VarDecl":
            self._expr(node.children[0])
            self.prog.emit("STORE_VAR", node.value, line=node.line, column=node.column)
            return

        if t == "Assign":
            self._expr(node.children[0])
            self.prog.emit("STORE_VAR", node.value, line=node.line, column=node.column)
            return

        if t == "Print":
            self._expr(node.children[0])
            self.prog.emit("PRINT", line=node.line, column=node.column)
            return

        if t == "IfStmt":
            cond = node.children[0]
            then_body = node.children[1] if len(node.children) > 1 else None
            else_body = node.children[2] if len(node.children) > 2 else None

            else_label = self.new_label("ELSE")
            end_label = self.new_label("ENDIF")

            self._expr(cond)
            self.prog.emit("JUMP_IF_FALSE", else_label, line=cond.line, column=cond.column)
            self._stmt(then_body)
            self.prog.emit("JUMP", end_label)
            self.prog.emit("LABEL", else_label)
            if else_body is not None:
                self._stmt(else_body)
            self.prog.emit("LABEL", end_label)
            return

        if t == "WhileStmt":
            cond = node.children[0]
            body = node.children[1] if len(node.children) > 1 else None

            start_label = self.new_label("WHILE_START")
            end_label = self.new_label("WHILE_END")

            self.prog.emit("LABEL", start_label)
            self._expr(cond)
            self.prog.emit("JUMP_IF_FALSE", end_label, line=cond.line, column=cond.column)
            self._stmt(body)
            self.prog.emit("JUMP", start_label)
            self.prog.emit("LABEL", end_label)
            return

        if t == "ForStmt":
            # best-effort decode (same logic as semantic analyzer)
            init = None
            cond = None
            update = None
            body = None

            if len(node.children) == 4:
                init, cond, update, body = node.children
            elif len(node.children) == 3:
                init, cond, body = node.children
            elif len(node.children) == 2:
                cond, body = node.children
            elif len(node.children) == 1:
                body = node.children[0]

            start_label = self.new_label("FOR_START")
            end_label = self.new_label("FOR_END")

            if init is not None:
                self._stmt(init)

            self.prog.emit("LABEL", start_label)
            if cond is not None:
                self._expr(cond)
                self.prog.emit("JUMP_IF_FALSE", end_label, line=cond.line, column=cond.column)

            if body is not None:
                self._stmt(body)

            if update is not None:
                if getattr(update, "node_type", None) in ["Assign", "VarDecl", "Print", "IfStmt", "WhileStmt", "ForStmt", "Body", "Program"]:
                    self._stmt(update)
                else:
                    self._expr(update)
                    self.prog.emit("POP")  # discard expression value

            self.prog.emit("JUMP", start_label)
            self.prog.emit("LABEL", end_label)
            return

        raise Exception(f"IRGenerator: unknown statement node {t}")

    # -------------------------
    # Expressions
    # -------------------------
    def _expr(self, node):
        if node is None:
            self.prog.emit("LOAD_CONST", None)
            return
        t = node.node_type

        if t == "Number":
            self.prog.emit("LOAD_CONST", int(node.value), line=node.line, column=node.column)
            return
        if t == "String":
            # token includes quotes; strip a single leading/trailing quote if present
            s = node.value
            if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
                s = s[1:-1]
            self.prog.emit("LOAD_CONST", s, line=node.line, column=node.column)
            return
        if t == "Bool":
            self.prog.emit("LOAD_CONST", bool(node.value), line=node.line, column=node.column)
            return
        if t == "Identifier":
            self.prog.emit("LOAD_VAR", node.value, line=node.line, column=node.column)
            return
        if t == "UnaryOp":
            self._expr(node.children[0] if node.children else None)
            if node.value == "!":
                self.prog.emit("NOT", line=node.line, column=node.column)
            elif node.value == "-":
                self.prog.emit("NEG", line=node.line, column=node.column)
            else:
                raise Exception(f"Unknown unary op {node.value}")
            return
        if t == "BinaryOp":
            op = node.value
            self._expr(node.children[0])
            self._expr(node.children[1])

            mapping = {
                "+": "ADD",
                "-": "SUB",
                "*": "MUL",
                "/": "DIV",
                "%": "MOD",
                "<": "CMP_LT",
                ">": "CMP_GT",
                "<=": "CMP_LE",
                ">=": "CMP_GE",
                "==": "CMP_EQ",
                "!=": "CMP_NE",
                "<>": "CMP_NE",
                "&&": "AND",
                "||": "OR",
            }
            if op not in mapping:
                raise Exception(f"Unknown binary op {op}")
            self.prog.emit(mapping[op], line=node.line, column=node.column)
            return

        raise Exception(f"IRGenerator: unknown expression node {t}")

