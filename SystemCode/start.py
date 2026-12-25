"""Starts the backend and the chatbot, and stops both again when you are done.

start.bat runs this on Windows. On macOS and Linux:  python start.py
"""

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser

FOLDER = os.path.dirname(os.path.abspath(__file__))
CHATBOT = "http://127.0.0.1:8501"

# name (and folder), port, module to run, the page that answers once it is ready
SERVICES = [
    ("backend", 8000, ["uvicorn", "main:app"], "/health"),
    ("chatbot", 8501, ["streamlit", "run", "chatbot2.py", "--server.port", "8501", "--server.headless", "true"], "/_stcore/health"),
]

def in_use(port):
    with socket.socket() as connection:
        connection.settimeout(2)
        return connection.connect_ex(("127.0.0.1", port)) == 0

def answers(port, page):
    # Without the system's proxy, because this address is on the same computer
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}{page}", timeout=5) as response:
            return response.status == 200
    except OSError:  # not there yet, or answering with an error
        return False

def wait_until_ready(process, port, page):
    """False if the program stopped instead."""
    started = reported = time.time()
    while not answers(port, page):
        if process.poll() is not None:
            return False
        if time.time() - reported > 30:
            reported = time.time()
            print(f"Still starting after {round(reported - started)} seconds...")
        time.sleep(1)
    return True

def stop(processes):
    for process in processes:
        process.terminate()
    for process in processes:
        try:
            process.wait(10)
        except subprocess.TimeoutExpired:
            process.kill()

def main():
    for name, port, _, _ in SERVICES:
        if in_use(port):
            print(f"Port {port} is already in use, so the {name} can't start. Is IntelliTicket already running?")
            return 1

    running = []
    try:
        for name, port, module, page in SERVICES:
            print(f"Starting the {name}...")
            process = subprocess.Popen([sys.executable, "-m", *module], cwd=os.path.join(FOLDER, name), stdin=subprocess.DEVNULL)
            running.append(process)
            if not wait_until_ready(process, port, page):
                print(f"\nThe {name} stopped. The lines above say why.")
                return 1

        print(f"\nIntelliTicket is running at {CHATBOT}\nPress Enter to stop it.")
        webbrowser.open(CHATBOT)
        try:
            input()
        except EOFError:  # started without a keyboard, so run until something else stops it
            running[-1].wait()
        except KeyboardInterrupt:
            # Ctrl+C reaches the backend and the chatbot too. Stopping them twice makes them print errors.
            give_up = time.time() + 10
            while time.time() < give_up and any(process.poll() is None for process in running):
                time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        stop(running)
    print("IntelliTicket has stopped.")
    return 0

if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # so that both are stopped as well
    sys.exit(main())
