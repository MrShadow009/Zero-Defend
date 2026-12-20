#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then python3.12 -m venv .venv; fi
if [ ! -f .venv/zd-installed ]; then
 .venv/bin/python -m pip install -r requirements.txt
 touch .venv/zd-installed
fi
.venv/bin/python setup_live.py
exec .venv/bin/python manage.py runserver 127.0.0.1:8000 --noreload
