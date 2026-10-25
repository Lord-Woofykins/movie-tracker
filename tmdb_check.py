"""
tmdb_check.py: a one-off script to prove your TMDb key works (P1).

Run it once after you have put TMDB_API_KEY in your .env file:

    python tmdb_check.py

It prints five movie titles for a fixed search, or a clear error
message if the key is missing or wrong. It calls tmdb._get directly
so it works before search_movies has been written.
"""

from dotenv import load_dotenv

import tmdb

QUERY = "alien"


def main():
    """Fetch the search results and print the first five titles."""
    load_dotenv()
    try:
        data = tmdb._get("/search/movie", query=QUERY)
    except tmdb.TmdbError as exc:
        print("TMDb check FAILED:", exc)
        return
    titles = [item["title"] for item in data.get("results", [])[:5]]
    print(f"TMDb check OK. First five results for '{QUERY}':")
    for title in titles:
        print(" -", title)


if __name__ == "__main__":
    main()
