# Container, Build und CI

Diese Datei beschreibt das Docker-Image, die Build-Skripte und die GitHub-Workflows.

## Docker-Image

Das `Dockerfile` baut in zwei Stufen:

1. **Build**: `python:3.15-slim`, ein venv unter `/opt/venv`, Installation aus `requirements.txt` nur mit Binary-Wheels.
2. **Runtime**: gleiches Basis-Image, venv und `*.py` kopiert, Systemnutzer `appuser` (UID/GID 1000, wie im Helm-Chart).

uvicorn startet mit `--no-server-header` auf Port 4500. Das Build-Argument `REVISION` landet im OCI-Label `org.opencontainers.image.revision`.

```bash
docker build -t mirrorapi .
docker run --rm --name mirrorapi -p 4500:4500 \
  -v ${PWD}/data:/data -e DATABASE_DIR=/data mirrorapi
```

Das Volume muss für UID 1000 beschreibbar sein.

## Abhängigkeiten

`requirements.txt` ist aus `pyproject.toml` exportiert:

```bash
uv lock --upgrade
uv sync
uv pip compile pyproject.toml -o requirements.txt
```

## Multiarch-Build

`multiarch-build.sh` liest die Version aus `pyproject.toml`, setzt `REVISION` auf den Git-Commit (mit Zusatz `-dirty` bei offenen Änderungen) und fragt, ob nur lokal gebaut oder für `linux/amd64` und `linux/arm64` gepusht wird. Tags: `<version>` und `latest`.

## GitHub-Workflows

| Workflow | Auslöser | Inhalt |
|---|---|---|
| `ci.yml` | Push und Pull Request auf `main`, manuell | `uv sync --frozen`, `ruff check`, `pyright`, `pytest` |
| `docker-publish.yml` | Tags, die auf `d` enden, manuell | Image bauen und als `latest` nach Docker Hub pushen |
| `multiarch.yml` | manuell | Multiarch-Image (amd64, arm64) bauen und pushen |

Alle Workflows laufen mit `contents: read`. Die Docker-Hub-Zugangsdaten kommen aus den Secrets `DOCKER_USERNAME` und `DOCKER_PASSWORD`.

## Kubernetes

Das Helm-Chart ist in [mirrorapi-chart.md](../mirrorapi-chart/mirrorapi-chart.md) beschrieben.
