# AST node classes for the parser


class ASTNode:
    """
    Lightweight, generic AST node used throughout the compiler pipeline.

    The project intentionally keeps a single node type (instead of many classes)
    to preserve your current architecture and make incremental extension easy.
    """

    def __init__(self, node_type, value=None, children=None, line=None, column=None):
        self.node_type = node_type
        self.value = value
        self.children = children if children else []
        self.line = line
        self.column = column

    def span(self):
        return self.line, self.column

    def __repr__(self, level=0):
        indent = "  " * level
        result = f"{indent}{self.node_type}"

        if self.value is not None:
            result += f": {self.value}"

        if self.line is not None:
            result += f"  (line {self.line}, col {self.column})"

        result += "\n"

        for child in self.children:
            if isinstance(child, ASTNode):
                result += child.__repr__(level + 1)
            else:
                result += f"{indent}  <non-ast-child>: {child}\n"

        return result