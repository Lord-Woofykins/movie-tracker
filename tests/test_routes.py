"""Tests for main.py routes, using TestClient with fake TMDb and OpenAI."""

import db


def test_home_ok(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Movie Tracker" in response.text


def test_search_blank_shows_form(client):
    response = client.get("/search")
    assert response.status_code == 200
    assert 'name="q"' in response.text


def test_search_renders_posters_from_fake(client):
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "Alien" in response.text
    assert "https://image.tmdb.org/t/p/w342/alien.jpg" in response.text

def test_search_tmdb_error_is_shown_not_500(client, monkeypatch):
    monkeypatch.setenv("TMDB_API_KEY", "bad-key")
    response = client.get("/search?q=alien")
    assert response.status_code == 200
    assert "rejected the API key" in response.text

def test_movie_detail(client):
    response = client.get("/movie/348")
    assert response.status_code == 200
    assert "Horror" in response.text

def test_unknown_movie_404(client):
    response = client.get("/movie/999999")
    assert response.status_code == 404
    assert "not found" in response.text.lower()

def test_unknown_url_404_page(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "Page not found" in response.text


def test_save_redirects_and_stores(client):
    response = client.post("/movies/348/save", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/my-movies"
    assert db.get_saved_movie(348)["title"] == "Alien"