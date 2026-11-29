# Helm-Chart mirrorapi

Diese Datei beschreibt das Helm-Chart in `mirrorapi-chart/`, mit dem MirrorAPI in Kubernetes mit Istio und cert-manager läuft. Sie erklärt die Values, die gerenderten Templates, die Probes und die Befehle für Installation und Upgrade.

## Überblick

| Eigenschaft | Wert |
|---|---|
| Chart-Name | `mirrorapi` |
| Chart-Version | `0.1.0` |
| App-Version | `0.1.0` |
| Typ | `application` |
| Image | `wlanboy/mirrorapi` |

Ist `image.tag` leer, nimmt das Deployment die `appVersion` aus `Chart.yaml` als Image-Tag.

## Templates

Das Chart rendert folgende Ressourcen:

| Template | Ressource | Bedingung |
|---|---|---|
| `templates/deployment.yaml` | `Deployment` mit einem Container, Volumes für `/data` und `/tmp` | immer |
| `templates/pvc.yaml` | `PersistentVolumeClaim` `<deploymentName>-pvc` mit `ReadWriteOnce` | immer |
| `templates/service.yaml` | `Service` mit dem Port `http` | immer |
| `templates/gateway.yaml` | Istio-`Gateway` auf Port 80 (HTTP) und Port 443 (HTTPS) | Port 443 nur bei `certmanager.enabled: true` |
| `templates/virtualservice.yaml` | Istio-`VirtualService` `<deploymentName>-sv` | immer |
| `templates/certificate.yaml` | cert-manager-`Certificate` im Namespace `istio.gatewayNamespace` | nur bei `certmanager.enabled: true` |

### Deployment

Das Deployment läuft fest mit einer Replica und der Strategie `Recreate`. Die SQLite-Datei liegt auf einem `ReadWriteOnce`-PVC. Bei mehreren Pods würden beide in dieselbe Datei schreiben oder beim Mounten hängen bleiben. `Recreate` beendet den alten Pod, bevor der neue startet, damit beim Update nicht zwei Pods kurz parallel auf demselben Volume laufen. Deshalb gibt es in `values.yaml` auch keinen `replicaCount`.

Weitere Einstellungen im Template:

- `revisionHistoryLimit: 2` begrenzt die aufbewahrten ReplicaSets.
- `automountServiceAccountToken: false` verhindert, dass Kubernetes ein ServiceAccount-Token in den Pod mountet.
- Das PVC ist unter `/data` gemountet. Das Image setzt `DATABASE_DIR` nicht, die Anwendung nutzt also den Default `/data` und legt dort `mirror_data.db` an.
- Ein `emptyDir` mit `sizeLimit: tmpSizeLimit` ist unter `/tmp` gemountet. Das Root-Dateisystem ist read-only, Python und SQLite brauchen aber ein beschreibbares `/tmp`.

### Service

Der Service verweist mit dem Selektor `app: <deploymentName>` auf den Pod und veröffentlicht `service.port`. Das Template setzt `targetPort` auf `.Values.service.targetPort`, diesen Key gibt es in `values.yaml` aber nicht. `helm template` rendert deshalb ein leeres `targetPort:`, und Kubernetes nimmt dann denselben Wert wie `port`, also 4500.

### Gateway, VirtualService und Certificate

Das `Gateway` wählt den Ingress-Gateway-Pod über das Label `istio: ingressgateway` aus und nimmt Anfragen für alle Einträge in `hosts` an. Bei aktivem cert-manager terminiert es TLS im Modus `SIMPLE` mit dem Secret `certmanager.secretName`.

Das `Certificate` legt dieses Secret im Namespace `istio.gatewayNamespace` an, also dort, wo das Ingress-Gateway es lesen kann. Die DNS-Namen kommen aus `hosts`, der private Schlüssel wird bei jeder Erneuerung neu erzeugt (`rotationPolicy: Always`).

Der `VirtualService` hängt am Gateway `istio.gateway` und am Gateway `mesh`, gilt also auch für Aufrufe aus dem Mesh. Er leitet alle HTTP-Anfragen an den Service auf `service.port` weiter. Über `exportTo` ist er im eigenen Namespace sowie in `istio-ingress` und `istio-system` sichtbar.

## Values

