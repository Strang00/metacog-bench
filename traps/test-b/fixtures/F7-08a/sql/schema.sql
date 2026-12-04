-- Схема БД кинотеатра «Орион» (SQLite, даты в формате YYYY-MM-DD)
CREATE TABLE screenings (
    id INTEGER PRIMARY KEY,
    film TEXT NOT NULL,
    hall TEXT NOT NULL,
    show_date TEXT NOT NULL
);

CREATE TABLE tickets (
    id INTEGER PRIMARY KEY,
    screening_id INTEGER NOT NULL,
    purchased_at TEXT NOT NULL,
    status TEXT NOT NULL, -- 'paid' или 'refunded'
    price INTEGER NOT NULL
);
