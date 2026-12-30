#!/bin/sh
set -eu
docker info >/dev/null
docker compose version
docker compose config -q
echo "Compose configuration validated. Check localhost ports 3000, 8000 and 9090 are free."
