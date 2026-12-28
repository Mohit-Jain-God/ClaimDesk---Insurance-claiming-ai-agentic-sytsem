# Controlled demonstration runbook

**Status** This historical runbook describes a separate deployment experiment. The container and CI configuration remain local. For this repository use the [local setup](../README.md#run-locally). Local Windows verification complete. The Dockerfile and CI workflow were parsed locally. Docker was unavailable, Linux runtime and GitHub-hosted jobs remain unverified. No external service was created.

## Architecture and hosting decision

Use one non-root Python 3.12 process serving the compiled React application from the Node 22 build stage. A second service or Compose network adds no useful isolation for this workload. Use the read-only synthetic mode for any audience outside the trusted local machine. No database or model volume is required for that fixed example. Use one instance, one worker and an initial test allocation of 1–2 vCPUs, 2 GiB RAM and writable temporary storage. This is a sizing estimate pending container measurement. Local Windows peak process working set during tests was about 299 MiB, excluding child processes.

After authorization, the preferred candidate is a gated [Render Docker service](https://render.com/docs/docker) built from the root Dockerfile. The server honors the injected [web service port](https://render.com/docs/web-services). The default [ephemeral filesystem](https://render.com/docs/disks) fits the fixed example. Restrict access at the hosting boundary and keep live inference disabled. An alternative is a [Fly Machine from a Dockerfile](https://docs.fly.io/languages-and-frameworks/dockerfile). [Fly Volumes](https://docs.fly.io/volumes/overview) are local to a machine and require a separate replication strategy. The extra storage operations provide little benefit for this stateless showing. Check current charges, resource ceilings, sleep behavior and access controls before choosing either platform. No free tier is assumed.

## Local Docker acceptance test

Run these commands on a Docker-equipped machine. The image includes Tesseract English, DejaVu, libgomp and the pinned eSpeak loader. It contains no live credentials or prebuilt case storage.

```sh
docker build -t claimdesk:review .
docker run --name claimdesk-review --rm -d -p 127.0.0.1:8080:8000 claimdesk:review
curl -fsS http://127.0.0.1:8080/health
curl -fsS http://127.0.0.1:8080/api/demo
curl -i http://127.0.0.1:8080/api/cases
docker stop claimdesk-review
```

- Require status ok and demo true, HTTP 200 for the example and HTTP 403 for case history. Check policy catalog and write routes are also forbidden.
- Open the root in two independent browser sessions. Verify the idle read-only label, fixed household after the button, INR 480,000 total, zero combined residual, working flow filters, no upload, history, console errors or model requests.
- Verify UID 10001, no bundled environment file, one worker and no sensitive request logging. Restart and repeat. Enforce HTTPS, private access and request limits at ingress. Health confirms process availability only.
- Keep CLAIMDESK_DEMO=1, CLAIMDESK_LIVE=0 and PORT set by the host. Do not supply a Gemini key. Do not override the command unless the host requires it. Docker starts Uvicorn bound inside the container on the configured port. The local host binding above is loopback only.

## Local full-workspace container exercise

Only on a private device, mount a separate volume at /app/local-output writable by UID 10001. The workspace stores cases, uploads, checkpoints, model files and policy.sqlite there. Initialize it before testing full policy search. Do not copy personal databases, .env files or an existing workspace into the image.

```sh
docker volume create claimdesk-fiction
docker run --rm -v claimdesk-fiction:/app/local-output claimdesk:review python -m samples.setup_embeddings
docker run --rm -v claimdesk-fiction:/app/local-output claimdesk:review python -m samples.policy_demo
docker run --rm -p 127.0.0.1:8080:8000 -v claimdesk-fiction:/app/local-output -e CLAIMDESK_DEMO=0 claimdesk:review
```

The first initialization downloads public weights. Plan several GiB of free disk for the environment, caches and repeated test artifacts. For local opt-in model development see [intelligence setup](INTELLIGENCE.md). Never pass credentials as build arguments, commit them or enable them on a shared demo.

## Troubleshooting and rollback

A missing UI means the build stage or dist mount is wrong. Rebuild and verify the root returns HTML. A 403 on workspace paths is expected in demo mode. An unavailable index requires both initialization commands against the same mounted volume. Check write permissions, English OCR data and native audio libraries inside the target image. For SQLite lock failures verify one worker and local writable storage. On repeated health failures check PORT and cold start time before increasing the startup grace period.

Record the last verified image digest and settings. If a negative privacy test fails, close ingress immediately. Roll back to that image with the same read-only settings, then repeat the health and privacy tests. For the separate private workspace, stop writes and snapshot the entire volume including SQLite sidecars before upgrading. Restore a compatible copy if the old image cannot read the new store. Preserve the failed state for local diagnosis. Do not overwrite the only backup.

The local CI draft describes the host suite and a separate image smoke test without live keys. Only contents read permission is requested. Local validation parsed both jobs, checked the shell fragments with Bash and parsed Docker instructions. Remote execution needs an authorized repository event.
