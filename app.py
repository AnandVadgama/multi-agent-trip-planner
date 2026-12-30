"""FastAPI entrypoint for Yatra Saathi (kept at root for `uvicorn app:app`)."""

# Allow synchronous agent functions to call async MCP helpers inside FastAPI.
import nest_asyncio
import uvicorn

nest_asyncio.apply()

from tripmate.api import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
