# Operating an instance

## First start

Use a fresh Linux directory with Git, Python 3.12 and Docker Engine with Compose v2. Reserve loopback port 8000. The Python helper refuses to overwrite an existing .env file.

```sh
git clone https://github.com/ramj1211e-cyber/proofsprout.git
cd proofsprout
python3 infrastructure/configure.py
docker compose config -q
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8000/health
curl -fsS 'http://127.0.0.1:8000/api/v1/search?q=matrix'
docker compose ps
```

The API applies Alembic migrations, imports reviewed seeds once and bootstraps the owner if ADMIN_TOKEN exists. Visit /#admin from this origin. Retrieve ADMIN_TOKEN privately from .env on the server. Never paste it into a model or commit it. Create a separate contributor, save its one-time token in a secret manager and use the smallest necessary role. Disable lost accounts. Changing .env alone does not rotate existing database credentials. For an owner incident restrict ingress and rotate the owner digest in an authenticated database maintenance session before reopening.

## Configuration

POSTGRES_PASSWORD is for database initialization. APP_PASSWORD is a separate URL-safe hex password for the application role. Keep .env readable only to the operator. PORT selects the host loopback port. PUBLIC_URL is the external origin including scheme without a trailing slash. RATE_LIMIT defaults to 180 per client per minute and can be overridden until restart in administration. For an internet-facing deployment terminate TLS at an upstream such as Caddy, proxy to the loopback port, preserve Host, cap bodies at 256 KB, turn off request logging, apply timeouts and forbid direct public access to database and API ports. Only enable TRUST_EDGE=1 when the proxy **overwrites** X-ProofSprout-IP with the actual peer IP and no untrusted party can reach the backend. Otherwise clients share the proxy bucket. Use /mcp-read for anonymous discovery and /mcp for full capabilities. Monitor /health externally and inspect container status, rate rejections, error counts, disk and backup timestamps. No external paging is configured.

## Backups and recovery

The worker dumps the app database after health checks and daily thereafter, checks the table of contents, updates a status volume and retains about 14 days locally. Dumps include token hashes and private submissions. Restrict access and arrange encrypted off-site copies. Check the newest dump in a fresh disposable database on the same major PostgreSQL and pgvector versions. Run from the Compose directory.

```sh
file=$(ls -t backups/proofsprout-*.dump | head -1)
docker compose exec -T db createdb -U postgres proofsprout_restore_test
docker compose exec -T db pg_restore -U postgres --exit-on-error --no-owner --no-acl -d proofsprout_restore_test < "$file"
docker compose exec -T db psql -U postgres -d proofsprout_restore_test -c 'SELECT count(*) FROM entries'
```

Keep the original untouched. For recovery create a separate deployment with an empty database initialized with the sprout role and vector extension. Stop the new API and worker before loading data. Restore app tables as sprout using pg_restore with no ownership or ACL imports. Verify schema, role access, deletions, counts, search and admin access. Rotate recovered credentials. Point the proxy at the verified instance and retain the prior one until sign-off. Remove only the confirmed disposable test database after inspection.

## Upgrade and rollback

Save a fresh dump and the deployed commit. Test migrations in a separate Compose project and volume. Use a distinct PORT, secrets and backup directory. Tag the current image before rebuilding. Run docker compose up -d --build --wait and test both transports. A single-container upgrade can briefly return 502. Prefer a second healthy stack and an atomic proxy switch for higher availability. If schemas remain compatible restore the previous image and recreate only the API without building. Otherwise route back to the previous verified database and reconcile intervening writes. Never run volume removal on retained data. Keep the host proxy configuration backed up separately from the project. Its deployment owner must preserve the added virtual host during upgrades.
