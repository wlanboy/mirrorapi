# Mirror: gespeicherte Responses

Diese Datei beschreibt, wie MirrorAPI Request/Response-Paare speichert, wie ein Request ein Paar findet und wann Paare ablaufen.

## Endpoints

| Endpoint | Wirkung | Status |
|---|---|---|
| `POST /mirror/save` | Paar speichern | `201`, `400` bei ungültiger TTL, `409` bei Duplikat |
| `POST /mirror/delete` | alle Paare zu einem Body löschen | `200`, `400` bei leerem oder ungültigem JSON, `404` ohne Treffer |
| `GET /mirror/list` | alle nicht abgelaufenen Paare auflisten | `200` |
| `POST /mirror/cleanup` | abgelaufene Paare löschen | `200` mit `{"deleted": n}` |
| `* /mirror/` | gespeicherte Response abrufen | gespeicherter Status, `404` ohne Treffer |

## Speichern

```bash
curl -X POST http://localhost:4500/mirror/save \
  -H "Content-Type: application/json" \
  -d '{
    "request": {"request_data": {"user_id": 123}},
    "response": {"response_data": {"name": "Max"}, "response_status": 200}
  }'
```

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `request.request_data` | ja | Body, auf den das Paar passt |
| `request.method` | nein | schränkt das Paar auf eine HTTP-Methode ein |
| `request.query_params` | nein | schränkt das Paar auf diese Query-Parameter ein |
| `request.ttl_seconds` | nein | Lebensdauer, positive Zahl, Default 604800 (1 Woche) |
| `response.response_data` | ja | Body der gespeicherten Response |
| `response.response_status` | ja | Status von 200 bis 599 |

## Abrufen und Matching

Ein Request an `/mirror/` findet ein Paar, wenn Body, Methode und Query passen:

- Der Body wird als JSON mit sortierten Schlüsseln verglichen, die Reihenfolge der Felder spielt keine Rolle. Kein JSON wird als Text verglichen.
- Ein Paar ohne `method` passt auf jede Methode, ein Paar ohne `query_params` auf jede Query. Intern steht dafür der Platzhalter `*`.
Ein Request an `/mirror/` findet ein Paar, wenn Body, Methode und Query zusammenpassen.
- Abgelaufene Paare werden ignoriert.

Die Kombination aus Body, Methode und Query ist eindeutig. Ein zweites Paar mit denselben drei Werten liefert `409`.

Damit lassen sich zwei „Endpunkte“ mit gleichem Body trennen:

```bash
# GET liefert {"name": "Max"}, DELETE liefert {"deleted": true}
... "request": {"request_data": {"user_id": 123}, "method": "GET"}
... "request": {"request_data": {"user_id": 123}, "method": "DELETE"}
```

`POST /mirror/delete` löscht immer alle Varianten eines Bodys.

## TTL und Cleanup

Jedes Paar hat eine Ablaufzeit (`expires_at`, UTC). Nach Ablauf ignorieren Lookups und `/mirror/list` das Paar. Es bleibt in der Datei, bis `POST /mirror/cleanup` es löscht. Einen automatischen Cleanup gibt es nicht.

## Datenmodell

Tabelle `mirror_pairs` (`mirror_db.py`):

| Spalte | Inhalt |
|---|---|
| `id` | Primärschlüssel |
| `request_hash` | Body als JSON mit sortierten Schlüsseln |
| `method_key` | Methode in Großbuchstaben oder `*` |
| `query_key` | Query als JSON mit sortierten Schlüsseln oder `*` |
| `request_data`, `response_data` | JSON als Text |
| `response_status` | gespeicherter Status |
| `expires_at` | Ablaufzeit, indiziert |

Der Unique-Constraint `uq_mirror_pair_match` liegt auf `request_hash`, `method_key`, `query_key`. Die Datei heißt `mirror_data.db` und liegt in `DATABASE_DIR`.
