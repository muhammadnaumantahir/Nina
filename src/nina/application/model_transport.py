"""Bounded asynchronous desktop transport. Redirects are never followed."""

import json

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkProxy, QNetworkReply, QNetworkRequest

MAX_RESPONSE = 2 * 1024 * 1024


class JsonTransport(QObject):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._network = QNetworkAccessManager(self)
        self._network.setProxy(QNetworkProxy(QNetworkProxy.ProxyType.NoProxy))
        self._active = None
        self.last_http_status = None
        self.last_timed_out = False
        self._body = bytearray()
        self._deadline = QTimer(self, singleShot=True)
        self._deadline.timeout.connect(self._timed_out)

    def request(self, url: str, headers=None, payload=None, timeout_ms=120_000) -> None:
        self.cancel()
        self.last_http_status = None
        self.last_timed_out = False
        req = QNetworkRequest(QUrl(url))
        req.setAttribute(
            QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        req.setRawHeader(b"Accept", b"application/json")
        for name, value in (headers or {}).items():
            req.setRawHeader(name.encode("ascii"), value.encode("utf-8"))
        if payload is None:
            reply = self._network.get(req)
        else:
            req.setHeader(QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json")
            reply = self._network.post(req, json.dumps(payload).encode("utf-8"))
        self._active = reply
        reply.setReadBufferSize(MAX_RESPONSE + 1)
        reply.readyRead.connect(lambda: self._consume(reply))
        reply.finished.connect(lambda: self._finished(reply))
        self._deadline.start(timeout_ms)

    def _consume(self, reply):
        if reply is not self._active:
            return
        self._body.extend(bytes(reply.read(MAX_RESPONSE + 1 - len(self._body))))
        if len(self._body) > MAX_RESPONSE:
            self.cancel()
            self.failed.emit("The provider response exceeded the 2 MiB limit.")

    def _timed_out(self):
        self.cancel()
        self.last_timed_out = True
        self.failed.emit("The provider timed out. Check the server or try a smaller model.")

    def cancel(self):
        self._deadline.stop()
        reply, self._active = self._active, None
        self._body.clear()
        if reply is not None:
            reply.abort()
            reply.deleteLater()

    def _finished(self, reply):
        if reply is not self._active:
            return
        self._consume(reply)
        if reply is not self._active:
            return
        self._active = None
        self._deadline.stop()
        raw = bytes(self._body)
        self._body.clear()
        status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute)
        self.last_http_status = status
        network_error = reply.error()
        reply.deleteLater()
        if status and 300 <= status < 400:
            self.failed.emit("The provider redirected this request. Use its canonical endpoint.")
        elif status in (401, 403):
            self.failed.emit("The provider rejected access. Check the key and model permissions.")
        elif status == 429:
            self.failed.emit("Provider rate limit reached. Try later or choose another model.")
        elif status == 404:
            self.failed.emit("Model or endpoint not found. Check the model and address.")
        elif network_error != QNetworkReply.NetworkError.NoError or (status and status >= 400):
            self.failed.emit("Provider request failed. Check the address and provider status.")
        else:
            try:
                body = json.loads(raw)
                if not isinstance(body, dict):
                    raise ValueError
            except ValueError:
                self.failed.emit("The provider returned an invalid JSON response.")
            else:
                self.done.emit(body)
