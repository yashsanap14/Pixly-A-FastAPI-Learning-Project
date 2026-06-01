# Pixly — A FastAPI Learning Project

**Pixly** is a small social-media style application I built to learn **FastAPI**, async SQLAlchemy, JWT-based authentication, and third-party media hosting. Users can register, sign in, upload images or videos, view a global feed, and delete their own posts.

The backend exposes a REST API with FastAPI; the frontend is a Streamlit app that consumes that API.

---

## What I learned building this

- Setting up a FastAPI app with async lifespan events and dependency injection
- Async SQLAlchemy 2.x with `aiosqlite` and `DeclarativeBase`
- Authentication and user management via [`fastapi-users`](https://fastapi-users.github.io/fastapi-users/) with a JWT bearer transport
- Cross-database UUID primary keys with `fastapi_users_db_sqlalchemy.generics.GUID`
- Modeling one-to-many relationships (`User` → `Post`) with foreign keys and `back_populates`
- Handling multipart file uploads (`UploadFile`, `Form`) and streaming them to a temp file before forwarding to a third-party service
- Uploading and transforming media with the [ImageKit](https://imagekit.io/) Python SDK (image/video resize, text overlays)
- Wiring a quick Streamlit UI on top of an authenticated REST API

---

## Tech stack

| Layer | Tool |
|---|---|
| Web framework | FastAPI |
| ASGI server | Uvicorn |
| ORM | SQLAlchemy 2.x (async) |
| Database | SQLite via `aiosqlite` |
| Auth | `fastapi-users` (JWT) |
| Media storage / CDN | ImageKit |
| Frontend | Streamlit |
| Package manager | [`uv`](https://docs.astral.sh/uv/) |

---

## Project structure

```
.
├── app/
│   ├── app.py        # FastAPI app, routes (/upload, /feed, /posts/{id})
│   ├── db.py         # Async engine, User & Post models, session helpers
│   ├── images.py     # ImageKit client (reads creds from .env)
│   ├── schemas.py    # Pydantic / fastapi-users schemas
│   └── users.py      # UserManager, JWT auth backend, FastAPIUsers wiring
├── frontend.py       # Streamlit client (login, upload, feed, delete)
├── main.py           # Entry point: uvicorn.run("app.app:app", ...)
├── pyproject.toml    # uv / PEP-621 dependency manifest
├── .env              # ImageKit credentials (gitignored)
└── test.db           # SQLite database (gitignored, auto-created)
```

---

## Getting started

### 1. Prerequisites

- Python 3.14+
- [`uv`](https://docs.astral.sh/uv/getting-started/installation/) installed
- A free [ImageKit](https://imagekit.io/) account for the media uploads

### 2. Clone and install

```bash
git clone <your-repo-url>
cd API_Learning_project
uv sync
```

### 3. Configure environment

Create a `.env` file in the project root:

```env
IMAGEKIT_PUBLIC_KEY=your_public_key
IMAGEKIT_PRIVATE_KEY=your_private_key
IMAGEKIT_URL_ENDPOINT=https://ik.imagekit.io/your_id
```

You can grab these from the **Developer → API Keys** section of your ImageKit dashboard.

### 4. Run the backend

```bash
uv run ./main.py
```

The API will be available at `http://localhost:8000` and the auto-generated Swagger docs at `http://localhost:8000/docs`.

### 5. Run the frontend (in a second terminal)

```bash
uv run streamlit run frontend.py
```

Streamlit will open at `http://localhost:8501`.

---

## API reference

All authenticated endpoints expect an `Authorization: Bearer <token>` header obtained from `/auth/jwt/login`.

### Authentication (provided by `fastapi-users`)

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create a new user (`{"email", "password"}`) |
| POST | `/auth/jwt/login` | Form-encoded login → returns `access_token` |
| POST | `/auth/jwt/logout` | Invalidate current token |
| POST | `/auth/forgot-password` | Request password reset token |
| POST | `/auth/reset-password` | Reset password with token |
| GET / PATCH | `/users/me` | Read or update the current user |

### Application

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/upload` | Required | Upload an image or video with optional `caption`. The file is forwarded to ImageKit and a `Post` row is saved. |
| GET | `/feed` | Required | Returns every post (newest first) with `is_owner` and the uploader's email. |
| DELETE | `/posts/{post_id}` | Required | Delete a post. Returns `403` if you are not the owner, `404` if it doesn't exist. |

---

## Data model

```
users (from fastapi-users SQLAlchemyBaseUserTableUUID)
  id (GUID, PK)
  email, hashed_password, is_active, is_superuser, is_verified

posts
  id (GUID, PK)
  user_id (GUID, FK → users.id)
  caption (Text)
  url (String)        — ImageKit URL
  file_type (String)  — "image" | "video"
  file_name (String)
  created_at (DateTime)
```

`User` has a one-to-many relationship to `Post` via `User.posts` ↔ `Post.user`.

---

## Notes / gotchas I hit while building this

- `fastapi-users`' default `__tablename__` is `"user"` (singular). I override it to `"users"` so the foreign key in `Post` (`ForeignKey("users.id")`) resolves correctly.
- The Postgres-only `sqlalchemy.dialects.postgresql.UUID` type does **not** work transparently with SQLite. Use `fastapi_users_db_sqlalchemy.generics.GUID` for both `User.id` and `Post.user_id` so the column types match across databases.
- When using `except Exception as e: ...` always re-raise `HTTPException` first, otherwise your intentional 4xx errors get swallowed and turned into 500s.
- ImageKit's `upload_file` doesn't raise on non-200 responses — you have to inspect `response_metadata.http_status_code` yourself.

---

## License

This is a personal learning project and is provided as-is. Feel free to use it as a reference.
