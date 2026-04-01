#!/bin/sh

set -e

mkdir -p /app/var
cd /app

if [ "$#" -eq 0 ]; then
  set -- run
fi

exec python main.py "$@"
