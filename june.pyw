import asyncio
import threading
import daemon
from host import main as host_main


def run_daemon():
    """Run the JUNE reminder daemon in a background daemon thread."""
    daemon.main()


if __name__ == "__main__":
    # Start the reminder daemon (toasts, scheduled alerts) in the background
    t = threading.Thread(target=run_daemon, daemon=True, name="june-daemon")
    t.start()

    # Run the interactive MCP host in the main thread
    asyncio.run(host_main())
