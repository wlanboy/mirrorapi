# Health und Readiness

Diese Datei beschreibt die beiden Probe-Endpoints und die Info-Seite.

| Endpoint | Zweck | Antwort |
|---|---|---|
| `GET /health` | Liveness: der Prozess läuft | `200` `{"status": "ok"}` |
| `GET /ready` | Readiness: die Datenbank antwortet | `200` `{"status": "ready"}` oder `500` `{"status": "not ready"}` |
| `GET /` | HTML-Info-Seite mit Link auf `/swagger-ui` | `200` |

`/ready` führt `SELECT 1` gegen die SQLite-Datenbank aus. Schlägt das fehl, steht die Ursache nur im Log. Die Response enthält weder Pfade noch Treiberfehler.

Das Helm-Chart nutzt beide Endpoints als Probes, siehe [mirrorapi-chart.md](../mirrorapi-chart/mirrorapi-chart.md).
