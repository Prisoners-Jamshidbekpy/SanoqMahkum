from app.main import api

__all__ = ["api"]


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:api", host="0.0.0.0", port=8333, reload=True)
