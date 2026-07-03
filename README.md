# sl1-mcp

An MCP (Model Context Protocol) server that bridges Claude Code (or any MCP
client) to a ScienceLogic SL1 (Skylar One) 12.x monitoring appliance. It lets
an LLM query live and historical events/alerts over SL1's REST API, and run
ad-hoc Python scripts directly on the appliance over SSH.

## What it consists of

| File | Purpose |
| --- | --- |
| `server.py` | The MCP server itself. Defines the tools exposed to the MCP client via `FastMCP`. |
| `sl1_client.py` | Thin REST client for the SL1 API (basic auth, GET/POST, GraphQL, unwraps `result_set` responses). |
| `ssh_client.py` | SSH client (via `paramiko`) that opens a session to the SL1 appliance and executes a Python script on it, returning stdout/stderr/exit code. |
| `run.sh` | Loads `.env` and launches the server with the venv's Python. |
| `requirements.txt` | Python dependencies (`mcp`, `requests`, `python-dotenv`, `paramiko`). |
| `.env.example` | Template for the environment variables the server needs — copy to `.env` and fill in real values. |

## Tools exposed

- **`get_active_events(limit, severity, organization, device_id)`** — fetch
  active (non-cleared) events from SL1, with optional filters. For small
  result sets it also fetches per-event detail (message, severity,
  organization, aligned resource, timestamps).
- **`get_cleared_events(limit, severity, organization)`** — fetch cleared
  events from SL1.
- **`get_event_detail(event_id)`** — fetch full detail for a single event.
- **`run_sl1_script(script, timeout)`** — run an arbitrary Python script on
  the SL1 appliance over SSH and return `exit_code`/`stdout`/`stderr`.

## Configuration

Copy `.env.example` to `.env` and fill in your appliance's connection
details:

```
SL1_URL=https://your-sl1-host
SL1_USER=
SL1_PASS=
SL1_VERIFY_SSL=false

SL1_SSH_HOST=your-sl1-host
SL1_SSH_PORT=22
SL1_SSH_USER=
SL1_SSH_PASS=

SL1_PYTHON_PATH=/opt/em7/bin/python3
```

`SL1_URL`/`SL1_USER`/`SL1_PASS` are used for the REST API client;
`SL1_SSH_*` are used for the SSH client that runs scripts on the appliance.
`.env` is git-ignored — never commit real credentials.

## Running

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
./run.sh
```

The server communicates over stdio, so it's meant to be launched by an MCP
client (e.g. configured as a tool server in Claude Code) rather than run
standalone.

## Security notes

- `run_sl1_script` executes arbitrary Python on the SL1 appliance with the
  configured SSH user's privileges — treat access to this MCP server as
  equivalent to shell access on the appliance.
- `SL1_VERIFY_SSL=false` disables TLS certificate verification against the
  SL1 API; set to `true` in production if the appliance has a valid cert.
