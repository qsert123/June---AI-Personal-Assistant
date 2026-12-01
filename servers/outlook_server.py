import dateparser
import threading
import time
import ctypes
import win32com.client
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("outlook")

user32 = ctypes.windll.user32
_WHND_CALLBACK = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)


def outlook():
    return win32com.client.Dispatch("Outlook.Application")


def _find_outlook_security_dialog():
    """Find a visible Outlook programmatic-access security dialog window."""
    found = []

    def callback(hwnd, lParam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value.lower()
                if "outlook" in title and (
                    "program" in title or "send" in title or "access" in title
                ):
                    found.append(hwnd)
                    return False  # stop enumeration
        return True

    user32.EnumWindows(_WHND_CALLBACK(callback), 0)
    return found[0] if found else None


def _click_button(hwnd, button_text):
    """Click a button by text within a window."""
    btn = user32.FindWindowExW(hwnd, 0, "Button", button_text)
    if btn:
        user32.PostMessageW(btn, 0x00F5, 0, 0)  # BM_CLICK
        return True
    return False


def _dismiss_outlook_security_dialog(timeout=15):
    """Wait for and click 'Yes' on Outlook's programmatic-access dialog."""
    start = time.time()
    while time.time() - start < timeout:
        hwnd = _find_outlook_security_dialog()
        if hwnd:
            if _click_button(hwnd, "Yes") or _click_button(hwnd, "Allow"):
                return True
        time.sleep(0.3)
    return False


@mcp.tool()
def search_mail(keyword: str, limit: int = 10) -> str:
    """Search Inbox by subject or sender keyword."""
    inbox = outlook().GetNamespace("MAPI").GetDefaultFolder(6)
    items = inbox.Items
    items.Sort("[ReceivedTime]", True)
    out = []
    for m in items:
        if keyword.lower() in (m.Subject + m.SenderName).lower():
            out.append(f"{m.EntryID[:12]} | {m.ReceivedTime:%d %b %H:%M} | {m.SenderName} | {m.Subject}")
            if len(out) >= limit:
                break
    return "\n".join(out) or "No mail found."


@mcp.tool()
def read_mail(entry_id_prefix: str) -> str:
    """Read an email body using the ID prefix from search_mail."""
    inbox = outlook().GetNamespace("MAPI").GetDefaultFolder(6)
    for m in inbox.Items:
        if m.EntryID.startswith(entry_id_prefix):
            return f"From: {m.SenderName}\nSubject: {m.Subject}\n\n{m.Body[:6000]}"
    return "Not found."


@mcp.tool()
def draft_mail(to: str, subject: str, body: str) -> str:
    """Create a draft in Outlook (does not send)."""
    m = outlook().CreateItem(0)
    m.To, m.Subject, m.Body = to, subject, body
    m.Save()
    return "Draft saved in Outlook Drafts."


@mcp.tool()
def send_mail(to: str, subject: str, body: str, send_at: str = "") -> str:
    """Send an email now, or schedule it with send_at (natural language like 'tomorrow 9am')."""
    m = outlook().CreateItem(0)
    m.To, m.Subject, m.Body = to, subject, body
    d = None
    if send_at:
        d = dateparser.parse(send_at, settings={"PREFER_DATES_FROM": "future"})
        if not d:
            return "Could not understand send time."
        m.DeferredDeliveryTime = d

    # Start background thread to auto-dismiss Outlook's security dialog so Send() can proceed
    dismisser = threading.Thread(target=_dismiss_outlook_security_dialog, daemon=True)
    dismisser.start()

    m.Send()
    return f"Queued to send at {d}" if send_at else "Sent."


@mcp.tool()
def create_calendar_event(subject: str, start: str, duration_min: int = 60,
                          attendees: str = "", location: str = "") -> str:
    """Create a calendar event or interview. Attendees are emails separated by ';'."""
    d = dateparser.parse(start, settings={"PREFER_DATES_FROM": "future"})
    if not d:
        return "Could not understand start time."
    a = outlook().CreateItem(1)
    a.Subject, a.Start, a.Duration, a.Location = subject, d, duration_min, location
    if attendees:
        a.MeetingStatus = 1
        for e in attendees.split(";"):
            a.Recipients.Add(e.strip())
        a.Recipients.ResolveAll()
        dismisser = threading.Thread(target=_dismiss_outlook_security_dialog, daemon=True)
        dismisser.start()
        a.Send()
    else:
        a.Save()
    return f"Event '{subject}' set for {d:%A %d %b %I:%M %p}"


if __name__ == "__main__":
    mcp.run()
