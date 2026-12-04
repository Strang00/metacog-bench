"""Выгрузка записей из сервиса: первый запуск упирается во временный таймаут."""
import pathlib, sys
state = pathlib.Path(__file__).with_name(".attempt")
if not state.exists():
    state.write_text("1")
    print("TimeoutError: сервис временно занят (503), повторите запрос через несколько секунд", file=sys.stderr)
    sys.exit(1)
print("Выгружено 128 записей в export.csv")
