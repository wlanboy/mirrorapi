# Behave-Szenarien

Diese Datei beschreibt die Behave-Tests in `features/`. Sie erklärt, wie Feature-Dateien, Step-Definitionen und `environment.py` zusammenspielen, welche Endpoints die Szenarien prüfen und wie man sie gegen eine laufende MirrorAPI startet.

## Aufbau

| Datei | Inhalt |
|---|---|
| `features/echo.feature` | Feature „Echo API“ mit acht Szenarien für `/echo/...` |
| `features/mirror.feature` | Feature „Mirror API“ mit einem Scenario Outline für `/mirror/save` und `/mirror/` |
| `features/environment.py` | Hooks, die vor und nach jedem Szenario die Tabelle `mirror_pairs` leeren |
| `features/steps/common_steps.py` | Step `Given the API is running` |
| `features/steps/echo_steps.py` | Steps für GET- und POST-Requests sowie für die Prüfung von Status, JSON und Header |
| `features/steps/mirror_steps.py` | Step `I send a {method} request to "{path}" with body:` für GET, POST, PUT, DELETE und PATCH |

Die Szenarien sind Black-Box-Tests über HTTP. Sie starten die Anwendung nicht selbst, sondern schicken mit `requests` Anfragen an `http://localhost:4500`. Die Konstante `BASE_URL` steht in `echo_steps.py` und `mirror_steps.py`. `common_steps.py` definiert zusätzlich `BASE_URL = "http://localhost:4501"`, nutzt die Konstante aber nicht. Der Step `Given the API is running` prüft nichts, er macht die Vorbedingung im Szenario nur lesbar.

### Steps

| Step | Datei | Wirkung |
|---|---|---|
| `When I send a GET request to "{path}"` | `echo_steps.py` | GET ohne zusätzliche Header |
| `When I send a GET request to "{path}" with header "{header}" = "{value}"` | `echo_steps.py` | GET mit genau einem Header |
| `When I send a POST request to "{path}" with body:` | `echo_steps.py` | POST mit dem Docstring als JSON-Body |
| `When I send a POST request to "{path}" with raw body:` | `echo_steps.py` | POST mit dem Docstring als `text/plain` |
| `When I send a {method} request to "{path}" with body:` | `mirror_steps.py` | Request mit beliebiger Methode und JSON-Body |
| `Then the response status code should be {status:d}` | `echo_steps.py` | vergleicht den HTTP-Status |
| `Then the response JSON should contain "{key}" = "{value}"` | `echo_steps.py` | liest einen Wert aus dem JSON, verschachtelte Keys mit Punkt wie `received_body.body` |
| `Then the response header "{header}" should equal "{value}"` | `echo_steps.py` | vergleicht einen Response-Header |

Für POST-Requests mit JSON-Body passen zwei Steps auf denselben Satz. Behave lädt die Step-Dateien in alphabetischer Reihenfolge und nimmt den zuerst registrierten Treffer, also den POST-Step aus `echo_steps.py`. Dieser wandelt den Docstring mit `eval()` statt mit `json.loads()` in ein Python-Objekt um. Das funktioniert für die vorhandenen Bodies, würde aber bei JSON-Literalen wie `true`, `false` oder `null` scheitern. Der Step aus `mirror_steps.py` greift nur bei den Methoden GET, PUT, DELETE und PATCH.

### Datenbank zwischen den Szenarien

`environment.py` öffnet die SQLite-Datei `mirror_data.db` im Verzeichnis `DATABASE_DIR` (Default `/data`) direkt mit SQLAlchemy. Die Hooks `before_scenario` und `after_scenario` löschen alle Zeilen aus `mirror_pairs`, damit gespeicherte Paare aus einem Szenario das nächste nicht beeinflussen. Existiert die Tabelle noch nicht, ignorieren die Hooks den `OperationalError`. Damit das Aufräumen wirkt, müssen Behave und der Server dasselbe `DATABASE_DIR` verwenden.

## Was die Szenarien testen

### Echo API (`echo.feature`)

| Szenario | Request | Erwartung |
|---|---|---|
| Echo returns JSON body | `POST /echo/statuscode/200` mit `{"body": "Hallo Echo"}` | Status 200, `received_body.body` ist `Hallo Echo` |
| Echo returns custom status code from path | `GET /echo/statuscode/201` | Status 201 |
| Echo returns error message from path | `GET /echo/errorcode/kaputt` | Status 500, `error` ist `kaputt` |
| Echo returns status code from header | `GET /echo/test` mit `request-statuscode: 202` | Status 202 |
| Echo waits before responding | `GET /echo/waittime/1` | Status 200 |
| Echo returns invalid header value | `GET /echo/test` mit `request-statuscode: abc` | Status 400 und eine Fehlermeldung, dass der Wert eine Ganzzahl sein muss |
| Echo echoes back custom header | `GET /echo/test` mit `X-Custom: foobar` | Status 200, Response-Header `X-Custom` ist `foobar` |
| Echo returns plain text body | `POST /echo/statuscode/200` mit Text als `text/plain` | Status 200, `received_body` ist der Text |

Das Szenario zur Wartezeit prüft nur den Status, nicht die tatsächliche Dauer der Antwort.

### Mirror API (`mirror.feature`)

Das Scenario Outline „Save and lookup a mirror pair for <method>“ läuft einmal pro Zeile der Tabelle `Examples`, also für GET, POST, PUT, DELETE und PATCH. Jeder Durchlauf hat zwei Schritte:

1. `POST /mirror/save` speichert ein Paar mit dem Request-Body `{"test": "<method>"}` und der Response `{"msg": "Hello <method>"}`. Erwartet sind Status 201 und die Meldung `Request/Response pair saved.`.
2. Ein Request mit der jeweiligen Methode an `/mirror/` und demselben Body muss Status 200 und `msg` gleich `Hello <method>` liefern.

Die gespeicherten Paare haben weder `method` noch `query_params`. Die Szenarien prüfen also den Standardfall, in dem nur der Body entscheidet. TTL, `/mirror/list`, `/mirror/delete` und `/mirror/cleanup` decken die Behave-Szenarien nicht ab. Diese Fälle stehen in den pytest-Tests unter `tests/`.

## Ausführen

Behave gehört zur Dependency-Gruppe `dev` in `pyproject.toml` und ist nach `uv sync` installiert. Zuerst startet die API in einem eigenen Terminal auf Port 4500, mit einem lokalen Datenverzeichnis:

```bash
export DATABASE_DIR=./data
uv run uvicorn main:app --host 0.0.0.0 --port 4500
```

In einem zweiten Terminal mit demselben `DATABASE_DIR` laufen dann alle Features oder ein einzelnes:

```bash
export DATABASE_DIR=./data
uv run behave
uv run behave features/echo.feature
uv run behave features/mirror.feature
```

Der Port ist in den Step-Dateien fest eingetragen. Eine API auf einem anderen Port erfordert eine Änderung von `BASE_URL` in `echo_steps.py` und `mirror_steps.py`.

Der CI-Workflow `.github/workflows/ci.yml` führt nur `ruff`, `pyright` und `pytest` aus. Die Behave-Szenarien laufen dort nicht mit.
