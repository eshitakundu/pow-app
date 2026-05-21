# POW - Proof of Work

POW is a CLI tool that logs your work in real-time and generates a timestamped proof of work document at the end. It's designed for developers, freelancers, and anyone who needs to provide a chronological account of their efforts.

## Components

- **Backend**: A FastAPI application that manages sessions and logs in a SQLite database.
- **CLI**: A Python command-line tool to interact with the backend.

## Setup

### Backend

1. Navigate to the `backend` directory.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the backend server:
   ```bash
   uvicorn main:app --reload
   ```
   The backend will be available at `http://localhost:8000`.

### CLI

1. Navigate to the `cli` directory.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. (Optional) Create an alias for `pow` for easier access:
   ```bash
   alias pow='python /path/to/cli/pow.py'
   ```

## Usage

### 1. Start a session
```bash
pow start "Building Authentication"
```
If it's your first time, you'll be prompted for a username. This is stored in `~/.pow/session.json`.

### 2. Log work
```bash
pow log "Implemented JWT logic"
pow log "Fixed bug in login route"
```

### 3. Check status
```bash
pow status
```

### 4. End session
```bash
pow end
```
This will print the final log count and clear the active session state.

### 5. Export session
```bash
pow export --id 1
```
Exports the session to a JSON file (e.g., `pow_export_1.json`).

### 6. Merge sessions
```bash
pow merge file1.json file2.json
```
Merges multiple exports into a single chronological log and provides per-user statistics (log count, time spent).

## Database Schema

- **sessions**: `id`, `name`, `user`, `started_at`, `ended_at`
- **logs**: `id`, `session_id`, `text`, `timestamp`

Timestamps are always generated server-side using `datetime.utcnow()`.
