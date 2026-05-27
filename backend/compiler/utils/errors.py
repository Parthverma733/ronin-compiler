class CompilerError(Exception):
    def __init__(self, message, line=None, column=None):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

    def format(self, prefix="Error"):
        if self.line is None:
            return f"{prefix}: {self.message}"
        if self.column is None:
            return f"{prefix}: {self.message} at line {self.line}"
        return f"{prefix}: {self.message} at line {self.line}, column {self.column}"

    def __str__(self):
        return self.format(prefix="Error")


class SyntaxError_(CompilerError):
    def __str__(self):
        return self.format(prefix="Syntax Error")


class SemanticError(CompilerError):
    def __str__(self):
        return self.format(prefix="Semantic Error")


class RuntimeError_(CompilerError):
    def __str__(self):
        return self.format(prefix="Runtime Error")

