from fastapi import FastAPI
from api.routes.compile_route import router as compile_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# Allow frontend (React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # change in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(compile_router, prefix="/api")

@app.get("/")
def root():
    return {"message": "Compiler Backend Running"}