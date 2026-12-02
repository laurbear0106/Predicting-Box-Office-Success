"""Fixed lists and thresholds that are typed into the workbook (not computed)."""

# Data!D / 'Dummy Data'!D: =IF(C>=60%,"Fresh","Rotten")
FRESH_THRESHOLD = 0.60

# Data!U2:U38 — Rotten Tomatoes' full genre list used for the genre-count table.
GENRE_TABLE = [
    "Action", "Adventure", "Animation", "Anime", "Biography", "Comedy", "Crime",
    "Documentary", "Drama", "Entertainment", "Faith & Spirituality", "Fantasy",
    "Game Show", "LGBTQ+", "Health & Wellness", "History", "Holiday", "Horror",
    "House & Garden", "Kids & Family", "Music", "Musical", "Mystery & Thriller",
    "Nature", "News", "Reality", "Romance", "Sci-Fi", "Short", "Soap",
    "Special Interest", "Sports", "Stand-Up", "Talk Show", "Variety", "War", "Western",
]

# Regression dummies ('Dummy Data'!P1:Z1), Comedy is the omitted baseline.
DUMMY_GENRES = [
    "Action", "Adventure", "Documentary", "Drama", "Fantasy", "Horror",
    "Kids & Family", "Musical", "Mystery & Thriller", "Romance", "Sci-Fi",
]
BASELINE_GENRE = "Comedy"
# 'Dummy Data'!AB2:AB10 minus the "Omit Comedy" note in AB7: pooled into "Other".
OTHER_GENRES = ["Sports", "Biography", "Crime", "War", "Western", "History", "Holiday", "Music"]

# Data!O29:P33 — revenue ranges, typed in by hand (see QUIRKS.md, Q2).
REVENUE_BIN_EDGES = [1126, 584743043, 1169484961, 1754226878, 2338968794, 2923710709]

# Graphs sheet t-tests were run at these three alpha levels.
ALPHAS = (0.01, 0.05, 0.10)
