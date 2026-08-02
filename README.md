# Mario's Logistics Backend

FastAPI + MySQL + WebSockets backend for Mario's Logistics.

## Setup & Running Locally

1. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   # On macOS/Linux: source venv/bin/activate
   # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Start the backend server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

## Mobile Network Testing

To test the WebSockets and APIs from a mobile device on the same network:

1. Ensure the server is started with `--host 0.0.0.0` as shown above.
2. Ensure your backend machine's local IP address is `10.71.204.236`.
3. Connect your mobile device to the **same Wi-Fi network** as your backend server.
4. Open the `mobile_test.html` file on your mobile browser (or host it locally) and it will automatically attempt to connect to:
   `ws://10.71.204.236:8000/ws`

You can use the test interface to send sample JSON payloads and monitor the connection status.
