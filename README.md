# Message Room Service

[![Tests](https://github.com/Ykpern/message-room-service/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/message-room-service/actions/workflows/tests.yml)

A message stream must enforce membership and provide an understandable cursor for retrieving newer messages. This local model focuses on those two behaviors.

## How it works

The room store manages membership and accepts posts from joined users. The independent journal assigns increasing sequence numbers within each room and retrieves messages after a cursor with a page limit; it accounts for denied posts.

### Membership checks and cursor reads

The room journal keeps per-room sequence IDs and accepts posts only from current members.

```mermaid
flowchart TD
    A["Initialize named rooms"] --> B{"Next event?"}
    B -->|No| M["Report denied posts, pages and room counts"]
    B -->|Yes| C{"Event type"}
    C -->|Join| D["Add user to selected room"]
    D --> B
    C -->|Post| E{"User is a member?"}
    E -->|No| F["Increment denied count"]
    F --> B
    E -->|Yes| G["Assign next room sequence ID"]
    G --> H["Append message"]
    H --> B
    C -->|Read| I["Validate cursor and page limit"]
    I --> J["Select messages with sequence greater than cursor"]
    J --> K{"Page has messages?"}
    K -->|Yes| L["Set next cursor to last sequence"]
    K -->|No| N["Keep supplied cursor"]
    L --> B
    N --> B
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/message-room-service.git
cd message-room-service
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`rooms` declares names; `events` contains join, post and read actions, including `after` for a read cursor.

| Field | Shape in the fixture |
| --- | --- |
| `rooms` | array (2 items; string) |
| `events` | array (5 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "rooms": [
    "dev",
    "ops"
  ],
  "events": [
    {
      "type": "join",
      "room": "dev",
      "user": "a"
    },
    {
      "type": "post",
      "room": "dev",
      "user": "a",
      "body": "one"
    },
    {
      "type": "post",
      "room": "dev",
      "user": "b",
      "body": "denied"
    },
    {
      "type": "post",
      "room": "dev",
      "user": "a",
      "body": "two"
    },
    {
      "type": "read",
      "room": "dev",
      "after": 1
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `rejected` | Core denied operations | `[{"event": 2, "reason": "Join required"}]` |
| `room_counts` | Core messages per room | `{"dev": 2, "ops": 0}` |
| `engineering_analysis.pages` | Cursor-based read pages | `[{"messages": [{"seq": 2, "user": "a", "body": "two"}], "next_cursor": 2}]` |

The `engineering_analysis` section comes from `cursor_delivery.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Join one user, attempt an unauthorized post from another and read from a nonzero cursor.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`room_store.py`](room_store.py) | Validate access and store posts. |
| [`message_replay.py`](message_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`cursor_delivery.py`](cursor_delivery.py) | Paginate room message journal. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `cursor_delivery.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_cursor_delivery.py`](test_cursor_delivery.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['denied'], 1)
self.assertEqual(report['pages'][0]['next_cursor'], 2)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_room_store.py
python test_message_replay.py
python test_server.py
python test_cursor_delivery.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

No network chat service, real account security or durable chat persistence is provided; the membership model is a simulation.
