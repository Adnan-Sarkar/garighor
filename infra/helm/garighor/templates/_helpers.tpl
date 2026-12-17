{{/*
Labels on every object, so kubectl and Helm can find what belongs to GariGhor.
Use: include "garighor.labels" (dict "root" $ "name" "users-api")
*/}}
{{- define "garighor.labels" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
app.kubernetes.io/part-of: garighor
app.kubernetes.io/version: {{ .root.Values.image.tag | quote }}
app.kubernetes.io/managed-by: {{ .root.Release.Service }}
helm.sh/chart: {{ .root.Chart.Name }}-{{ .root.Chart.Version }}
{{- end }}

{{/*
Labels on pods. Same as above without the image tag and chart version: a pod label
that changes with every release would restart every pod, even unchanged ones.
*/}}
{{- define "garighor.podLabels" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
app.kubernetes.io/part-of: garighor
app.kubernetes.io/managed-by: {{ .root.Release.Service }}
{{- end }}

{{/*
Labels a Service uses to find its pods. They never change after install.
*/}}
{{- define "garighor.selector" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/instance: {{ .root.Release.Name }}
{{- end }}

{{/*
Full ECR image name for one part. The deploy scripts pass the digest of every part
in image.digests, so a part whose image did not change keeps the same name and its
pods are not restarted:
072262450408.dkr.ecr.ap-south-1.amazonaws.com/trainee-30243-garighor-ecr-users-api@sha256:<digest>
Without a digest the commit tag is used instead (recovery mode, manual installs).
The install stops with a clear message when image.tag is not set.
*/}}
{{- define "garighor.image" -}}
{{- $tag := required "image.tag is not set: pass --set image.tag=<commit SHA>" .root.Values.image.tag -}}
{{- $digest := get (.root.Values.image.digests | default dict) .name -}}
{{- if $digest -}}
{{ .root.Values.image.registry }}/{{ .root.Values.image.prefix }}-{{ .name }}@{{ $digest }}
{{- else -}}
{{ .root.Values.image.registry }}/{{ .root.Values.image.prefix }}-{{ .name }}:{{ $tag }}
{{- end }}
{{- end }}

{{/*
Pod settings shared by every pod: run as the image's own non-root user,
use the default seccomp profile, no Kubernetes API token, no service links.
Service links are turned off because Kubernetes would otherwise add variables
such as REDIS_PORT=tcp://10.43.x.x:6379, which break the apps' REDIS_PORT.
*/}}
{{- define "garighor.podSecurity" -}}
automountServiceAccountToken: false
enableServiceLinks: false
securityContext:
  runAsNonRoot: true
  runAsUser: {{ .user }}
  runAsGroup: {{ .group }}
  fsGroup: {{ .group }}
  fsGroupChangePolicy: OnRootMismatch
  seccompProfile:
    type: RuntimeDefault
{{- end }}

{{/*
Container settings shared by every container: read-only file system,
no privilege escalation, no Linux capabilities.
*/}}
{{- define "garighor.containerSecurity" -}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities:
    drop: ["ALL"]
{{- end }}
