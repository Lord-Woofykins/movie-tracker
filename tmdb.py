"""
tmdb.py: a small helper for The Movie Database (TMDb) API.

Every function here returns plain Python dicts and lists so the rest of
the app never has to know what TMDb's JSON looks like. If TMDb cannot be
reached, or the key is wrong, we raise TmdbError with a message that can
be shown to the user.
"""

import os

import truststore

truststore.inject_into_ssl()

import requests

BASE = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/"


class TmdbError(Exception):
    """Raised when a TMDb request fails. `status` is the HTTP code, if any."""

    def __init__(self, message, status=None):
        """Keep the HTTP status so main.py can tell 'not found' from 'bad key'."""
        super().__init__(message)
        self.status = status


def _get(path, **params):
    """Send one GET request to TMDb and return the parsed JSON.

    The API key is read from the environment each time so tests can swap
    it, and so the key never lives in the source code.
    """
    key = os.environ.get("TMDB_API_KEY")
    if not key:
        raise TmdbError("TMDB_API_KEY is not set. Copy .env.example to .env and add your key.")
    params["api_key"] = key
    try:
        response = requests.get(BASE + path, params=params, timeout=10)
    except requests.RequestException as exc:
        # Wrap the low-level error so callers only ever catch TmdbError.
        raise TmdbError("Could not reach TMDb. Check your internet connection.") from exc
    if response.status_code == 401:
        raise TmdbError("TMDb rejected the API key. Check TMDB_API_KEY in your .env file.", 401)
    if response.status_code == 404:
        raise TmdbError("TMDb could not find that movie.", 404)
    if response.status_code != 200:
        raise TmdbError(f"TMDb returned an unexpected status ({response.status_code}).",
                        response.status_code)
    return response.json()


def poster_url(path, size="w342"):
    """Turn a TMDb poster path like /abc.jpg into a full image URL.

    Returns None when the movie has no poster, so templates can show a
    placeholder instead of a broken image.
    """
    if not path:
        return None
    return IMG + size + path


def _year(release_date):
    """Pull the year out of a TMDb date string ("2024-05-01" -> "2024")."""
    if not release_date:
        return ""
    return release_date[:4]


def search_movies(query: str) -> list[dict]:
    """Search TMDb by title and return a list of movie dicts.

    Each dict must have exactly these keys:
        tmdb_id     int, TMDb's id (item["id"])
        title       str
        year        str, first four characters of release_date, or ""
        overview    str
        poster_url  str from poster_url(item["poster_path"]), or None

    A blank query must return [] without calling TMDb.
    Use _get("/search/movie", query=...) and read data["results"].
    """
    if not query or not query.strip():
        return []
    data = _get("/search/movie", query=query.strip())
    movies = []
    for item in data.get("results", []):
        movies.append({
            "tmdb_id": item["id"],
            "title": item.get("title", ""),
            "year": _year(item.get("release_date")),
            "overview": item.get("overview", ""),
            "poster_url": poster_url(item.get("poster_path")),
        })
    return movies


def get_movie(tmdb_id: int) -> dict:
    """Fetch one movie's details by its TMDb id.

    Returns: tmdb_id, title, year, overview, poster_url,
    genres (list of {id, name}), runtime (minutes, may be None).
    """
    item = _get(f"/movie/{tmdb_id}")
    return {
        "tmdb_id": item["id"],
        "title": item.get("title", ""),
        "year": _year(item.get("release_date")),
        "overview": item.get("overview", ""),
        "poster_url": poster_url(item.get("poster_path")),
        "genres": [{"id": g["id"], "name": g["name"]} for g in item.get("genres", [])],
        "runtime": item.get("runtime"),
    }


def get_genres() -> list[dict]:
    """Return TMDb's full genre list as [{id, name}, ...]."""
    data = _get("/genre/movie/list")
    return [{"id": g["id"], "name": g["name"]} for g in data.get("genres", [])]
