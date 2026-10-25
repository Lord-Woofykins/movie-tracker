# Movie Tracker (starter)

A small web app you will build over nine weeks in Year 12 Software
Engineering. Search movies on [TMDb](https://www.themoviedb.org/), save
them to a watchlist, rate them out of five, see your stats, and ask
OpenAI for recommendations.

Built with FastAPI, Jinja2 templates, SQLite and plain CSS. No JavaScript
framework, no ORM: every SQL query is written by hand in `db.py`.

## Install

You need Python 3.11 or newer.

```
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## API keys

1. Copy `.env.example` to `.env`.
2. Get a free TMDb API key from https://www.themoviedb.org/settings/api and
   paste it after `TMDB_API_KEY=`.
3. (Later, for the Recommend page) get an OpenAI key and paste it after
   `OPENAI_API_KEY=`.
4. Check the TMDb key works:

```
python tmdb_check.py
```

You should see five movie titles. If you see an error, read it: it tells
you whether the key is missing or wrong.

`.env` is listed in `.gitignore`, so your keys never end up in git.

## Run

```
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 in your browser. The database file
`tracker.db` is created automatically the first time the server starts.

## Project structure

```
main.py          FastAPI routes only (thin). Calls the helpers below.
db.py            All SQL: get_connection(), init_db(). You add one function per query.
tmdb.py          TMDb API helper. search_movies() is yours to write in P2.
recommend.py     OpenAI helper. get_recommendations() is yours to write in P12.
schema.sql       CREATE TABLE statements. Starts with movies and ratings.
tmdb_check.py    One-off script that proves your TMDb key works.
templates/       Jinja2 HTML pages. base.html holds the nav and footer.
static/          style.css (the style guide).
tests/           pytest suite (see below).
```

## How the tests work

```
pytest
```

The tests never use the internet and never touch `tracker.db`:

- `tests/conftest.py` sets `DATABASE_PATH` to a temporary file for each test.
- `fake_tmdb` replaces `requests.get` with a function that returns canned
  JSON, so `tmdb.py` is tested exactly as it runs for real.
- `fake_openai` replaces `recommend._call_model` with a fixed reply.

Some tests start out **skipped** with a reason like "complete P2 first".
When you reach that phase, delete the `@pytest.mark.skip` line above the
test and make it pass.
