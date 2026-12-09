# Geometry Challenge Backend

This project provides a simple Django REST API that generates mock geometric challenge images and returns randomized answer options.

## Requirements
- Python 3.13+
- pip

## Install dependencies
From the backend folder, run:

```bash
pip install -r requirements.txt
```

## Configure the chatbot
Copy `.env.example` to `.env` and add your Groq API key:

```powershell
Copy-Item .env.example .env
```

Then set `GROQ_API_KEY` in `.env`. The chatbot defaults to the Groq model
`openai/gpt-oss-20b`; set `GROQ_MODEL` to another model ID if your Groq account
has access to a different model. Keep `.env` private; it is excluded by `.gitignore`.

## Configure PostgreSQL
The application and PostgreSQL run together in Docker Compose. Copy
`.env.example` to `.env` and set your Groq API key and a private PostgreSQL
password. Then build and start both services:

```powershell
docker compose up --build
```

The API will be available at `http://127.0.0.1:8000`. Compose waits for the
database to be healthy and applies Django migrations before starting the API.
For local commands outside Docker, use these database settings:

```dotenv
POSTGRES_DB=backend
POSTGRES_USER=backend
POSTGRES_PASSWORD=backend
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432
POSTGRES_CONN_MAX_AGE=60
```

Then create the schema:

```powershell
python manage.py migrate
```

To copy the existing challenges and Django sessions from `data/db.sqlite3`
into PostgreSQL:

```powershell
python manage.py migrate
python manage.py migrate_sqlite_to_postgres
```

## Run the server
```bash
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

The API will be available at:
- http://127.0.0.1:8000/api/next-challenge/

`GET /api/next-challenge/` returns a challenge with `id`, `imageUrl`, and
`options`. The correct answer is not included in this response.

Submit an answer with `POST /api/challenges/{challengeId}/answer/` and a JSON
body containing `answer`. A correct answer adds 5 points, increments the
streak, and returns the next challenge. An incorrect answer leaves the score
unchanged, resets the streak, and returns `nextChallenge: null`. The score,
streak, and active challenge are tracked in the Django session.

## Stop the server
If the server is running in a terminal, press:

```bash
Ctrl + C
```

## Restart the server
Run the start command again:
## PS C:\Users\anavi\My Code\backend> .\.venv\Scripts\python.exe .\manage.py runserver 0.0.0.0:8000
## python -m geom_challenges.services.chatbot_service
```bash
python manage.py runserver 0.0.0.0:8000
```

## Run tests
```bash
python manage.py test geom_challenges
```

## Nuevas funcionalidades añadidas
- Se agregó un endpoint de chat RAG en `api/chat/` para responder preguntas sobre los PDFs de `pdf_files/`.
- El backend usa LangChain con Groq para chat y embeddings localmente con Chroma.
- El puntaje se ajusta con reglas de juego: `-1` por solicitar pista y `+5` por respuesta correcta.
- Asegúrate de instalar las dependencias actualizadas en `requirements.txt` antes de ejecutar el servidor.

La base de datos PostgreSQL se configura con las variables `POSTGRES_*`; los
archivos multimedia se guardan en `media/`.
