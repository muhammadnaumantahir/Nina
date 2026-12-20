"""Recognize a leading wake phrase without forwarding ambient text."""

import re


def wake_request(text):
    match = re.match(r"^\s*hey[ ,]+nina\b[\s,.:!?-]*(.*)$", text, re.I | re.S)
    return match[1].strip() if match else None
