"""Tests for tmdb.py. requests.get is always faked (see conftest.py).

The two search tests are skipped until you finish P2. Remove the
@pytest.mark.skip lines once search_movies is written and they should pass.
"""

import pytest

import tmdb


@pytest.mark.skip(reason="complete P2 first")
def test_search_parses_fake_response(fake_tmdb):
    results = tmdb.search_movies("alien")
    assert len(results) == 2
    first = results[0]
    assert first["tmdb_id"] == 348
    assert first["title"] == "Alien"
    assert first["year"] == "1979"
    assert first["poster_url"] == "https://image.tmdb.org/t/p/w342/alien.jpg"
    assert set(first) == {"tmdb_id", "title", "year", "overview", "poster_url"}
    # Second result has no poster, so poster_url must be None not a broken link.
    assert results[1]["poster_url"] is None


@pytest.mark.skip(reason="complete P2 first")
def test_empty_query_returns_empty_list(fake_tmdb):
    assert tmdb.search_movies("") == []
    assert tmdb.search_movies("   ") == []


def test_bad_key_raises_tmdb_error(fake_tmdb, monkeypatch):
    monkeypatch.setenv("TMDB_API_KEY", "bad-key")
    with pytest.raises(tmdb.TmdbError) as excinfo:
        tmdb.get_genres()
    assert "key" in str(excinfo.value).lower()


def test_missing_key_raises_tmdb_error(fake_tmdb, monkeypatch):
    monkeypatch.delenv("TMDB_API_KEY")
    with pytest.raises(tmdb.TmdbError):
        tmdb.get_genres()


def test_get_movie_shape(fake_tmdb):
    movie = tmdb.get_movie(348)
    assert movie["title"] == "Alien"
    assert movie["runtime"] == 117
    assert movie["genres"][0] == {"id": 27, "name": "Horror"}


def test_poster_url():
    assert tmdb.poster_url(None) is None
    assert tmdb.poster_url("/x.jpg", "w500") == "https://image.tmdb.org/t/p/w500/x.jpg"
