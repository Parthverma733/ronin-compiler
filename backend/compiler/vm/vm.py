from __future__ import annotations

from ..utils.errors import RuntimeError_


class VirtualMachine:
    def __init__(self, program):
        self.program = list(program)
        self.stack: list[object] = []
        self.env: dict[str, object] = {}
        self.output: list[str] = []

        self.labels: dict[str, int] = {}
        for idx, ins in enumerate(self.program):
            if ins.op == "LABEL":
                self.labels[str(ins.arg)] = idx

    def run(self):
        ip = 0
        prog = self.program

        def pop():
            if not self.stack:
                raise RuntimeError_("Stack underflow")
            return self.stack.pop()

        def binop(fn, ins):
            b = pop()
            a = pop()
            try:
                self.stack.append(fn(a, b))
            except Exception as e:
                raise RuntimeError_(str(e), line=ins.line, column=ins.column)

        while ip < len(prog):
            ins = prog[ip]
            op = ins.op

            if op == "LABEL":
                ip += 1
                continue
            if op == "HALT":
                break

            if op == "LOAD_CONST":
                self.stack.append(ins.arg)
                ip += 1
                continue

            if op == "LOAD_VAR":
                name = str(ins.arg)
                if name not in self.env:
                    raise RuntimeError_(f"Undefined variable '{name}'", line=ins.line, column=ins.column)
                self.stack.append(self.env[name])
                ip += 1
                continue

            if op == "STORE_VAR":
                name = str(ins.arg)
                val = pop()
                self.env[name] = val
                ip += 1
                continue

            if op == "POP":
                pop()
                ip += 1
                continue

            if op == "PRINT":
                val = pop()
                s = "null" if val is None else str(val)
                self.output.append(s)
                ip += 1
                continue

            # arithmetic
            if op == "ADD":
                binop(lambda a, b: a + b, ins); ip += 1; continue
            if op == "SUB":
                binop(lambda a, b: a - b, ins); ip += 1; continue
            if op == "MUL":
                binop(lambda a, b: a * b, ins); ip += 1; continue
            if op == "DIV":
                binop(lambda a, b: a // b if isinstance(a, int) and isinstance(b, int) else a / b, ins); ip += 1; continue
            if op == "MOD":
                binop(lambda a, b: a % b, ins); ip += 1; continue

            # unary
            if op == "NEG":
                a = pop()
                try:
                    self.stack.append(-a)
                except Exception as e:
                    raise RuntimeError_(str(e), line=ins.line, column=ins.column)
                ip += 1
                continue
            if op == "NOT":
                a = pop()
                self.stack.append(not bool(a))
                ip += 1
                continue

            # comparisons
            if op == "CMP_LT":
                binop(lambda a, b: a < b, ins); ip += 1; continue
            if op == "CMP_GT":
                binop(lambda a, b: a > b, ins); ip += 1; continue
            if op == "CMP_LE":
                binop(lambda a, b: a <= b, ins); ip += 1; continue
            if op == "CMP_GE":
                binop(lambda a, b: a >= b, ins); ip += 1; continue
            if op == "CMP_EQ":
                binop(lambda a, b: a == b, ins); ip += 1; continue
            if op == "CMP_NE":
                binop(lambda a, b: a != b, ins); ip += 1; continue

            # logical
            if op == "AND":
                binop(lambda a, b: bool(a) and bool(b), ins); ip += 1; continue
            if op == "OR":
                binop(lambda a, b: bool(a) or bool(b), ins); ip += 1; continue

            # control flow
            if op == "JUMP":
                label = str(ins.arg)
                if label not in self.labels:
                    raise RuntimeError_(f"Unknown label '{label}'", line=ins.line, column=ins.column)
                ip = self.labels[label] + 1
                continue

            if op == "JUMP_IF_FALSE":
                label = str(ins.arg)
                cond = pop()
                if not bool(cond):
                    if label not in self.labels:
                        raise RuntimeError_(f"Unknown label '{label}'", line=ins.line, column=ins.column)
                    ip = self.labels[label] + 1
                else:
                    ip += 1
                continue

            raise RuntimeError_(f"Unknown instruction '{op}'", line=ins.line, column=ins.column)

        return self.output

