"""Tests for db.py. Every test gets its own empty database (temp_db).

More tests arrive with each phase: the booklets tell you which ones to
add (save twice does not duplicate, rating validation, and so on).
"""

import sqlite3

import pytest

import db

ALIEN = {"tmdb_id": 348, "title": "Alien", "year": "1979",
         "overview": "Something is on board.", "poster_url": None}


def test_init_db_creates_tables(temp_db):
    with db.get_connection() as conn:
        names = {row["name"] for row in
                 conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"movies", "ratings"} <= names


def test_schema_rejects_bad_stars(temp_db):
    with db.get_connection() as conn:
        conn.execute("INSERT INTO movies (tmdb_id, title) VALUES (?, ?)", (348, "Alien"))
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO ratings (tmdb_id, stars) VALUES (?, ?)", (348, 9))


def test_save_twice_does_not_duplicate(temp_db):
    db.save_movie(ALIEN)
    db.save_movie(ALIEN)
    assert len(db.get_saved_movies()) == 1


def test_rating_validation(temp_db):
    db.save_movie(ALIEN)
    for bad in (0, 6, 7, "abc", None):
        with pytest.raises(ValueError):
            db.set_rating(348, bad, "")
    db.set_rating(348, "4", "Good")
    assert db.get_saved_movie(348)["stars"] == 4


def test_stats_summary_and_top(temp_db):
    assert db.stats_summary()["count"] == 0
    db.save_movie(ALIEN)
    db.set_rating(348, 5, "")
    summary = db.stats_summary()
    assert summary["count"] == 1 and summary["average"] == 5.0
    assert db.top_rated(1)[0]["title"] == "Alien"


def test_stats_and_genres(temp_db):
    db.save_movie(ALIEN)
    db.save_movie({"tmdb_id": 679, "title": "Aliens", "year": "1986"})
    db.set_rating(348, 5, "")
    db.set_rating(679, 3, "")
    db.save_genres(348, [{"id": 27, "name": "Horror"}])
    db.save_genres(679, [{"id": 27, "name": "Horror"}, {"id": 28, "name": "Action"}])
    summary = db.stats_summary()
    assert summary["count"] == 2 and summary["average"] == 4.0
    assert db.top_rated(1)[0]["title"] == "Alien"
    assert db.stats_by_year()[0]["year"] == "1986"
    assert db.stats_by_genre()[0] == {"name": "Horror", "count": 2}


def test_status_and_delete_cascade(temp_db):
    db.save_movie(ALIEN)
    db.set_status(348, "watched")
    assert db.get_saved_movie(348)["status"] == "watched"
    with pytest.raises(ValueError):
        db.set_status(348, "maybe")
    db.set_rating(348, 5, "")
    db.delete_movie(348)
    assert db.get_saved_movie(348) is None
    with db.get_connection() as conn:
        assert conn.execute("SELECT COUNT(*) FROM ratings").fetchone()[0] == 0
