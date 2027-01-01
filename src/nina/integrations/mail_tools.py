"""Plain-text Gmail reads. Sending is a distinct manually reviewed action."""

import base64
import re
from email.message import EmailMessage


def plain(part):
    if part.get("mimeType") == "text/plain" and not part.get("filename"):
        data = part.get("body", {}).get("data", "")
        return base64.urlsafe_b64decode(data + "===")[:6000].decode(errors="replace")
    return "\n".join(plain(p) for p in part.get("parts", []))[:6000]


def attachments(part):
    names = (
        [f"{part['filename']} ({part.get('body', {}).get('size', 0)} bytes)"]
        if part.get("filename")
        else []
    )
    for child in part.get("parts", []):
        names.extend(attachments(child))
    return names


def outgoing(arg):
    fields = [v.strip() for v in arg.split("|", 2)]
    if (
        len(fields) != 3
        or not all(fields)
        or not re.fullmatch(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", fields[0], re.ASCII)
    ):
        raise ValueError("Use one address | subject | body.")
    msg = EmailMessage()
    msg["To"], msg["Subject"] = fields[:2]
    msg.set_content(fields[2])
    return msg


def run(api, kind, arg, stop):
    if kind == "mail_send":
        msg = outgoing(arg)
        if stop.is_set():
            return "Cancelled."
        receipt = (
            api.messages()
            .send(userId="me", body={"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode()})
            .execute()
        )
        return "Sent · " + receipt["id"]
    if kind == "mail_search":
        rows = api.messages().list(userId="me", q=arg, maxResults=8).execute().get("messages", [])
        output = []
        for row in rows:
            if stop.is_set():
                return "Cancelled."
            data = (
                api.messages()
                .get(
                    userId="me",
                    id=row["id"],
                    format="metadata",
                    metadataHeaders=["Subject", "From"],
                )
                .execute()
            )
            output.append(
                f"{row['id']} · thread {data['threadId']} · "
                + " / ".join(h["value"] for h in data["payload"]["headers"])
            )
        return "\n".join(output)[:4500] or "No messages."
    if not re.fullmatch("[0-9a-fA-F]{5,32}", arg):
        raise ValueError("Use an ID from mail search.")
    rows = (
        api.threads().get(userId="me", id=arg, format="full").execute()["messages"][-8:]
        if kind == "mail_thread"
        else [api.messages().get(userId="me", id=arg, format="full").execute()]
    )
    result = []
    for row in rows:
        payload = row["payload"]
        headers = [
            h["value"]
            for h in payload["headers"]
            if h["name"].lower() in {"from", "subject", "date"}
        ]
        result.append(
            "\n".join(headers + attachments(payload) + [plain(payload) or row.get("snippet", "")])
        )
    return "\n---\n".join(result)[:18000]
