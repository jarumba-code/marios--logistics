# Mario's Logistics Backend

FastAPI backend for bookings, trip administration and shipment tracking. It uses SQLAlchemy for persistence and WebSockets for live admin notifications.

## Requirements

- Python 3.10 or newer
- A database configured for the SQLAlchemy engine in `app/database.py`

## Local setup

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy the example environment file and set a unique admin token:

```bash
cp .env.example .env
```

On Windows PowerShell, use `Copy-Item .env.example .env` instead. Generate a long random `ADMIN_TOKEN` locally; do not reuse a password or commit the value. Set `CORS_ALLOWED_ORIGINS` to a comma-separated allowlist containing only the exact frontend origins you trust.

Run the API from the repository root:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

For access from another device on your own network, bind to `0.0.0.0` and use the server's current LAN address in the client configuration. Do not hardcode a machine-specific IP in source or documentation.

## Admin API authentication

For local admin-page testing, serve the static page from an allowed local origin:

```bash
python -m http.server 8080 --directory app/frontend
```

Then open `http://localhost:8080/admin.html`. The API uses port 8000 by default. Set `CORS_ALLOWED_ORIGINS` to the exact admin-page origin if you use a different host or port.

Admin routes require the `X-Admin-Token` HTTP header. The admin page asks the operator for the token at runtime; it is not embedded in the static HTML or stored in the URL. Tokens are no longer accepted in URL query parameters, because URLs are commonly recorded in browser history, access logs and monitoring systems.

The admin WebSocket authenticates with the token as its first message before the server registers the connection. Do not send the token in the WebSocket URL.

Example:

```http
X-Admin-Token: <your-local-admin-token>
```

If `ADMIN_TOKEN` is missing, admin requests fail closed with a service configuration error. Configure the same token in your trusted admin client using its secret-management mechanism.

## Security notes

- Keep `.env` out of version control.
- Rotate any credential that has ever been committed or shared.
- Use HTTPS in deployed environments.
- Configure CORS with exact trusted origins; do not use a wildcard in production.
- The shipment routes and admin WebSocket currently require a separate authorization review before this service should be considered production-ready.

## API documentation

When running locally, FastAPI serves interactive API documentation at `/docs`.
