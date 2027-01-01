"""One visible, dedicated browser. All Playwright objects stay on one worker."""

import hashlib
import os
import re
import shutil
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit


def public_url(value):
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username is not None
        or "\\" in value
        or any(c.isspace() for c in value)
    ):
        raise ValueError("Use an explicit HTTPS URL without credentials.")
    return value


def binary():
    for key in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        if key in os.environ:
            for relative in (
                "Microsoft/Edge/Application/msedge.exe",
                "Google/Chrome/Application/chrome.exe",
            ):
                path = Path(os.environ[key]) / relative
                if path.is_file():
                    return str(path)
    return shutil.which("chromium") if os.name != "nt" else None


class Browser:
    def __init__(self, folder, headless=False):
        self.folder = Path(folder)
        self.pool = ThreadPoolExecutor(1, thread_name_prefix="nina-browser")
        self.context = self.driver = self.page = None
        self.headless = headless
        self.origin = ""
        self.revision = None
        self.pages = []

    def run(self, action, arg, stop, expected=None):
        return self.pool.submit(self._execute, action, arg, stop, expected).result()

    def shutdown(self):
        self.pool.submit(self._close)
        self.pool.shutdown(wait=False)

    def _close(self):
        try:
            if self.context:
                self.context.close()
        finally:
            if self.driver:
                self.driver.stop()
            self.context = self.driver = self.page = None
            self.revision = None
            self.origin = ""
            self.pages = []

    def _start(self):
        from playwright.sync_api import sync_playwright

        self.driver = sync_playwright().start()
        try:
            self.context = self.driver.chromium.launch_persistent_context(
                str(self.folder / "browser-profile"),
                headless=self.headless,
                executable_path=binary(),
                accept_downloads=True,
                timeout=25000,
                chromium_sandbox=not self.headless,
            )
            self.context.set_default_timeout(4500)
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        except Exception:
            self._close()
            raise

    def _stamp(self):
        page = self.page
        if page.is_closed():
            return None
        # Fingerprint actionable controls without collecting form values.
        state = page.evaluate("""() => [location.href,performance.timeOrigin,
          Array.from(document.querySelectorAll('a,button,input,select,textarea,[role]'))
          .slice(0,500).map(e=>[e.id,e.name,e.type,e.href,e.innerText?.slice(0,100),
          e.getAttribute('aria-label'),e.disabled])]""")
        return hashlib.sha256(repr((id(page), state)).encode()).hexdigest()

    def _observe(self):
        self.revision = self._stamp()
        url = urlsplit(self.page.url)
        self.origin = (
            f"{url.scheme}://{url.netloc}" if url.scheme in {"https", "http"} else "No website"
        )
        return self.origin + " · " + self.page.title()[:130]

    def _execute(self, kind, arg, stop, expected):
        if stop.is_set():
            return "Stopped."
        if kind == "browser_end":
            self._close()
            return "Browser closed."
        if not self.context:
            if kind != "browser_open":
                raise ValueError("Open a browser URL first.")
            self._start()
        if kind == "browser_tabs":
            self.pages = list(self.context.pages)
            return "\n".join(
                f"{i}. {p.title()[:120]} · {urlsplit(p.url).hostname}"
                for i, p in enumerate(self.pages, 1)
            )
        if kind == "browser_tab":
            if not arg.isdecimal() or not 1 <= int(arg) <= len(self.pages):
                raise ValueError("Run browser tabs first.")
            self.page = self.pages[int(arg) - 1]
            self.page.bring_to_front()
            return self._observe()
        if kind == "browser_open":
            url = public_url(arg)
            if self.page.is_closed() or self.page.url != "about:blank":
                self.page = self.context.new_page()
            self.page.goto(url, wait_until="domcontentloaded", timeout=20000)
            return self._observe()
        page = self.page
        if page.is_closed():
            raise ValueError("Use browser tabs to select an open page.")
        if kind == "browser_read":
            title = self._observe()
            body = page.locator("body").inner_text()[:6000]
            labels = page.evaluate("""() => Array.from(document.querySelectorAll(
              'button,a,label,select,[role=button]')).filter(e=>e.getClientRects().length)
              .slice(0,60).map(e=>e.getAttribute('aria-label')||e.innerText?.slice(0,80)).filter(Boolean)""")
            return title + "\nControls: " + " · ".join(labels) + "\n" + body
        if kind == "browser_table":
            self._observe()
            return page.locator("table").first.inner_text()[:8000]
        if kind == "browser_visual":
            if not expected or expected != self._stamp():
                raise ValueError("Page changed. Read it again.")
            self._observe()
            return page.screenshot(
                type="jpeg", quality=80, mask=[page.locator("input,textarea,[contenteditable]")]
            )
        if not expected or expected != self._stamp() or urlsplit(page.url).scheme != "https":
            raise ValueError("Page changed. Read the page again before acting.")
        if stop.is_set():
            return "Stopped."
        if kind in {"browser_fill", "browser_select"}:
            label, sep, value = arg.partition("|")
            field = page.get_by_label(label.strip(), exact=True)
            if not sep or not value.strip() or field.count() != 1:
                raise ValueError("Use one exact field label | value.")
            el = field.element_handle()
            meta = el.evaluate("""e=>[e.tagName,e.type,e.name,e.id,e.autocomplete,e.placeholder,
              e.getAttribute('aria-label')]""")
            if (
                meta[0] not in {"INPUT", "SELECT", "TEXTAREA"}
                or meta[1]
                not in {"text", "textarea", "search", "email", "tel", "number", "select-one"}
                or re.search(
                    r"pass(word|code)?|card|secret|token|otp|one.time|cvv|cc-|security.code|\bpin\b",
                    label + " " + " ".join(str(x) for x in meta),
                    re.I,
                )
            ):
                raise ValueError("Enter private or unsupported fields by hand.")
            if stop.is_set() or expected != self._stamp():
                return "Stopped. Check page."
            if kind == "browser_select":
                el.select_option(label=value.strip())
                ok = el.evaluate("e=>e.selectedOptions[0].label") == value.strip()
            else:
                el.fill(value.strip())
                ok = el.input_value() == value.strip()
            self._observe()
            return "Field verified." if ok else "Field result unverified."
        if kind not in {"browser_click", "browser_download"}:
            raise ValueError("Unsupported browser step.")
        node = page.get_by_role("button", name=arg, exact=True).or_(
            page.get_by_role("link", name=arg, exact=True)
        )
        if node.count() != 1:
            raise ValueError("Ambiguous or missing control. Read the page again.")
        el = node.element_handle()
        if stop.is_set() or expected != self._stamp():
            return "Stopped. Check page."
        if kind == "browser_download":
            with page.expect_download(timeout=15000) as event:
                el.click()
            item = event.value
            suffix = Path(item.suggested_filename).suffix.lower()
            if (
                suffix not in {".txt", ".csv", ".pdf", ".jpg", ".png", ".json", ".xlsx"}
                or stop.is_set()
            ):
                item.cancel()
                raise ValueError("Download type not supported or cancelled.")
            dest = self.folder / "downloads" / (uuid.uuid4().hex + suffix)
            dest.parent.mkdir(exist_ok=True, parents=True)
            item.save_as(dest)
            return f"Saved {dest} ({dest.stat().st_size} bytes)"
        el.click()
        page.wait_for_timeout(250)
        title = self._observe()
        return title + (
            "\nPage changed. Verify the intended result."
            if expected != self.revision
            else "\nNo confirmed change. Inspect before repeating."
        )
