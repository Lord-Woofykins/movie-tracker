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


def test_rate_rejects_7(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/rate", data={"stars": "7", "review": ""})
    assert response.status_code == 400
    assert "1 to 5" in response.text


def test_rate_accepts_4(client):
    client.post("/movies/348/save")
    response = client.post("/movies/348/rate", data={"stars": "4", "review": "Tense"},
                           follow_redirects=False)
    assert response.status_code == 303
    assert db.get_saved_movie(348)["stars"] == 4


def test_delete_empties_list(client):
    client.post("/movies/348/save")
    client.post("/movies/348/delete")
    assert db.get_saved_movies() == []


def test_status_delete_and_my_movies(client):
    client.post("/movies/348/save")
    client.post("/movies/348/status", data={"status": "watched"})
    assert "watched" in client.get("/my-movies?status=watched&sort=year").text
    assert db.get_saved_movies(status="watchlist") == []
    client.post("/movies/348/delete")
    assert db.get_saved_movies() == []


def test_recommend_flow(client):
    assert client.get("/recommend").status_code == 200
    # No ratings yet: refresh should explain rather than call OpenAI.
    response = client.post("/recommend/refresh")
    assert response.status_code == 200 and "Rate a few movies" in response.text
    client.post("/movies/348/save")
    client.post("/movies/348/rate", data={"stars": "5"})
    response = client.post("/recommend/refresh", follow_redirects=False)
    assert response.status_code == 303
    page = client.get("/recommend")
    assert "Moon" in page.text and "Quiet, clever" in page.text
    assert len(db.get_cached_recommendations()) == 5


def test_rate_boundaries(client):
    client.post("/movies/348/save")
    for good in ("1", "5"):
        response = client.post("/movies/348/rate", data={"stars": good, "review": ""},
                               follow_redirects=False)
        assert response.status_code == 303
        assert db.get_saved_movie(348)["stars"] == int(good)
    for bad in ("0", "6"):
        response = client.post("/movies/348/rate", data={"stars": bad, "review": ""})
        assert response.status_code == 400
        assert "1 to 5" in response.text
    assert db.get_saved_movie(348)["stars"] == 5


def test_rate_rejects_abc_and_nothing(client):
    client.post("/movies/348/save")
    for bad in ("abc", ""):
        response = client.post("/movies/348/rate", data={"stars": bad, "review": ""})
        assert response.status_code == 400
        assert "whole number" in response.text
    assert db.get_saved_movie(348)["stars"] is None


def test_rate_unsaved_movie_saves_and_rates(client):
    response = client.post("/movies/348/rate", data={"stars": "5", "review": "Classic"},
                           follow_redirects=False)
    assert response.status_code == 303
    saved = db.get_saved_movie(348)
    assert saved is not None and saved["stars"] == 5