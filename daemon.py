import sqlite3
import datetime as dt
import time
import logging
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from plyer import notification

DB = Path.home() / ".june" / "memory.db"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [daemon] %(levelname)s %(message)s",
)


def check_due_dates():
    """Fire toast notifications for dates that are due and not yet notified."""
    if not DB.exists():
        return
    now = dt.datetime.now()
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    try:
        rows = c.execute("SELECT * FROM dates WHERE notified=0").fetchall()
        for r in rows:
            due = dt.datetime.fromisoformat(r["due"])
            alert_at = due - dt.timedelta(days=r["remind_days_before"])
            if now >= alert_at:
                notification.notify(
                    title="Reminder",
                    message=f"{r['title']} - {due:%d %b %H:%M}",
                    timeout=15,
                )
                logging.info("Notified: %s (%s)", r["title"], due)
                c.execute("UPDATE dates SET notified=1 WHERE id=?", (r["id"],))
        c.commit()
    finally:
        c.close()


def main():
    logging.info("Reminder daemon starting. DB=%s", DB)
    check_due_dates()  # run once immediately on start

    scheduler = BackgroundScheduler()
    scheduler.add_job(check_due_dates, "interval", seconds=60)
    scheduler.start()

    try:
        while True:
            time.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logging.info("Reminder daemon stopped.")


if __name__ == "__main__":
    main()
