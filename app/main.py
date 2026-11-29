from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Path, Request
from pydantic import BaseModel, Field

from app.llm import from_env
from app.rag import LLM, Index, answer

MAX_DOCUMENT_BYTES = 1_000_000

app = FastAPI(title="askdocs-rag", description="Ask questions about your documents, with cited answers.")
index = Index()
_llm = from_env()


def get_llm() -> LLM | None:
    return _llm


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=4, ge=1, le=10)


class Source(BaseModel):
    id: int
    source: str
    text: str


class Answer(BaseModel):
    answer: str
    mode: str
    sources: list[Source]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "passages": len(index.passages), "llm": _llm is not None}


@app.put("/documents/{name}")
async def put_document(name: Annotated[str, Path(pattern=r"^[\w.-]{1,100}$")], request: Request) -> dict:
    body = bytearray()
    async for part in request.stream():
        body += part
        if len(body) > MAX_DOCUMENT_BYTES:
            raise HTTPException(413, f"Document larger than {MAX_DOCUMENT_BYTES} bytes")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(400, "Document must be UTF-8 text") from None
    return {"name": name, "passages": index.add(name, text)}


@app.post("/ask")
def ask(q: Question, llm: Annotated[LLM | None, Depends(get_llm)]) -> Answer:
    try:
        text, passages = answer(index, q.question, llm, q.k)
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        raise HTTPException(502, "LLM request failed") from None
    return Answer(
        answer=text,
        mode="generative" if llm else "extractive",
        sources=[Source(id=n, source=p.source, text=p.text) for n, p in enumerate(passages, 1)],
    )
