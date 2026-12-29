# Docker deployment lab

A small three-container app that starts with one command and runs the same on my laptop and on a Linux server. It's a mini help desk: log a ticket, see the list, change its status.

```
browser ──:8080──> web (Nginx)  ──/api/──>  api (Python, Flask + Gunicorn)  ──>  db (MySQL 8.4)
                   static page              frontend + backend networks          backend network only
                                                                                 named volume db-data
```

## Run it

```bash
git clone https://github.com/ammtee/docker-deployment-lab.git
cd docker-deployment-lab
cp .env.example .env        # then change the passwords
docker compose up -d --build
```

Open http://localhost:8080. Useful commands while it runs:

```bash
docker compose ps                  # all three should say "healthy"
docker compose logs -f api         # follow the API logs
curl localhost:8080/api/health     # {"database":"ok","status":"ok"}
docker compose down                # stop, keep the data
docker compose down -v             # stop and wipe the database volume
```

## Why it's built this way

- Start order with healthchecks. `depends_on` alone only waits for a container to start, not for MySQL to accept connections. The API waits for `db` to be healthy and Nginx waits for the API, so nothing starts talking to a service that isn't ready.
- Two networks. The database sits on an `internal` network. Only the API can reach it, and it has no port open on the host.
- Secrets in `.env`, not in the compose file. `.env` is in `.gitignore` and `.env.example` shows what's needed.
- Non-root API container. The Dockerfile creates `appuser` and runs Gunicorn as that user.
- Dependencies before code in the Dockerfile. Changing `app.py` doesn't reinstall every package, so rebuilds take seconds.
- Parameterised SQL. User input never becomes part of a query string. There's a test that tries a `DROP TABLE` in a ticket title.
- Data survives restarts. MySQL writes to the `db-data` volume, and `db/init.sql` only runs the first time that volume is created.

## On a Linux server (Ubuntu)

```bash
sudo apt update && sudo apt install -y docker.io docker-compose-v2 git
sudo usermod -aG docker $USER   # log out and back in
git clone https://github.com/ammtee/docker-deployment-lab.git && cd docker-deployment-lab
cp .env.example .env && nano .env
docker compose up -d --build
sudo ufw allow 8080/tcp
```

Same images, same config, same result as on my laptop.

## Tests

```bash
pip install -r api/requirements.txt pytest
pytest -q api/tests
```

The tests swap MySQL for a fake connection, so they run anywhere. GitHub Actions also builds the images, starts the whole stack, creates a ticket through Nginx and checks it comes back.

## Status

- [x] App, Dockerfiles, Compose file, tests and CI written
- [x] GitHub Actions builds the images and runs the whole stack on every push
- [x] Run on a fresh Ubuntu 24.04 EC2 server on 29 Dec 2026: all three containers healthy, ticket created through Nginx, data kept after a restart. Output in [docs/test-run.txt](docs/test-run.txt)
