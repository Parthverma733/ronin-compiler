from .parser.ast_builder import ASTBuilder
from .semantic.analyzer import SemanticAnalyzer
from .ir.ir_generator import IRGenerator
from .vm.vm import VirtualMachine
from .utils.errors import CompilerError, SemanticError, RuntimeError_, SyntaxError_


def compile_code(code: str, *, debug: bool = False, run: bool = True):
    """
    Full pipeline:
      Source -> Lexer -> Parser/AST -> Semantic -> IR -> VM

    Returns a dict usable by the API layer.
    """
    try:
        parser = ASTBuilder(code)
        ast = parser.start()

        sema = SemanticAnalyzer()
        symtab = sema.analyze(ast)

        irgen = IRGenerator()
        irprog = irgen.generate(ast)

        output = []
        vm_env = {}
        if run:
            vm = VirtualMachine(irprog.instructions)
            output = vm.run()
            vm_env = vm.env

        result = {
            "ast": str(ast),
            "symbol_table": symtab.snapshot() if debug else None,
            "ir": irprog.dump() if debug else None,
            "output": output,
            "env": vm_env if debug else None,
        }
        # keep backwards compatibility key
        result["parse_tree"] = ast
        return result
    except CompilerError as e:
        # already rich-formatted
        raise
    except Exception as e:
        # normalize unexpected errors
        raise CompilerError(str(e))


def compile_file(path: str, *, debug: bool = False, run: bool = True):
    with open(path, "r", encoding="utf-8") as f:
        return compile_code(f.read(), debug=debug, run=run)