-- schema.sql: the tables behind Movie Tracker.
-- db.init_db() runs this file at start-up. IF NOT EXISTS means it is
-- safe to run every time without wiping data.
--
-- P5: check these two tables against the data dictionary, then add
-- genres, movie_genres and recommendations in later phases.

-- One row per saved movie. tmdb_id comes from TMDb, so it is already
-- unique and makes a natural primary key.
CREATE TABLE IF NOT EXISTS movies (
    tmdb_id    INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    year       TEXT,
    overview   TEXT,
    poster_url TEXT,
    status     TEXT NOT NULL DEFAULT 'watchlist',
    saved_at   TEXT DEFAULT CURRENT_TIMESTAMP
);

-- One rating per movie. The CHECK keeps bad data out even if the
-- Python validation is bypassed. ON DELETE CASCADE removes the rating
-- when the movie is deleted.
CREATE TABLE IF NOT EXISTS ratings (
    tmdb_id  INTEGER PRIMARY KEY REFERENCES movies(tmdb_id) ON DELETE CASCADE,
    stars    INTEGER NOT NULL CHECK(stars BETWEEN 1 AND 5),
    review   TEXT,
    rated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- TMDb's genre list (id and name as TMDb gives them).
CREATE TABLE IF NOT EXISTS genres (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);

-- A movie can have many genres and a genre many movies, so this
-- linking table holds one row per (movie, genre) pair.
CREATE TABLE IF NOT EXISTS movie_genres (
    tmdb_id  INTEGER REFERENCES movies(tmdb_id) ON DELETE CASCADE,
    genre_id INTEGER REFERENCES genres(id),
    PRIMARY KEY (tmdb_id, genre_id)
);

-- The last set of AI recommendations, cached so the page is fast.
CREATE TABLE IF NOT EXISTS recommendations (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    title      TEXT NOT NULL,
    reason     TEXT,
    tmdb_id    INTEGER,
    poster_url TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
