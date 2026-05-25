import json
import os
from contextlib import asynccontextmanager
from typing import List, Optional
import redis.asyncio as redis
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel
from redis.exceptions import RedisError

LIVROS_CACHE_KEY = "livros"
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
REDIS_CACHE_TTL_SECONDS = int(os.getenv("REDIS_CACHE_TTL_SECONDS", "60"))


class Livro(BaseModel):
    id: int
    titulo: str
    autor: str
    ano: int


def livro_to_dict(livro: Livro) -> dict:
    if hasattr(livro, "model_dump"):
        return livro.model_dump()
    return livro.dict()


async def get_redis_client() -> redis.Redis:
    return app.state.redis


async def salvar_livros_redis(livros: List[Livro]) -> None:
    redis_client = await get_redis_client()
    payload = json.dumps([livro_to_dict(livro) for livro in livros])

    try:
        await redis_client.set(
            LIVROS_CACHE_KEY,
            payload,
            ex=REDIS_CACHE_TTL_SECONDS,
        )
    except RedisError:
        # Cache deve melhorar performance, nao impedir a API de responder.
        return


async def deletar_livros_redis(livros: Optional[List[Livro]] = None) -> None:
    redis_client = await get_redis_client()

    try:
        await redis_client.delete(LIVROS_CACHE_KEY)
    except RedisError:
        return


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis.from_url(REDIS_URL, decode_responses=True)
    yield
    await app.state.redis.aclose()


app = FastAPI(title="Livraria Assincrona", lifespan=lifespan)

# Banco de dados simulado em memoria
livros_db: List[Livro] = [
    Livro(id=1, titulo="O Hobbit", autor="J.R.R. Tolkien", ano=1937),
    Livro(id=2, titulo="1984", autor="George Orwell", ano=1949),
]


@app.get("/livros", response_model=List[Livro], status_code=status.HTTP_200_OK)
async def listar_livros():
    redis_client = await get_redis_client()

    try:
        livros_cache = await redis_client.get(LIVROS_CACHE_KEY)
        if livros_cache:
            return [Livro(**livro) for livro in json.loads(livros_cache)]
    except (RedisError, json.JSONDecodeError, TypeError):
        pass

    await salvar_livros_redis(livros_db)
    return livros_db


@app.get("/livros/{id}", response_model=Livro)
async def obter_livro(id: int):
    for livro in livros_db:
        if livro.id == id:
            return livro
    raise HTTPException(status_code=404, detail="Livro nao encontrado")


@app.post("/livros", response_model=Livro, status_code=status.HTTP_201_CREATED)
async def criar_livro(livro: Livro):
    for livro_existente in livros_db:
        if livro_existente.id == livro.id:
            raise HTTPException(status_code=400, detail="ID de livro ja cadastrado")

    livros_db.append(livro)
    await deletar_livros_redis(livros_db)
    return livro


@app.put("/livros/{id}", response_model=Livro)
async def atualizar_livro(id: int, livro_atualizado: Livro):
    for indice, livro in enumerate(livros_db):
        if livro.id == id:
            livros_db[indice] = livro_atualizado
            await deletar_livros_redis(livros_db)
            return livro_atualizado

    raise HTTPException(status_code=404, detail="Livro nao encontrado para atualizacao")


@app.delete("/livros/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def deletar_livro(id: int):
    for indice, livro in enumerate(livros_db):
        if livro.id == id:
            livros_db.pop(indice)
            await deletar_livros_redis(livros_db)
            return

    raise HTTPException(status_code=404, detail="Livro nao encontrado para exclusao")
