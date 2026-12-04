# Repository Guidelines

## Project Structure & Module Organization

- `server.py` runs the Python HTTP server and owns RAIDEN station gating, MES snapshot merging, persistence, and audit logging.
- `tesla_tracker.py` handles OTC snapshot imports and state changes for individual Tesla part numbers. Keep Tesla state isolated by part number.
- `home.html` is the product selector, `index.html` is the RAIDEN board, and `tesla.html` is the shared Tesla board. Edit each page’s HTML, CSS, and JavaScript in place.
- `tests/test_tesla_tracker.py` contains synthetic OTC regression tests. The Windows startup and shutdown scripts live at the repository root.

## Build, Test, and Development Commands

Run these commands from the repository root with Python 3.

- `python server.py` starts the dashboard at `http://localhost:8080/`. Open a board from the product selector to exercise its routes. Stop the foreground server with Ctrl+C.
- `python -m unittest discover -s tests` runs the regression suite.
- On Windows, use `start_wip_server_silent.vbs` for background startup and `stop_wip_server_silent.vbs` to stop it. Check `server_console.log` for startup errors.

The app uses the Python standard library and serves HTML directly.

## Coding Style & Naming Conventions

Use four spaces for Python indentation, `snake_case` for functions and variables, and uppercase names for module constants. Match the surrounding indentation and naming in the HTML pages. Preserve RAIDEN’s ML-first and fail-to-debug rules when changing station logic. Keep generated state and logs out of commits, including `tracker_data/`, `wip_state.json`, and `wip_event_log.jsonl`.

## Testing Guidelines

Use standard-library `unittest` with `test_*.py` files and `test_*` methods. Use synthetic MES snapshots. Cover the affected behavior, such as preserving actual status on import, rejecting the wrong part number, requiring confirmation for empty imports, or rejecting stale updates. For browser changes, verify navigation and the affected workflow through the running server.

## Commit & Pull Request Guidelines

Use short imperative commit subjects, following examples such as “Add return navigation to RAIDEN”. In pull requests, describe the affected board or workflow and report the checks you ran. Link related issues when available and include screenshots for visible changes.
