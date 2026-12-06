import uvicorn

def main() -> None:
    uvicorn.run(
        "test_session_fastapi.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )
