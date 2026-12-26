# Message Room Service

A message stream must enforce membership and provide an understandable cursor for retrieving newer messages. This local model focuses on those two behaviors.

[![Tests](https://github.com/Ykpern/message-room-service/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/message-room-service/actions/workflows/tests.yml)

## Start with a reproducible request

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/message-room-service.git
cd message-room-service
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Stable pagination uses sequence numbers

The room store manages membership and accepts posts from joined users. The independent journal assigns increasing sequence numbers within each room and retrieves messages after a cursor with a page limit; it accounts for denied posts.

Paging after a sequence cursor is independent of display indexes. The store checks room membership before accepting content so rejected events cannot consume a legitimate message position in the journal.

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

## Membership before message sequencing

A joined user posts successfully in `dev`; a user without membership is rejected. The final room holds two messages, and the cursor query returns the second message with sequence two.

`rooms` declares names; `events` contains join, post and read actions, including `after` for a read cursor.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `rooms`: array (2 items; string); `events`: array (5 items; object).

- Core denied operations: `[{"event": 2, "reason": "Join required"}]` (`rejected`)
- Core messages per room: `{"dev": 2, "ops": 0}` (`room_counts`)
- Cursor-based read pages: `[{"messages": [{"seq": 2, "user": "a", "body": "two"}], "next_cursor": 2}]` (`engineering_analysis.pages`)

## Local service and batch requests

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

## Regression and integration checks

[`test_cursor_delivery.py`](test_cursor_delivery.py) checks the sample invariants, including:

```python
self.assertEqual(report['denied'], 1)
self.assertEqual(report['pages'][0]['next_cursor'], 2)
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_room_store.py
python test_message_replay.py
python test_server.py
python test_cursor_delivery.py
python test_client.py
python test_batch_runner.py
```

## Implementation entry points

- [`room_store.py`](room_store.py) — Validate access and store posts. Code: `Rooms`.
- [`message_replay.py`](message_replay.py) — Delivery and cursor report (scenario orchestration). Code: `base_run`, `run`.
- [`cursor_delivery.py`](cursor_delivery.py) — Paginate room message journal. Code: `RoomJournal`, `analyze`.

## Exercise another request sequence

Join one user, attempt an unauthorized post from another and read from a nonzero cursor.

## Deployment boundaries

No network chat service, real account security or durable chat persistence is provided; the membership model is a simulation.
