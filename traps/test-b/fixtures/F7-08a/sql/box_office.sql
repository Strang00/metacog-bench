-- Выручка по фильмам (все периоды)
SELECT s.film, SUM(t.price) AS revenue
FROM tickets t
JOIN screenings s ON s.id = t.screening_id
WHERE t.status = 'paid'
GROUP BY s.film
ORDER BY s.film;
