"""Rank explicitly saved local notes for a single user message."""

import re


def recall(notes, question):
    terms = set(re.findall(r"\w{3,}", question.casefold()))
    ranked = []
    for note in notes.splitlines():
        words = set(re.findall(r"\w{3,}", note.casefold()))
        score = len(words & terms)
        if score:
            ranked.append((score, note.strip()))
    return [note for _, note in sorted(ranked, reverse=True)[:3]]
