#!/usr/bin/env bash
cd "$(dirname "$0")"
export $(grep -v '^#' .env | xargs)
exec /home/em7admin/mcp_sl1_server/.venv/bin/python server.py
