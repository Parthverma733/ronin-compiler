from fastapi import APIRouter
from pydantic import BaseModel
from compiler.compiler_driver import compile_code

router = APIRouter()

class CodeRequest(BaseModel):
    code: str
    debug: bool = False
    run: bool = True

@router.post("/compile")
def compile_endpoint(request: CodeRequest):
    try:
        result = compile_code(request.code, debug=request.debug, run=request.run)
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }