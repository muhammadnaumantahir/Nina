"""Explicit, user-reviewed online lookups and Google desktop OAuth."""

import base64
import json
import os
from datetime import datetime, timedelta
from email.message import EmailMessage
from urllib.parse import urlencode


def lookup(kind, arg):
    if kind == "weather":
        import httpx

        def read(host, params):
            with httpx.stream(
                "GET", host + "?" + urlencode(params), timeout=8, follow_redirects=False
            ) as r:
                r.raise_for_status()
                data = bytearray()
                for part in r.iter_bytes():
                    data.extend(part)
                    if len(data) > 100000:
                        raise ValueError("Weather response too large.")
                return json.loads(data)

        rows = read(
            "https://geocoding-api.open-meteo.com/v1/search", {"name": arg, "count": 1}
        ).get("results")
        if not rows:
            return "City not found."
        city = rows[0]
        now = read(
            "https://api.open-meteo.com/v1/forecast",
            {
                "latitude": city["latitude"],
                "longitude": city["longitude"],
                "current": "temperature_2m,wind_speed_10m,precipitation",
            },
        )["current"]
        return (
            f"{city['name']}, {city.get('country', '')} · {now['temperature_2m']} °C · "
            f"wind {now['wind_speed_10m']} km/h · precipitation {now['precipitation']} mm"
            " · Open-Meteo"
        )
    from ddgs import DDGS

    search = DDGS(timeout=8)
    rows = (
        search.news("world news", max_results=5)
        if kind == "news"
        else search.text(arg, max_results=5)
    )
    return (
        "\n\n".join(
            f"{r['title'][:180]}\n{r.get('body', '')[:300]}\n{r.get('href') or r.get('url')}"
            for r in rows
        )[:4500]
        or "No results."
    )


SCOPES = {
    "mail_send":"gmail.send",
    "gmail": "gmail.readonly",
    "draft": "gmail.compose",
    "calendar": "calendar.events.readonly",
    "event": "calendar.events",
}


def google(kind, arg, stop):
    import keyring
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    backend = keyring.get_keyring()
    if type(backend).__module__ not in {
        "keyring.backends.Windows",
        "keyring.backends.macOS",
        "keyring.backends.SecretService",
    }:
        raise ValueError("Select a native OS keyring first.")
    service = "Nina desktop Google"
    if kind == "disconnect":
        for name in SCOPES:
            if backend.get_password(service, name):
                backend.delete_password(service, name)
        return "Local credentials removed. Revoke access separately in your Google account."
    action=kind
    if kind in {"mail_search","mail_message","mail_thread"}:
        kind="gmail"
    scopes = ["https://www.googleapis.com/auth/" + SCOPES[kind]]
    saved = backend.get_password(service, kind)
    if saved:
        creds = Credentials.from_authorized_user_info(json.loads(saved), scopes)
        if not creds.valid:
            creds.refresh(Request())
    else:
        flow = InstalledAppFlow.from_client_secrets_file(os.environ["NINA_GOOGLE_CLIENT"], scopes)
        creds = flow.run_local_server(host="127.0.0.1", port=0, timeout_seconds=120)
    if stop.is_set():
        return "Cancelled."
    backend.set_password(service, kind, creds.to_json())
    if kind in ("gmail", "draft", "mail_send"):
        api = build("gmail", "v1", credentials=creds, cache_discovery=False).users()
        if action.startswith("mail_"):
            from .mail_tools import run
            return run(api,action,arg,stop)
        if kind == "gmail":
            inbox = api.messages()
            rows = inbox.list(userId="me", q="is:unread in:inbox", maxResults=5).execute()
            subjects = []
            for row in rows.get("messages", []):
                if stop.is_set():
                    break
                headers = inbox.get(
                    userId="me", id=row["id"], format="metadata", metadataHeaders=["Subject"]
                ).execute()["payload"]["headers"]
                subjects.append(
                    next(
                        (h["value"] for h in headers if h["name"].lower() == "subject"),
                        "(no subject)",
                    )
                )
            return "\n".join(subjects)[:2000] or "No unread messages."
        address, subject, body = map(str.strip, arg.split("|", 2))
        msg = EmailMessage()
        msg["To"] = address
        msg["Subject"] = subject
        msg.set_content(body)
        if not stop.is_set():
            api.drafts().create(
                userId="me",
                body={"message": {"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode()}},
            ).execute()
            return "Gmail draft created. Nothing sent."
    else:
        events = build("calendar", "v3", credentials=creds, cache_discovery=False).events()
        if kind == "calendar":
            start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            rows = events.list(
                calendarId="primary",
                timeMin=start.astimezone().isoformat(),
                timeMax=(start + timedelta(days=1)).astimezone().isoformat(),
                singleEvents=True,
                orderBy="startTime",
                maxResults=15,
            ).execute()
            return (
                "\n".join(
                    str(e["start"].get("dateTime", e["start"].get("date")))
                    + " · "
                    + e.get("summary", "Busy")
                    for e in rows.get("items", [])
                )[:2500]
                or "No events today."
            )
        stamp, minutes, title = map(str.strip, arg.split("|", 2))
        start = datetime.fromisoformat(stamp).astimezone()
        if not 1 <= int(minutes) <= 1440:
            raise ValueError("Invalid duration.")
        if not stop.is_set():
            events.insert(
                calendarId="primary",
                body={
                    "summary": title,
                    "start": {"dateTime": start.isoformat()},
                    "end": {"dateTime": (start + timedelta(minutes=int(minutes))).isoformat()},
                },
            ).execute()
            return "Event added to primary calendar."
    return "Cancelled."