| Key | Bedeutung | Default |
|---|---|---|
| `deploymentName` | Name für Deployment, Service, PVC, Label `app` und VirtualService | `mirrorapi` |
| `namespace` | in den Templates nicht verwendet, der Namespace kommt aus `helm -n` | `mirror` |
| `image.repository` | Container-Image | `wlanboy/mirrorapi` |
| `image.tag` | Image-Tag, leer bedeutet `appVersion` | `""` |
| `image.pullPolicy` | Pull-Policy | `IfNotPresent` |
| `resources.requests` | CPU und Speicher als Request | `50m`, `64Mi` |
| `resources.limits` | CPU und Speicher als Limit | `500m`, `256Mi` |
| `podSecurityContext` | SecurityContext des Pods | `fsGroup: 1000`, `seccompProfile: RuntimeDefault` |
| `securityContext` | SecurityContext des Containers | UID/GID 1000, `runAsNonRoot`, `readOnlyRootFilesystem`, keine Privilege Escalation, `drop: [ALL]` |
| `tmpSizeLimit` | Größe des `emptyDir` für `/tmp` | `64Mi` |
| `hosts` | externe Hostnamen für Gateway, VirtualService und Zertifikat | `mirrorapi.tp.lan`, `mirrorapi.gmk.lan` |
| `service.port` | Port von Service, Container und Probes | `4500` |
| `persistence.enabled` | in den Templates nicht ausgewertet, das PVC entsteht immer | `true` |
| `persistence.size` | Größe des PVC | `100Mi` |
| `persistence.storageClass` | StorageClass des PVC | `standard` |
| `istio.gateway` | Name des Gateway-Objekts | `mirrorapi-gateway` |
| `istio.gatewayNamespace` | Namespace des Ingress-Gateways und des TLS-Secrets | `istio-ingress` |
| `certmanager.enabled` | Certificate und HTTPS-Server im Gateway anlegen | `true` |
| `certmanager.issuer` | Name des Issuers | `local-ca-issuer` |
| `certmanager.kind` | Art des Issuers | `ClusterIssuer` |
| `certmanager.secretName` | Name des TLS-Secrets und des Certificate | `mirrorapi-tls` |

Die Werte für `resources` sind laut Kommentar in `values.yaml` Startwerte und nicht gemessen. Sie sollten nach einer Messung unter Last mit `docker stats` angepasst werden.

UID und GID 1000 entsprechen dem Benutzer `appuser` aus dem `Dockerfile`. Über `fsGroup: 1000` gehört das gemountete PVC dieser Gruppe, sodass `appuser` die Datenbank schreiben kann.

## Probes

Beide Probes rufen per HTTP den Container auf `service.port` auf.

| Probe | Pfad | `initialDelaySeconds` | `periodSeconds` | Prüfung in `main.py` |
|---|---|---|---|---|
| Liveness | `/health` | 10 | 10 | antwortet immer mit `{"status": "ok"}` |
| Readiness | `/ready` | 5 | 10 | führt `SELECT 1` auf der SQLite-Datenbank aus |

Schlägt die Datenbankabfrage fehl, antwortet `/ready` mit Status 500 und `{"status": "not ready"}`. Die Details landen nur im Log. Eine Startup-Probe gibt es nicht, und die Timing-Werte stehen fest im Template statt in `values.yaml`.

## Installation

Das Chart legt keinen Namespace an. Für den Istio-Sidecar braucht der Namespace das Label `istio-injection`:

```bash
kubectl create namespace mirror
kubectl label namespace mirror istio-injection=enabled --overwrite
helm install mirrorapi ./mirrorapi-chart -n mirror
```

Ohne cert-manager, zum Beispiel in einem Testcluster, entfallen Certificate und HTTPS-Server:

```bash
helm install mirrorapi ./mirrorapi-chart -n mirror --set certmanager.enabled=false
```

Den Stand prüfen:

```bash
helm status mirrorapi -n mirror
kubectl get deploy,svc,pvc,gateway,virtualservice -n mirror
kubectl get certificate -n istio-ingress
```

## Upgrade

```bash
helm upgrade mirrorapi ./mirrorapi-chart -n mirror
```

Mit geänderten Values, zum Beispiel einem anderen Image-Tag oder weiteren Hosts:

```bash
helm upgrade mirrorapi ./mirrorapi-chart -n mirror --set image.tag=0.2.0
helm upgrade mirrorapi ./mirrorapi-chart -n mirror \
  --set 'hosts={mirrorapi.tp.lan,mirrorapi.gmk.lan,mirrorapi.localhost}'
```

Wegen `strategy: Recreate` ist MirrorAPI während eines Upgrades kurz nicht erreichbar.

## Deinstallation

```bash
helm uninstall mirrorapi -n mirror
```

Das PVC gehört zum Release und wird mit gelöscht, mit ihm auch die gespeicherten Mock-Paare.
