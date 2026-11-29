# Copyright (C) 2026
# SPDX-License-Identifier: BSD-2-Clause

import base64
import hashlib
import os
import socket
import ssl
import struct
from urllib.parse import urlsplit


GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
MAX_FRAME_SIZE = 16 * 1024 * 1024


class WebSocketError(Exception):
    pass


class WebSocketClosed(WebSocketError):
    def __init__(self, payload: bytes = b""):
        if len(payload) >= 2:
            message = payload[2:].decode("utf-8", "replace")
            code = struct.unpack("!H", payload[:2])[0]
            super().__init__(f"WebSocket closed with code {code}: {message}")
        else:
            super().__init__("WebSocket closed")


class WebSocket:
    def __init__(self, sock: socket.socket):
        self.sock = sock
        self.buffer = bytearray()
        self.fragment_opcode = None
        self.fragment_payload = bytearray()
        self.closed = False

    @classmethod
    def connect(
        cls,
        url: str,
        timeout: float,
        subprotocol: str,
    ):
        parsed = urlsplit(url)
        if parsed.scheme not in ("ws", "wss") or not parsed.hostname:
            raise WebSocketError("WebSocket URL must use ws:// or wss://")
        try:
            port = parsed.port or (443 if parsed.scheme == "wss" else 80)
        except ValueError as exc:
            raise WebSocketError("WebSocket URL contains an invalid port") from exc
        raw = socket.create_connection((parsed.hostname, port), timeout=timeout)
        if parsed.scheme == "wss":
            context = ssl.create_default_context()
            try:
                connection = context.wrap_socket(raw, server_hostname=parsed.hostname)
            except Exception:
                raw.close()
                raise
        else:
            connection = raw
        connection.settimeout(timeout)
        nonce = base64.b64encode(os.urandom(16)).decode("ascii")
        host = parsed.hostname
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        if (
            (parsed.scheme == "wss" and port != 443)
            or (parsed.scheme == "ws" and port != 80)
        ):
            host = f"{host}:{port}"
        target = parsed.path or "/"
        if parsed.query:
            target += "?" + parsed.query
        request = "\r\n".join(
            [
                f"GET {target} HTTP/1.1",
                f"Host: {host}",
                "Upgrade: websocket",
                "Connection: Upgrade",
                f"Sec-WebSocket-Key: {nonce}",
                "Sec-WebSocket-Version: 13",
                f"Sec-WebSocket-Protocol: {subprotocol}",
                "User-Agent: OPNsense-Speedtest/1.0",
                "",
                "",
            ]
        ).encode("ascii")
        try:
            connection.sendall(request)
            header, remainder = cls._read_http_header(connection)
            lines = header.decode("iso-8859-1").split("\r\n")
            if not lines[0].startswith("HTTP/1.1 101"):
                raise WebSocketError(f"WebSocket upgrade failed: {lines[0]}")
            headers = {}
            for line in lines[1:]:
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            expected = base64.b64encode(
                hashlib.sha1((nonce + GUID).encode("ascii")).digest()
            ).decode("ascii")
            if headers.get("sec-websocket-accept") != expected:
                raise WebSocketError("WebSocket upgrade returned an invalid accept key")
            accepted = headers.get("sec-websocket-protocol", "")
            if accepted != subprotocol:
                raise WebSocketError("WebSocket server did not select the NDT7 subprotocol")
            websocket = cls(connection)
            websocket.buffer.extend(remainder)
            return websocket
        except Exception:
            connection.close()
            raise

    @staticmethod
    def _read_http_header(sock: socket.socket):
        data = bytearray()
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(4096)
            if not chunk:
                raise WebSocketError("WebSocket server closed during upgrade")
            data.extend(chunk)
            if len(data) > 65536:
                raise WebSocketError("WebSocket upgrade headers are too large")
        header, remainder = bytes(data).split(b"\r\n\r\n", 1)
        return header + b"\r\n\r\n", remainder

    def settimeout(self, timeout: float) -> None:
        self.sock.settimeout(timeout)

    def fileno(self) -> int:
        return self.sock.fileno()

    def pending(self) -> int:
        pending = getattr(self.sock, "pending", None)
        return pending() if pending is not None else 0

    def _read_exact(self, length: int) -> bytes:
        data = bytearray()
        if self.buffer:
            consumed = min(length, len(self.buffer))
            data.extend(self.buffer[:consumed])
            del self.buffer[:consumed]
        while len(data) < length:
            chunk = self.sock.recv(length - len(data))
            if not chunk:
                raise WebSocketClosed()
            data.extend(chunk)
        return bytes(data)

    def _read_frame(self):
        header = self._read_exact(2)
        first, second = header
        final = bool(first & 0x80)
        opcode = first & 0x0F
        masked = bool(second & 0x80)
        length = second & 0x7F
        if length == 126:
            length = struct.unpack("!H", self._read_exact(2))[0]
        elif length == 127:
            length = struct.unpack("!Q", self._read_exact(8))[0]
        if length > MAX_FRAME_SIZE:
            raise WebSocketError("WebSocket frame exceeds the configured limit")
        mask = self._read_exact(4) if masked else b""
        payload = self._read_exact(length)
        if mask:
            payload = self._mask(payload, mask)
        return final, opcode, payload

    @staticmethod
    def _mask(payload: bytes, mask: bytes) -> bytes:
        if not payload:
            return b""
        repeated = (mask * ((len(payload) + 3) // 4))[: len(payload)]
        return (
            int.from_bytes(payload, "little")
            ^ int.from_bytes(repeated, "little")
        ).to_bytes(len(payload), "little")

    def receive(self):
        while True:
            final, opcode, payload = self._read_frame()
            if opcode == 0x8:
                self._send_frame(0x8, payload)
                self.closed = True
                raise WebSocketClosed(payload)
            if opcode == 0x9:
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:
                continue
            if opcode == 0x0:
                if self.fragment_opcode is None:
                    raise WebSocketError("Unexpected WebSocket continuation frame")
                if len(self.fragment_payload) + len(payload) > MAX_FRAME_SIZE:
                    raise WebSocketError("WebSocket message exceeds the configured limit")
                self.fragment_payload.extend(payload)
                if final:
                    opcode = self.fragment_opcode
                    payload = bytes(self.fragment_payload)
                    self.fragment_opcode = None
                    self.fragment_payload.clear()
                    return opcode, payload
                continue
            if opcode not in (0x1, 0x2):
                raise WebSocketError(f"Unsupported WebSocket opcode {opcode}")
            if final:
                return opcode, payload
            if len(payload) > MAX_FRAME_SIZE:
                raise WebSocketError("WebSocket message exceeds the configured limit")
            self.fragment_opcode = opcode
            self.fragment_payload[:] = payload

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        if self.closed:
            raise WebSocketClosed()
        length = len(payload)
        if length <= 125:
            header = bytes((0x80 | opcode, 0x80 | length))
        elif length <= 65535:
            header = bytes((0x80 | opcode, 0x80 | 126)) + struct.pack("!H", length)
        else:
            header = bytes((0x80 | opcode, 0x80 | 127)) + struct.pack("!Q", length)
        mask = os.urandom(4)
        self.sock.sendall(header + mask + self._mask(payload, mask))

    def send_binary(self, payload: bytes) -> None:
        self._send_frame(0x2, payload)

    def close(self) -> None:
        if not self.closed:
            try:
                self._send_frame(0x8, b"")
            except (OSError, WebSocketError):
                pass
        self.closed = True
        self.sock.close()
