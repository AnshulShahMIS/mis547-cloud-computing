# Lab 7 MLflow: Archive and Rebuild Guide

Archived on 2026-10-23 from the MIS547 DigitalOcean class account before it was cleaned up.

## What's in this folder

| Item | What it is |
|---|---|
| `mlflowdb.dump` | `pg_dump` (custom format) of the MLflow database: experiments, runs (`clean-steed-92`, `clean-hound-301`), metrics, params, registered models |
| `spaces-backup\` | Every object from the Spaces bucket `mlflow-bucket-anshulshah` (28 files, ~65 KB): run artifacts and the logged models under `1\models\m-...` |
| `droplet-mlflow\` | The server's `docker-compose.yml`, `Dockerfile` (custom image that adds the drivers the stock image lacks), and `.env` |
| `docker-compose.local.yml` | Ready-made setup to run everything on this laptop (Option A) |

The credentials in the `.env` files belonged to the class account and no longer work.

## Important: the bucket name is stored inside the database

MLflow saves full artifact paths in the database, like `s3://mlflow-bucket-anshulshah/1/...`. Wherever you rebuild, you have to rewrite that prefix to point at the new artifact location (step A4 / B5).

---

## Option A: Run it on this laptop (free)

Uses Docker Desktop. Postgres runs in a container, and the artifacts are served straight from `spaces-backup\`, so no cloud account is needed.

**A1. Open PowerShell in this folder**

```powershell
cd "C:\Users\Anshul Shah\Desktop\MIS Masters\Semester 3\MIS 547 - Cloud Computing\Lab 7"
```

**A2. Start only the database**

```powershell
docker compose -f docker-compose.local.yml up -d db
```

Wait about 10 seconds for Postgres to finish starting.

**A3. Restore the dump**

```powershell
docker compose -f docker-compose.local.yml exec db pg_restore -U mlflow -d mlflowdb --no-owner --no-acl /backup/mlflowdb.dump
```

**A4. Point artifact paths at the local folder**

Run each line separately. If one says a column or table doesn't exist, skip it.

```powershell
docker compose -f docker-compose.local.yml exec db psql -U mlflow -d mlflowdb -c "UPDATE experiments SET artifact_location = replace(artifact_location, 's3://mlflow-bucket-anshulshah', 'mlflow-artifacts:');"
```
```powershell
docker compose -f docker-compose.local.yml exec db psql -U mlflow -d mlflowdb -c "UPDATE runs SET artifact_uri = replace(artifact_uri, 's3://mlflow-bucket-anshulshah', 'mlflow-artifacts:');"
```
```powershell
docker compose -f docker-compose.local.yml exec db psql -U mlflow -d mlflowdb -c "UPDATE model_versions SET source = replace(source, 's3://mlflow-bucket-anshulshah', 'mlflow-artifacts:'), storage_location = replace(storage_location, 's3://mlflow-bucket-anshulshah', 'mlflow-artifacts:');"
```
```powershell
docker compose -f docker-compose.local.yml exec db psql -U mlflow -d mlflowdb -c "UPDATE logged_models SET artifact_location = replace(artifact_location, 's3://mlflow-bucket-anshulshah', 'mlflow-artifacts:');"
```

Check the result. Paths should now start with `mlflow-artifacts:/1/`:

```powershell
docker compose -f docker-compose.local.yml exec db psql -U mlflow -d mlflowdb -c "SELECT artifact_uri FROM runs;"
```

**A5. Start the MLflow server**

```powershell
docker compose -f docker-compose.local.yml up -d --build mlflow
```

**A6. Open the UI**

Go to http://localhost:5050. You should see both runs and the registered model versions. Open a run's **Artifacts** tab to confirm files load.

**Stop / start later**

- Stop: `docker compose -f docker-compose.local.yml down` (data is kept in the `pgdata` volume)
- Start again: `docker compose -f docker-compose.local.yml up -d`. Steps A2 to A4 are one-time only.
- Wipe and start over: `docker compose -f docker-compose.local.yml down -v`, then redo A2 onward.

---

## Option B: Rebuild on DigitalOcean (~$21 to $37/month)

Only if you need it live in the cloud again. Do everything in your own team.

**B1. Bucket:** Spaces → Create Bucket in SFO3 with a new name (e.g. `anshulshah-mlflow`). Create a Spaces access key and copy the secret right away (shown once).

**B2. Upload the artifacts:**

```powershell
rclone config create newspaces s3 provider=DigitalOcean access_key_id=<new-key> secret_access_key=<new-secret> endpoint=sfo3.digitaloceanspaces.com
```
```powershell
rclone copy ".\spaces-backup" newspaces:anshulshah-mlflow --progress
```

**B3. Database (pick one):**
- Managed Postgres (~$15/mo): create in SFO3 on `default-sfo3`, add a database `mlflowdb`, use `doadmin`. Remember the `postgresql+psycopg2://` prefix and `?sslmode=require`.
- Cheaper: add a `postgres:18` service to the droplet's compose (volume at `/var/lib/postgresql`).

**B4. Restore:** run `pg_restore --no-owner --no-acl` with `mlflowdb.dump`, the same way as A3, against the new database.

**B5. Rewrite paths:** same four `UPDATE` statements as A4, but replace `'mlflow-artifacts:'` with `'s3://anshulshah-mlflow'` (your new bucket name).

**B6. Droplet:** Docker 1-click Ubuntu, 2 GB, SFO3, `default-sfo3` VPC. Copy `droplet-mlflow\` to `/root/mlflow` and update its `.env` / compose with the new DB host, password, Spaces key, and bucket.

**B7. Lessons from the original build:**
- 2 GB droplet: use `--workers 1` and add a 2 GB swapfile, because 4 workers got OOM-killed (exit 137).
- `--allowed-hosts <private-ip>:5050,localhost:5050` only works with uvicorn, so don't use `--gunicorn-opts`.
- Add `restart: unless-stopped`.
- Firewall: inbound 5050 and 22 from the VPC CIDR only (plus your own IP for SSH if you skip a test droplet).
- View the UI through a tunnel: `ssh -i $key -N -L 5050:localhost:5050 root@<droplet-public-ip>`, then http://localhost:5050.

---

## Housekeeping

- The `mlflow-test` and `mlflow-server` entries in `C:\Users\Anshul Shah\.ssh\config` point at class droplets. Delete them once those droplets are gone.
- The rclone remote `oldspaces` stops working when the class bucket is deleted. Remove it with `rclone config delete oldspaces`.
