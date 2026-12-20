# Konfiguration

Diese Datei listet alle Umgebungsvariablen und die festen Werte der Anwendung.

## Umgebungsvariablen

| Variable | Default | Bedeutung |
|---|---|---|
| `DATABASE_DIR` | `/data` | Verzeichnis der SQLite-Datei `mirror_data.db`, wird beim Start angelegt |
| `MAX_WAIT_SECONDS` | `300` | Obergrenze für `waittime` und `request-waittime` |
| `LOG_LEVEL` | `INFO` | Log-Level für die Anwendung und uvicorn |

`DATABASE_DIR` und `MAX_WAIT_SECONDS` werden beim Import der Module gelesen. Eine Änderung braucht einen Neustart.

## Feste Werte

| Wert | Stelle |
|---|---|
| Port 4500 | `Dockerfile`, `main.py` |
| TTL-Default 1 Woche | `mirror_service.DEFAULT_TTL_SECONDS` |
| Status-Codes 200 bis 599 | `http_status.py` |

## Lokal starten

```bash
export DATABASE_DIR=./data
uv run uvicorn main:app --reload --host 0.0.0.0 --port 4500
```

Beispiele für Container und Kubernetes stehen in [container-und-ci.md](container-und-ci.md) und im [Helm-Chart](../mirrorapi-chart/mirrorapi-chart.md).
