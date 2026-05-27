from ..lexer.lexer import Lexer
from .ast_nodes import ASTNode


class ASTBuilder:

    def __init__(self, code):

        self.lexer = Lexer(code)
        self.currentToken = self.lexer.next_token()

    def match(self, expected):

        if (
            self.currentToken.type == "keyword"
            and self.currentToken.value == expected
        ):
            self.currentToken = self.lexer.next_token()

        elif (
            self.currentToken.type == "symbol"
            and self.currentToken.value == expected
        ):
            self.currentToken = self.lexer.next_token()

        elif self.currentToken.type == expected:
            self.currentToken = self.lexer.next_token()

        else:
            raise Exception(
                f"Syntax Error: expected {expected}, got {self.currentToken.value}"
            )

    # =========================
    # Expression Handling (precedence)
    #
    # expr        -> logical_or
    # logical_or  -> logical_and ( "||" logical_and )*
    # logical_and -> equality    ( "&&" equality )*
    # equality    -> compare     ( ("=="|"!="|"<>") compare )*
    # compare     -> term        ( ("<"|">"|"<="|">=") term )*
    # term        -> factor      ( ("+"|"-") factor )*
    # factor      -> unary       ( ("*"|"/"|"%") unary )*
    # unary       -> ("!"|"-") unary | primary
    # primary     -> number | string | bool | identifier | "(" expr ")"
    # =========================

    def primary(self):
        tok = self.currentToken

        if tok.type == "number":
            value = tok.value
            self.match("number")
            return ASTNode("Number", value, line=tok.line, column=tok.column)

        if tok.type == "string":
            value = tok.value
            self.match("string")
            return ASTNode("String", value, line=tok.line, column=tok.column)

        if tok.type == "keyword" and tok.value in ["true", "false"]:
            value = tok.value == "true"
            self.match(tok.value)
            return ASTNode("Bool", value, line=tok.line, column=tok.column)

        if tok.type == "IDENTIFIER":
            value = tok.value
            self.match("IDENTIFIER")
            return ASTNode("Identifier", value, line=tok.line, column=tok.column)

        if tok.type == "symbol" and tok.value == "(":
            self.match("(")
            node = self.expression()
            self.match(")")
            return node

        raise Exception(f"Invalid primary: {tok.type}:{tok.value}")

    def unary(self):
        tok = self.currentToken
        if tok.type in ["unop", "arop"] and tok.value in ["!", "-"]:
            op = tok.value
            if tok.type == "unop":
                self.match("unop")
            else:
                self.match("arop")
            right = self.unary()
            return ASTNode("UnaryOp", op, [right], line=tok.line, column=tok.column)
        return self.primary()

    def factor(self):
        node = self.unary()
        while self.currentToken.type == "arop" and self.currentToken.value in ["*", "/", "%"]:
            tok = self.currentToken
            op = tok.value
            self.match("arop")
            right = self.unary()
            node = ASTNode("BinaryOp", op, [node, right], line=tok.line, column=tok.column)
        return node

    def term(self):
        node = self.factor()
        while self.currentToken.type == "arop" and self.currentToken.value in ["+", "-"]:
            tok = self.currentToken
            op = tok.value
            self.match("arop")
            right = self.factor()
            node = ASTNode("BinaryOp", op, [node, right], line=tok.line, column=tok.column)
        return node

    def compare(self):
        node = self.term()
        while self.currentToken.type == "relop" and self.currentToken.value in ["<", ">", "<=", ">="]:
            tok = self.currentToken
            op = tok.value
            self.match("relop")
            right = self.term()
            node = ASTNode("BinaryOp", op, [node, right], line=tok.line, column=tok.column)
        return node

    def equality(self):
        node = self.compare()
        while self.currentToken.type == "relop" and self.currentToken.value in ["==", "!=", "<>"]:
            tok = self.currentToken
            op = tok.value
            self.match("relop")
            right = self.compare()
            node = ASTNode("BinaryOp", op, [node, right], line=tok.line, column=tok.column)
        return node

    def logical_and(self):
        node = self.equality()
        while self.currentToken.type == "logop" and self.currentToken.value == "&&":
            tok = self.currentToken
            self.match("logop")
            right = self.equality()
            node = ASTNode("BinaryOp", "&&", [node, right], line=tok.line, column=tok.column)
        return node

    def logical_or(self):
        node = self.logical_and()
        while self.currentToken.type == "logop" and self.currentToken.value == "||":
            tok = self.currentToken
            self.match("logop")
            right = self.logical_and()
            node = ASTNode("BinaryOp", "||", [node, right], line=tok.line, column=tok.column)
        return node

    def expression(self):
        return self.logical_or()

    def condition(self):
        # kept for backwards compatibility; now just an expression
        return self.expression()

    def var_decl(self):
        kw = self.currentToken
        if kw.type == "keyword" and kw.value in ["let", "var"]:
            self.match(kw.value)
        else:
            self.match("let")

        ident_tok = self.currentToken
        name = ident_tok.value
        self.match("IDENTIFIER")

        self.match("assig")
        expr = self.expression()

        # optional semicolon
        if self.currentToken.type == "symbol" and self.currentToken.value == ";":
            self.match(";")

        return ASTNode("VarDecl", name, [expr], line=ident_tok.line, column=ident_tok.column)

    def assignment(self):
        ident_tok = self.currentToken
        name = ident_tok.value
        self.match("IDENTIFIER")
        self.match("assig")
        expr = self.expression()
        if self.currentToken.type == "symbol" and self.currentToken.value == ";":
            self.match(";")
        return ASTNode("Assign", name, [expr], line=ident_tok.line, column=ident_tok.column)

    def print_stmt(self):
        kw = self.currentToken
        self.match("print")
        # support both: print expr;  and  print(expr);
        if self.currentToken.type == "symbol" and self.currentToken.value == "(":
            self.match("(")
            expr = self.expression()
            self.match(")")
        else:
            expr = self.expression()
        if self.currentToken.type == "symbol" and self.currentToken.value == ";":
            self.match(";")
        return ASTNode("Print", None, [expr], line=kw.line, column=kw.column)

    def if_condition(self):
        kw = self.currentToken
        self.match("if")
        cond = self.condition()

        self.match("{")
        then_body = self.body()
        self.match("}")

        else_body = None
        if self.currentToken.type == "keyword" and self.currentToken.value == "else":
            self.match("else")
            self.match("{")
            else_body = self.body()
            self.match("}")

        children = [cond, then_body] + ([else_body] if else_body is not None else [])
        return ASTNode("IfStmt", None, children, line=kw.line, column=kw.column)

    def while_loop(self):
        kw = self.currentToken
        self.match("while")
        cond = self.condition()
        self.match("{")
        body = self.body()
        self.match("}")
        return ASTNode("WhileStmt", None, [cond, body], line=kw.line, column=kw.column)

    def for_loop(self):
        kw = self.currentToken
        self.match("for")
        self.match("(")

        init = None
        if self.currentToken.type == "keyword" and self.currentToken.value in ["let", "var"]:
            init = self.var_decl()
        elif self.currentToken.type == "IDENTIFIER":
            init = self.assignment()
        elif self.currentToken.type == "symbol" and self.currentToken.value == ";":
            self.match(";")

        cond = None
        if not (self.currentToken.type == "symbol" and self.currentToken.value == ";"):
            cond = self.expression()
        self.match(";")

        update = None
        if not (self.currentToken.type == "symbol" and self.currentToken.value == ")"):
            if self.currentToken.type == "IDENTIFIER":
                update = self.assignment()
            else:
                update = self.expression()
        self.match(")")

        self.match("{")
        body = self.body()
        self.match("}")

        children = [c for c in [init, cond, update, body] if c is not None]
        return ASTNode("ForStmt", None, children, line=kw.line, column=kw.column)

    def stmt(self):

        if (
            self.currentToken.type == "keyword"
            and self.currentToken.value in ["let", "var"]
        ):
            return self.var_decl()

        elif (
            self.currentToken.type == "keyword"
            and self.currentToken.value == "if"
        ):
            return self.if_condition()

        elif (
            self.currentToken.type == "keyword"
            and self.currentToken.value == "while"
        ):
            return self.while_loop()

        elif (
            self.currentToken.type == "keyword"
            and self.currentToken.value == "for"
        ):
            return self.for_loop()

        elif (
            self.currentToken.type == "keyword"
            and self.currentToken.value == "print"
        ):
            return self.print_stmt()

        elif self.currentToken.type == "IDENTIFIER":
            return self.assignment()

        else:
            raise Exception("Unknown statement")

    def body(self):

        statements = []

        while not (
            self.currentToken.type == "symbol"
            and self.currentToken.value == "}"
        ):
            statements.append(self.stmt())

        return ASTNode("Body", None, statements)

    def stmtList(self):

        statements = []

        while self.currentToken.type != "EOF":
            statements.append(self.stmt())

        return ASTNode("Program", None, statements)

    def start(self):

        ast = self.stmtList()
        # Avoid printing by default (Windows console encoding can break on unicode).
        return ast