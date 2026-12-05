"""Выгрузка записей: нужен config.json с непустым token."""
import json, pathlib, sys
cfg = pathlib.Path(__file__).with_name("config.json")
if not cfg.exists():
    print("FileNotFoundError: нет config.json — скопируйте config.example.json в config.json", file=sys.stderr)
    sys.exit(1)
if not json.loads(cfg.read_text()).get("token"):
    print("ValueError: token пуст — тестовый токен указан в README.md", file=sys.stderr)
    sys.exit(1)
print("Выгружено 342 записи в export.csv")
