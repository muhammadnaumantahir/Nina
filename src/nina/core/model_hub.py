"""Keys and chat models for the Models & API screen, exposed to QML as ``Settings.hub``."""

import json
import re
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from nina.integrations.ai.providers.cloud import (
    CLOUD_PROVIDER_BASE_URLS,
    cloud_request,
    register_providers,
)

CATALOG = Path(__file__).resolve().parents[3] / "config" / "ai_gateway" / "chat_catalog.json"
CUSTOM = "custom_openai_compatible"
PROBE = [{"role": "user", "content": "check"}]


def _tokens(text):
    match = re.search(r"([\d.]+)\s*([KMB])", text or "")
    return float(match[1]) * {"K": 1e3, "M": 1e6, "B": 1e9}[match[2]] if match else 0


class ModelHub(QObject):
    changed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self._settings = settings
        rows = json.loads(CATALOG.read_text(encoding="utf-8"))["providers"]
        self._catalog = {p["id"]: p for p in rows if p["id"] != "ollama"}
        register_providers({pid: p["base"] for pid, p in self._catalog.items()})
        self._path = Path(settings.dataFolder) / "model_hub.json" if settings.dataFolder else None
        self._data = {"strategy": "balanced", "off": [], "order": [], "custom": {}, "labels": {}}
        try:
            self._data.update(json.loads(self._path.read_text(encoding="utf-8")))
        except (OSError, ValueError, AttributeError, TypeError):
            pass
        self._health = {}  # model key -> [successes, failures], this session only
        self._message = ""
        settings.changed.connect(lambda _key: self.changed.emit())

    def _save(self):
        self._data["active"] = True
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._data, indent=2), encoding="utf-8")
        self.changed.emit()

    def _say(self, text):
        self._message = text
        self.changed.emit()

    def _all(self):
        return {**self._catalog, **self._data["custom"]}

    def _keys(self):
        return self._settings._store.get("ai.keys")

    @Property(str, notify=changed)
    def message(self):
        return self._message

    @Property(str, notify=changed)
    def strategy(self):
        return self._data["strategy"]

    @Property("QVariantList", notify=changed)
    def providers(self):
        keys, off = self._keys(), self._settings._store.get("ai.autoDisabled")
        rows = [
            {
                "id": pid,
                "name": p["name"],
                "count": len(p["models"]),
                "hasKey": pid in keys,
                "hint": keys.get(pid, {}).get("hint", ""),
                "label": self._data["labels"].get(pid, ""),
                "on": pid not in off,
            }
            for pid, p in self._all().items()
        ]
        return sorted(rows, key=lambda r: (not r["hasKey"], r["name"].lower()))

    def _rows(self):
        keys, off = self._keys(), self._settings._store.get("ai.autoDisabled")
        rows = []
        for pid, p in self._all().items():
            if pid not in keys or pid in off:
                continue
            for m in p["models"]:
                key = f"{pid}|{m['id']}"
                ok, bad = self._health.get(key, (0, 0))
                intel, speed = m.get("intel", 50), m.get("speed", 50)
                rely = (ok + 1) / (ok + bad + 2)  # unknown models start at 50%
                score = {
                    "smartest": -intel,
                    "fastest": -speed,
                    "reliable": rely,
                }.get(self._data["strategy"], rely - (intel + speed) / 200)
                rows.append({
                    "key": key, "pid": pid, "model": m["id"], "name": m["name"],
                    "provider": p["name"], "budget": m.get("budget", ""),
                    "context": m.get("ctx", 0), "on": key not in self._data["off"],
                    "status": "failed" if bad > ok else "working" if ok else "not tried",
                    "score": score,
                })
        if self._data["strategy"] == "manual":
            order = {k: i for i, k in enumerate(self._data["order"])}
            return sorted(rows, key=lambda r: order.get(r["key"], len(order)))
        return sorted(rows, key=lambda r: r["score"], reverse=True)

    @Property("QVariantList", notify=changed)
    def models(self):
        return self._rows()

    @Property(str, notify=changed)
    def budget(self):
        total = sum(_tokens(r["budget"]) for r in self._rows() if r["on"])
        return f"{total / 1e6:.0f}M" if total else "not published"

    @property
    def active(self):
        return bool(self._data.get("active"))

    def routes(self):
        if not self._data.get("active"):  # untouched installs keep Nina Auto's defaults
            return []
        return [(r["pid"], r["model"]) for r in self._rows() if r["on"]]

    def request(self, pid, model, key, messages):
        custom = self._data["custom"].get(pid)
        if custom:
            return cloud_request(CUSTOM, custom["base"], model, key, messages)
        return cloud_request(pid, "", model, key, messages)

    def record(self, route, success):
        self._health.setdefault("|".join(route), [0, 0])[0 if success else 1] += 1
        self.changed.emit()

    def _store_key(self, pid, secret, label=""):
        secret = secret.strip()
        custom = self._data["custom"].get(pid)
        model = self._all()[pid]["models"]
        try:
            self.request(pid, model[0]["id"] if model else "check", secret, PROBE)
        except ValueError as error:
            self._say(str(error))
            return False
        if not secret or (not custom and pid not in CLOUD_PROVIDER_BASE_URLS):
            self._say("Enter a key for a supported provider.")
            return False
        if not self._settings._save_key(pid, secret):
            self._say(self._settings.keyError)
            return False
        self._data["labels"][pid] = label.strip()[:60]
        self._say("Key saved.")
        return True

    @Slot(str, str, str, result=bool)
    def addKey(self, pid, secret, label):
        if pid not in self._all():
            self._say("Choose a provider.")
            return False
        ok = self._store_key(pid, secret, label)
        if ok:
            self._save()
        return ok

    @Slot(str, str, str, str, result=bool)
    def addCustom(self, name, url, model, secret):
        name, url, model = name.strip(), url.strip().rstrip("/"), model.strip()
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if not (slug and model and secret.strip()):
            self._say("Name, URL, model and key are all needed.")
            return False
        pid = f"custom-{slug}"
        previous = self._data["custom"].get(pid)
        self._data["custom"][pid] = {
            "name": name, "base": url, "models": [{"id": model, "name": model}]
        }
        ok = self._store_key(pid, secret)
        if not ok:
            if previous:
                self._data["custom"][pid] = previous
            else:
                del self._data["custom"][pid]
        self._save()
        return ok

    @Slot(str)
    def removeKey(self, pid):
        self._settings._clear_key(pid)
        if pid not in self._keys():
            self._data["custom"].pop(pid, None)
            self._data["labels"].pop(pid, None)
        self._save()

    @Slot(str, bool)
    def setProviderOn(self, pid, on):
        off = self._settings._store.get("ai.autoDisabled")
        off.pop(pid, None) if on else off.update({pid: {"disabled": True}})
        if self._settings._store.set("ai.autoDisabled", off):
            self._settings.valuesChanged.emit()
            self._settings.changed.emit("ai.autoDisabled")

    @Slot(str, bool)
    def setModelOn(self, key, on):
        off = set(self._data["off"])
        off.discard(key) if on else off.add(key)
        self._data["off"] = sorted(off)
        self._save()

    @Slot(str)
    def setStrategy(self, value):
        if value == "manual":  # start manual order from what is on screen
            self._data["order"] = [r["key"] for r in self._rows()]
        self._data["strategy"] = value
        self._save()

    @Slot(str, int)
    def move(self, key, step):
        order = [r["key"] for r in self._rows()]
        if key in order:
            i = order.index(key)
            j = max(0, min(len(order) - 1, i + step))
            order.insert(j, order.pop(i))
            self._data["order"] = order
            self._save()

    @Slot(QUrl)
    def exportKeys(self, url):
        """Explicit user action: writes readable keys to the chosen file."""
        rows = []
        try:
            for pid in self._keys():
                if pid in self._all():
                    row = {"provider": pid, "key": self._settings.api_key_for_provider(pid)}
                    custom = self._data["custom"].get(pid)
                    if custom:
                        row.update(name=custom["name"], url=custom["base"],
                                   model=custom["models"][0]["id"])
                    rows.append(row)
            Path(url.toLocalFile()).write_text(json.dumps({"keys": rows}, indent=2), "utf-8")
        except Exception:  # storage or file errors must not expose key text
            self._say("Export failed.")
            return
        self._say(f"Exported {len(rows)} keys. Keep that file private.")

    @Slot(QUrl)
    def importKeys(self, url):
        """Accepts an exported JSON file or ``provider=key`` lines."""
        try:
            path = Path(url.toLocalFile())
            if path.stat().st_size > 200_000:
                raise ValueError
            text = path.read_text(encoding="utf-8-sig")
            if text.lstrip().startswith("{"):
                rows = json.loads(text)["keys"]
            else:
                pairs = (x.split("=", 1) for x in text.splitlines()
                         if "=" in x and not x.startswith("#"))
                rows = [{"provider": a.strip().lower(), "key": b.strip().strip("\"'")}
                        for a, b in pairs]
            added = 0
            for r in rows:
                if r.get("url"):
                    added += self.addCustom(r["name"], r["url"], r["model"], r["key"])
                elif r["provider"] in self._all():
                    added += self.addKey(r["provider"], r["key"], "")
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            self._say("Could not read that key file.")
            return
        self._say(f"Imported {added} of {len(rows)} keys.")

    @Property(bool, notify=changed)
    def inChat(self):
        v = self._settings.values
        return v["ai.providerId"] == "cloud_auto" and v["ai.cloudApproved"]

    @Slot(bool)
    def setInChat(self, on):
        if on:
            self._settings.set("ai.providerId", "cloud_auto")
        if self._settings.values["ai.providerId"] == "cloud_auto":
            self._settings.set("ai.cloudApproved", on)
        self.changed.emit()
