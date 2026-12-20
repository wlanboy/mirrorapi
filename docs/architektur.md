# Architektur

Diese Datei beschreibt den Aufbau der Anwendung. Sie zeigt die Module, den Weg eines Requests durch sie und die Technik darunter.

## Technik

| Baustein | Einsatz |
|---|---|
| FastAPI | Web-Framework, OpenAPI-Doku unter `/swagger-ui` und `/redoc` |
| uvicorn | ASGI-Server, Port 4500 |
| SQLAlchemy (async) mit aiosqlite | Zugriff auf die SQLite-Datenbank der Mirror-Paare |
| Python ab 3.15 | Laufzeit, Pakete verwaltet mit `uv` |

## Module

| Datei | Aufgabe |
|---|---|
| `main.py` | App, Lifespan (DB anlegen, Engine schließen), Info-Seite, `/health`, `/ready` |
| `header_api.py` | Router `/request/`, Steuerung per Header |
| `query_api.py` | Router `/echo/`, Steuerung per Query-Parameter |
| `echo_api.py` | Router `/echo/{path}`, Steuerung per Pfad |
| `echo_core.py` | Gemeinsame Logik der drei Echo-Router: Wartezeit, Payload, Header-Weitergabe |
| `request_control.py` | Parsen und Prüfen von Status-Code, Wartezeit und Fehlermeldung |
| `http_status.py` | Grenzen für Status-Codes und Aufbau der Response |
| `mirror_api.py` | Router `/mirror/...` |
| `mirror_service.py` | Matching, Hash und Ablaufzeit der Mirror-Paare |
| `mirror_db.py` | Engine, Session und ORM-Modell `MirrorPair` |
| `schemas.py` | Pydantic-Modelle für Request- und Response-Bodies |

## Ablauf eines Echo-Requests

1. Der Router liest Status-Code, Wartezeit und Fehlermeldung aus Header, Query oder Pfad.
2. `request_control.py` parst und prüft die Werte. Bei einem ungültigen Wert antwortet der Router mit `400`.
3. `echo_core.build_echo_payload` wartet die angeforderte Zeit und baut den Body.
4. `http_status.build_response` liefert JSON, bei `204` und `304` eine leere Response.

Details zu den Steuerungsparametern stehen in [steuerung.md](steuerung.md).

## Ablauf eines Mirror-Lookups

`mirror_api.mirror_lookup` liest den Body, `mirror_service.find_matching_pair` sucht in der Datenbank das passende, nicht abgelaufene Paar, und `build_response` gibt die gespeicherte Response zurück. Details in [mirror.md](mirror.md).

## Weitere Dokumentation

| Thema | Datei |
|---|---|
| Steuerparameter und Echo-Endpoints | [steuerung.md](steuerung.md) |
| Mirror-Speicher, Matching, TTL | [mirror.md](mirror.md) |
| Umgebungsvariablen | [konfiguration.md](konfiguration.md) |
| Health- und Readiness-Probe | [health.md](health.md) |
| Docker-Image, Build und CI | [container-und-ci.md](container-und-ci.md) |
| Tests | [tests.md](tests.md) |
| Behave-Szenarien | [../features/features.md](../features/features.md) |
| Helm-Chart | [../mirrorapi-chart/mirrorapi-chart.md](../mirrorapi-chart/mirrorapi-chart.md) |
