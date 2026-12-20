# Echo-Endpoints und Steuerung

Diese Datei beschreibt die drei Echo-Endpoints, die Steuerparameter für Status-Code, Wartezeit und Fehlermeldung sowie die Regeln für Validierung und Header-Weitergabe.

## Endpoints

| Endpoint | Steuerung | Datei |
|---|---|---|
| `* /request/` | Header `request-statuscode`, `request-waittime`, `request-errorcode` | `header_api.py` |
| `* /echo/` | Query `statuscode`, `waittime`, `errorcode` | `query_api.py` |
| `* /echo/{path}` | Pfad `statuscode/201/waittime/2/errorcode/Text`, Fallback auf die `request-*`-Header | `echo_api.py` |

`*` steht für GET, POST, PUT, DELETE und PATCH.

## Parameter

| Parameter | Wirkung | Gültige Werte |
|---|---|---|
| Status-Code | Status der Response | ganze Zahl von 200 bis 599, Default 200 |
| Wartezeit | Verzögerung in Sekunden vor der Antwort | ganze Zahl von 0 bis `MAX_WAIT_SECONDS`, Default 0 |
| Fehlermeldung | Body `{"error": "<Text>"}` und Status `500` | beliebiger Text |

Bei gesetzter Fehlermeldung ist der Status immer `500`, auch wenn zusätzlich ein Status-Code angegeben ist.

## Beispiele

```bash
# Header
curl -H "request-statuscode: 201" http://localhost:4500/request/
curl -H "request-waittime: 3" http://localhost:4500/request/
curl -H "request-errorcode: Simulated Error" http://localhost:4500/request/

# Query
curl "http://localhost:4500/echo/?statuscode=201&waittime=3"

# Pfad
curl http://localhost:4500/echo/statuscode/201/waittime/2
```

## Response

Ohne Fehlermeldung liefert der Endpoint den Request zurück:

```json
{
  "received_headers": {"host": "localhost:4500"},
  "received_body": {"hello": "world"}
}
```

`received_body` ist der geparste JSON-Body. Ist der Body kein JSON, kommt er als Text, ohne Body steht dort `null`.

## Validierung

- Ein nicht ganzzahliger Wert oder ein Wert außerhalb des Bereichs liefert `400` mit `{"error": "Invalid value for <feld>, <grund>."}`.
- 1xx ist ausgeschlossen: Ein informativer Status kann keine Endantwort sein. Mit h11 bricht die Verbindung ab, mit httptools hängt der Client.
- Bei `204` und `304` bleibt der Body leer (RFC 9110).

## Pfad-Variante

`/echo/{path}` liest die Segmente paarweise als `key/value`. Die Schlüssel sind `statuscode`, `waittime` und `errorcode` (Groß- und Kleinschreibung egal). Fehlt ein Wert im Pfad, gilt der passende `request-*`-Header.

Nur dieser Endpoint kopiert die Request-Header in die Response. Ausgenommen sind `content-type`, `content-length`, `content-encoding`, `transfer-encoding`, `host`, die hop-by-hop-Header (`connection`, `keep-alive`, `te`, `trailer`, `upgrade`) und alle `proxy-*`-Header.
