"""
conftest.py: shared test fixtures.

Tests must never touch the real internet or the real database, so:
  - `client` points DATABASE_PATH at a throwaway file in a temp folder,
  - `fake_tmdb` replaces requests.get with canned JSON,
  - `fake_openai` replaces recommend._call_model with a fixed reply.
"""

import sys
from pathlib import Path

import pytest

# Let the tests import main.py, db.py etc. from the project folder.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import db  # noqa: E402  (import after the sys.path change on purpose)
import recommend  # noqa: E402
import requests  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

# ---------- Canned TMDb data ----------

SEARCH_JSON = {
    "results": [
        {"id": 348, "title": "Alien", "release_date": "1979-05-25",
         "overview": "A crew wakes up to find something on board.",
         "poster_path": "/alien.jpg"},
        {"id": 679, "title": "Aliens", "release_date": "1986-07-18",
         "overview": "Ripley goes back.", "poster_path": None},
    ]
}

MOVIE_JSON = {
    "id": 348, "title": "Alien", "release_date": "1979-05-25",
    "overview": "A crew wakes up to find something on board.",
    "poster_path": "/alien.jpg", "runtime": 117,
    "genres": [{"id": 27, "name": "Horror"}, {"id": 878, "name": "Science Fiction"}],
}

GENRES_JSON = {"genres": [{"id": 27, "name": "Horror"}, {"id": 878, "name": "Science Fiction"}]}


class FakeResponse:
    """Just enough of requests.Response for tmdb._get to work."""

    def __init__(self, status_code, data):
        self.status_code = status_code
        self._data = data

    def json(self):
        return self._data


def fake_get(url, params=None, timeout=None):
    """Stand-in for requests.get. Chooses a canned reply from the URL."""
    params = params or {}
    if params.get("api_key") == "bad-key":
        return FakeResponse(401, {"status_message": "Invalid API key"})
    if "/search/movie" in url:
        return FakeResponse(200, SEARCH_JSON)
    if "/genre/movie/list" in url:
        return FakeResponse(200, GENRES_JSON)
    if url.endswith("/movie/348"):
        return FakeResponse(200, MOVIE_JSON)
    if "/movie/" in url:
        return FakeResponse(404, {"status_message": "The resource you requested could not be found."})
    return FakeResponse(500, {})


# ---------- Fixtures ----------

@pytest.fixture
def fake_tmdb(monkeypatch):
    """Route every TMDb request to fake_get and set a dummy key."""
    monkeypatch.setenv("TMDB_API_KEY", "test-key")
    monkeypatch.setattr(requests, "get", fake_get)


FAKE_OPENAI_REPLY = """```json
[
  {"title": "Alien", "year": "1979", "reason": "A tense classic."},
  {"title": "Moon", "year": "2009", "reason": "Quiet, clever science fiction."},
  {"title": "Arrival", "year": "2016", "reason": "Thoughtful first contact."},
  {"title": "Sunshine", "year": "2007", "reason": "A doomed mission to the sun."},
  {"title": "Annihilation", "year": "2018", "reason": "Strange and beautiful."}
]
```"""


@pytest.fixture
def fake_openai(monkeypatch):
    """Replace the real OpenAI call with a canned JSON reply (in code fences)."""
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(recommend, "_call_model", lambda prompt: FAKE_OPENAI_REPLY)


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """A fresh empty database in a temp folder for each test."""
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    db.init_db()
    return tmp_path / "test.db"


@pytest.fixture
def client(temp_db, fake_tmdb, fake_openai):
    """A TestClient wired to the temp database and the fakes."""
    import main  # imported here so DATABASE_PATH is already set
    with TestClient(main.app) as test_client:
        yield test_client
