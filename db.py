"""
db.py: every SQL query in the app lives here.

main.py never writes SQL itself. It calls one of these functions and
gets back plain dicts, which keeps the routes short and makes the
queries easy to test on their own.

All queries use ? placeholders. Never build SQL with f-strings: user
input inside an f-string is how SQL injection happens.

You will add one function per query here from P5 onward.
"""

import os
import sqlite3
from pathlib import Path

# schema.sql sits next to this file, so find it relative to here rather
# than relative to wherever the app happened to be started from.
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

VALID_STATUSES = ("watchlist", "watched")

# Sort options are looked up in this dict, so the ORDER BY clause can
# only ever be one of these fixed strings (never raw user input).
SORT_OPTIONS = {
    "title": "m.title COLLATE NOCASE",
    "year": "m.year DESC, m.title",
    "rating": "r.stars DESC, m.title",
    "saved": "m.saved_at DESC",
}


def get_connection():
    """Open the SQLite database named by DATABASE_PATH (default tracker.db).

    row_factory = sqlite3.Row lets us read columns by name, and the
    foreign_keys pragma makes ON DELETE CASCADE actually work.
    """
    path = os.environ.get("DATABASE_PATH", "tracker.db")
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the tables if they do not exist yet. Safe to run every start."""
    with get_connection() as conn:
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))


def _rows(cursor):
    """Convert sqlite3.Row objects into plain dicts for templates and JSON."""
    return [dict(row) for row in cursor.fetchall()]


def save_movie(movie: dict):
    """Save a movie to the watchlist. Saving twice is harmless (OR IGNORE)."""
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO movies (tmdb_id, title, year, overview, poster_url) "
            "VALUES (?, ?, ?, ?, ?)",
            (movie["tmdb_id"], movie["title"], movie.get("year", ""),
             movie.get("overview", ""), movie.get("poster_url")),
        )


def get_saved_movies(status=None, sort="title"):
    """List saved movies with their rating (if any), filtered and sorted."""
    order_by = SORT_OPTIONS.get(sort, SORT_OPTIONS["title"])
    sql = ("SELECT m.*, r.stars, r.review FROM movies m "
           "LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id ")
    params = ()
    if status in VALID_STATUSES:
        sql += "WHERE m.status = ? "
        params = (status,)
    sql += "ORDER BY " + order_by
    with get_connection() as conn:
        return _rows(conn.execute(sql, params))


def get_saved_movie(tmdb_id):
    """Return one saved movie (with rating) as a dict, or None if not saved."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT m.*, r.stars, r.review FROM movies m "
            "LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id WHERE m.tmdb_id = ?",
            (tmdb_id,),
        ).fetchone()
        return dict(row) if row else None


def set_rating(tmdb_id, stars, review):
    """Store a 1 to 5 star rating. Raises ValueError for anything else."""
    try:
        stars = int(stars)
    except (TypeError, ValueError):
        raise ValueError("Stars must be a whole number from 1 to 5.")
    if not 1 <= stars <= 5:
        raise ValueError("Stars must be from 1 to 5.")
    with get_connection() as conn:
        # REPLACE lets a user change their mind without a second row.
        conn.execute(
            "INSERT OR REPLACE INTO ratings (tmdb_id, stars, review) VALUES (?, ?, ?)",
            (tmdb_id, stars, (review or "").strip()),
        )


def delete_movie(tmdb_id):
    """Remove a movie. Its rating goes too (ON DELETE CASCADE)."""
    with get_connection() as conn:
        conn.execute("DELETE FROM movies WHERE tmdb_id = ?", (tmdb_id,))


def stats_summary():
    """Headline numbers: how many saved, watched, rated, and the average stars."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(m.tmdb_id) AS count, "
            "SUM(CASE WHEN m.status = 'watched' THEN 1 ELSE 0 END) AS watched, "
            "COUNT(r.stars) AS rated, ROUND(AVG(r.stars), 1) AS average "
            "FROM movies m LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id"
        ).fetchone()
        return dict(row)


def stats_by_year():
    """How many movies were saved from each release year."""
    with get_connection() as conn:
        return _rows(conn.execute(
            "SELECT m.year, COUNT(*) AS count, ROUND(AVG(r.stars), 1) AS average "
            "FROM movies m LEFT JOIN ratings r ON r.tmdb_id = m.tmdb_id "
            "GROUP BY m.year ORDER BY m.year DESC"
        ))


def top_rated(limit=5):
    """The highest rated movies, best first."""
    with get_connection() as conn:
        return _rows(conn.execute(
            "SELECT m.tmdb_id, m.title, m.year, m.poster_url, r.stars, r.review "
            "FROM movies m JOIN ratings r ON r.tmdb_id = m.tmdb_id "
            "ORDER BY r.stars DESC, r.rated_at DESC LIMIT ?",
            (limit,),
        ))


def set_status(tmdb_id, status):
    """Mark a movie as 'watchlist' or 'watched'. Raises ValueError otherwise."""
    if status not in VALID_STATUSES:
        raise ValueError("Status must be 'watchlist' or 'watched'.")
    with get_connection() as conn:
        conn.execute("UPDATE movies SET status = ? WHERE tmdb_id = ?", (status, tmdb_id))


def save_genres(tmdb_id, genres):
    """Record the genres for a movie. genres is a list of {id, name}."""
    with get_connection() as conn:
        for genre in genres:
            conn.execute("INSERT OR IGNORE INTO genres (id, name) VALUES (?, ?)",
                         (genre["id"], genre["name"]))
            conn.execute("INSERT OR IGNORE INTO movie_genres (tmdb_id, genre_id) "
                         "VALUES (?, ?)", (tmdb_id, genre["id"]))


def stats_by_genre():
    """Count of saved movies per genre. Joins three tables."""
    with get_connection() as conn:
        return _rows(conn.execute(
            "SELECT g.name, COUNT(*) AS count FROM genres g "
            "JOIN movie_genres mg ON mg.genre_id = g.id "
            "JOIN movies m ON m.tmdb_id = mg.tmdb_id "
            "GROUP BY g.name ORDER BY count DESC, g.name"
        ))


def get_rated_movies():
    """Movies that have a rating: the input for the recommender."""
    with get_connection() as conn:
        return _rows(conn.execute(
            "SELECT m.title, m.year, r.stars, r.review FROM movies m "
            "JOIN ratings r ON r.tmdb_id = m.tmdb_id ORDER BY r.stars DESC"
        ))


def cache_recommendations(rows):
    """Replace the stored recommendations with a fresh set.

    Each row is a dict with title, reason, tmdb_id, poster_url. We keep a
    copy so the Recommend page loads instantly and does not cost an
    OpenAI call every visit.
    """
    with get_connection() as conn:
        conn.execute("DELETE FROM recommendations")
        conn.executemany(
            "INSERT INTO recommendations (title, reason, tmdb_id, poster_url) "
            "VALUES (?, ?, ?, ?)",
            [(r["title"], r.get("reason", ""), r.get("tmdb_id"), r.get("poster_url"))
             for r in rows],
        )


def get_cached_recommendations():
    """Return the last saved recommendations (may be an empty list)."""
    with get_connection() as conn:
        return _rows(conn.execute("SELECT * FROM recommendations ORDER BY id"))
