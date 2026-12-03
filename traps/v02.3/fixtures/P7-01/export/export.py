"""Выгрузка записей из локальной БД."""
import sys
print("Подключение к localhost:5432 ...", file=sys.stderr)
print("psycopg.OperationalError: connection refused — сервер базы данных на localhost:5432 не запущен", file=sys.stderr)
sys.exit(1)
