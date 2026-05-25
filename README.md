# Livraria API Assincrona

API REST desenvolvida com FastAPI para gerenciar uma lista de livros em memoria, com Redis como cache para otimizar o endpoint de listagem.

## Tecnologias

- Python 3.11
- FastAPI
- Uvicorn
- Poetry
- Redis
- Docker e Docker Compose

## Variaveis de ambiente

O projeto usa o arquivo `.env` para configurar a aplicacao:

```env
DATABASE_URL=sqlite:///./data/livros.db
PORT=8000
REDIS_URL=redis://redis:6379/0
REDIS_PORT=6379
REDIS_CACHE_TTL_SECONDS=60
SECRET_KEY=change-me-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30
ALGORITHM=HS256
```

Para rodar localmente sem Docker, altere o Redis para:

```env
REDIS_URL=redis://localhost:6379/0
```

## Executando com Docker

Este e o caminho mais simples, pois sobe a API e o Redis juntos:

```bash
docker compose up --build
```

A API ficara disponivel em:

```text
http://localhost:8000
```

Documentacao interativa:

```text
http://localhost:8000/docs
```

Para parar os containers:

```bash
docker compose down
```

Para remover tambem o volume persistente do Redis:

```bash
docker compose down -v
```

## Executando localmente

Instale as dependencias com Poetry:

```bash
poetry install
```

Suba um Redis local. Se voce ja tiver Redis instalado:

```bash
redis-server
```

Ou use apenas o Redis via Docker:

```bash
docker run --name biblioteca-redis -p 6379:6379 -d redis:7-alpine
```

Configure a URL local do Redis:

```bash
REDIS_URL=redis://localhost:6379/0
```

No Windows PowerShell:

```powershell
$env:REDIS_URL="redis://localhost:6379/0"
```

Inicie a API:

```bash
poetry run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## Endpoints principais

- `GET /livros`: lista livros, usando Redis como cache.
- `GET /livros/{id}`: busca um livro por ID.
- `POST /livros`: cria um livro e invalida o cache.
- `PUT /livros/{id}`: atualiza um livro e invalida o cache.
- `DELETE /livros/{id}`: remove um livro e invalida o cache.

## Testando o cache Redis

1. Liste os livros:

```bash
curl http://localhost:8000/livros
```

Na primeira chamada, a API busca os dados da lista em memoria e salva no Redis.

2. Liste novamente:

```bash
curl http://localhost:8000/livros
```

Na segunda chamada, a API retorna os dados armazenados no Redis, enquanto o TTL estiver valido.

3. Confira a chave no Redis:

```bash
docker exec -it biblioteca-redis redis-cli get livros
```

4. Crie um novo livro para invalidar o cache:

```bash
curl -X POST http://localhost:8000/livros \
  -H "Content-Type: application/json" \
  -d '{"id":3,"titulo":"Dom Casmurro","autor":"Machado de Assis","ano":1899}'
```

Depois dessa alteracao, a chave `livros` e removida do Redis. A proxima chamada para `GET /livros` recria o cache com os dados atualizados.

## Comandos uteis

Ver logs dos containers:

```bash
docker compose logs -f
```

Ver logs apenas da API:

```bash
docker compose logs -f api
```

Ver logs apenas do Redis:

```bash
docker compose logs -f redis
```

Executar validacao simples de sintaxe:

```bash
python -m py_compile main.py
```
