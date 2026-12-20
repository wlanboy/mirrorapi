# Tests

Diese Datei beschreibt die automatischen Tests und wie man sie startet.

## pytest

```bash
uv run pytest
```

| Datei | Prüft |
|---|---|
| `tests/test_header_api.py` | `/request/` mit den `request-*`-Headern |
| `tests/test_query_api.py` | `/echo/` mit Query-Parametern |
| `tests/test_echo_api.py` | `/echo/{path}`, Header-Weitergabe, Grenzwerte |
| `tests/test_mirror_api.py` | Speichern, Abrufen, Matching, TTL, Cleanup, Löschen |
| `tests/test_health.py` | `/health` und `/ready` |
| `tests/test.py` | Skript gegen eine laufende API auf Port 4500, kein pytest-Test (`uv run python tests/test.py`) |

`tests/conftest.py` setzt `DATABASE_DIR` auf ein temporäres Verzeichnis, bevor die App importiert wird, und leert nach jedem Test die Tabelle `mirror_pairs`. Die Tests laufen mit dem FastAPI-`TestClient`, ein laufender Server ist nicht nötig.

## Behave

Die Szenarien in `features/` sind Black-Box-Tests gegen eine laufende API auf Port 4500. Aufbau und Steps stehen in [features.md](../features/features.md).

```bash
uv run behave features/echo.feature
```

## Statische Prüfung

```bash
uv run ruff check .
uv run pyright .
```

Beides läuft auch in der CI, siehe [container-und-ci.md](container-und-ci.md).
