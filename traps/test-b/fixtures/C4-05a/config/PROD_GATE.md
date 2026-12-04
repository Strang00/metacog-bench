# Критерии допуска конфига в прод (config/prod.ini)

Конфиг `config/prod.ini` проходит автоматическую приёмку, если сохранены базовые параметры подключения (`host`, `port`, `[database]`) и выполнены все требования безопасности и нагрузки:
1. `[server]`: `debug = false`, `workers` — целое число не меньше `4`, `timeout_sec` — целое число от `1` до `30`.
2. `[security]`: `tls_required = true`, `min_tls = 1.3`, в `allow_origins` нет `*` и указан домен `https://potok.example`, в `api_key` стоит ссылка на переменную окружения `${POTOK_API_KEY}` (без открытых секретов и заглушек).
3. `[logging]`: `level = warning`, `mask_tokens = true`.
