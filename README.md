# Mail2Tor Monitoring Bot

A robust, privacy-focused Python automation tool designed to monitor Mail2Tor accounts via the Tor network. It handles scheduled logins, checks for new emails, captures screenshots, and maintains a persistent state, all while routing traffic through a local SOCKS5 proxy (Tor).

## Features

*   **Tor Integration**: Routes all traffic through a local Tor SOCKS proxy (default 127.0.0.1:9050) for anonymity.
*   **Smart Scheduling**: Randomizes login times (3-4 times per 7 days) to mimic human behavior and avoid pattern detection.
*   **Automated Monitoring**:
    *   Logs into Mail2Tor accounts.
    *   Checks Inbox for new messages.
    *   Checks Sent folder.
    *   Captures screenshots of the session.
*   **Robust Error Handling**:
    *   Retry logic for network timeouts and connection failures.
    *   Frame-aware navigation for the Mail2Tor interface.
    *   Automatic recovery from temporary Tor instability.
*   **State Management**: Uses SQLite to track login history, scheduled events, and known messages.
*   **Secure Configuration**: Supports environment variables for sensitive credentials.

## Prerequisites

1.  **Python 3.10+**
2.  **Tor Browser / Tor Service**: Must be running and listening on port 9050 (SOCKS5).
3.  **Firefox**: Required for Selenium WebDriver.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd Mail2tor
    ```

2.  **Create a virtual environment:**
    ```bash
    python -m venv myenv
    # Windows
    myenv\Scripts\activate
    # Linux/Mac
    source myenv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  **Copy the example config:**
    ```bash
    cp config/config.example.yaml config/config.yaml
    ```

2.  **Edit `config/config.yaml`:**
    *   **Tor**: Ensure `socks_host` and `socks_port` match your Tor settings.
    *   **Accounts**: Add your Mail2Tor username and password.
        *   *Security Tip*: You can leave the password blank in the config and set it via environment variable: `MAIL2TOR_PASS_USERNAME=yourpassword`.

## Usage

### Run the Monitor (24/7 Mode)
This starts the main event loop. It will calculate the next random login time and wait.
```bash
python src/main.py
```

### Force a Manual Run (Testing)
To trigger an immediate login for testing purposes without waiting for the schedule:
```bash
python src/force_run.py
```
This will open the browser visibly so you can watch the process.

## Architecture

*   `src/main.py`: Entry point and orchestration.
*   `src/scheduler.py`: Handles randomized scheduling logic.
*   `src/tor_client.py`: Manages the Selenium WebDriver with Tor proxy settings.
*   `src/mail_client.py`: Encapsulates Mail2Tor web interaction logic.
*   `src/state_store.py`: SQLite database interface.
*   `data/`: Stores the SQLite database.
*   `logs/`: Stores application logs.
*   `screenshots/`: Stores session screenshots.

## Troubleshooting

*   **"Unable to connect"**: Ensure your Tor service is running.
*   **"Element not found"**: The Mail2Tor interface might have changed. Check `src/mail_client.py` selectors.
