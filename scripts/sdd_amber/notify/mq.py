"""Target ``mq`` (Amazon MQ): ActiveMQ over STOMP, RabbitMQ over its management interface."""
from __future__ import annotations

import base64
import json
import socket
import ssl
from typing import Any, Mapping, Optional, Tuple
from urllib.parse import quote, urlsplit

from sdd_amber.notify import config, web
from sdd_amber.notify.config import NotifyError


def _escape(value: str) -> str:
    for plain, code in (("\\", "\\\\"), ("\r", "\\r"), ("\n", "\\n"), (":", "\\c")):
        value = value.replace(plain, code)
    return value


def _frame(command: str, headers: Mapping[str, str], body: str = "", escape: bool = True) -> bytes:
    lines = [command] + ["%s:%s" % (k, _escape(v) if escape else v) for k, v in headers.items()]
    return ("\n".join(lines) + "\n\n" + body).encode("utf-8") + b"\x00"


def _expect(connection: socket.socket, wanted: str) -> None:
    """Read one frame; ``ERROR``, a closed connection or another command is a failure."""
    data = b""
    while b"\x00" not in data:
        part = connection.recv(4096)
        if not part or len(data) > 65536:
            raise NotifyError("the broker closed the connection")
        data += part
    command = data.lstrip(b"\r\n").split(b"\n", 1)[0].strip().decode("ascii", errors="replace")
    if command != wanted:
        raise NotifyError("the broker refused the %s" % ("login" if wanted == "CONNECTED" else "message"))


def _login(target: Mapping[str, Any], env: Mapping[str, str]) -> Tuple[str, str]:
    return config.text(target, "username", env), config.text(target, "password", env)


def _talk(connection: socket.socket, host: str, login: Tuple[str, str], destination: str, body: str) -> None:
    headers = {"accept-version": "1.2", "host": host, "heart-beat": "0,0"}
    if login[0]:
        headers.update({"login": login[0], "passcode": login[1]})
    connection.sendall(_frame("CONNECT", headers, escape=False))   # STOMP does not escape this frame
    _expect(connection, "CONNECTED")
    # no content-length: ActiveMQ then stores a text message instead of a bytes message
    connection.sendall(_frame("SEND", {"destination": destination, "content-type": "application/json",
                                       "persistent": "true", "receipt": "amber-1"}, body))
    _expect(connection, "RECEIPT")
    connection.sendall(_frame("DISCONNECT", {}))


def _activemq(target: Mapping[str, Any], body: str, env: Mapping[str, str], timeout: float) -> None:
    parts = urlsplit(config.text(target, "url", env))
    host, secure = parts.hostname, parts.scheme == "stomp+ssl"
    if parts.scheme not in ("stomp+ssl", "stomp") or not host:
        raise NotifyError("the url of an ActiveMQ target must start with stomp+ssl:// or stomp://")
    login, destination = _login(target, env), config.text(target, "destination", env)
    if any(char in login[0] + login[1] for char in "\r\n\0"):
        raise NotifyError("the login contains a line break")
    try:
        with socket.create_connection((host, parts.port or (61614 if secure else 61613)), timeout) as plain:
            if not secure:
                _talk(plain, host, login, destination, body)
                return
            with ssl.create_default_context().wrap_socket(plain, server_hostname=host) as connection:
                _talk(connection, host, login, destination, body)
    except OSError as exc:   # includes TLS errors and time limits
        raise NotifyError("no connection (%s)" % type(exc).__name__)


def _rabbitmq(target: Mapping[str, Any], body: str, env: Mapping[str, str], timeout: float) -> None:
    url = "%s/api/exchanges/%s/%s/publish" % (
        config.text(target, "url", env).rstrip("/"), quote(config.text(target, "vhost", env, "/"), safe=""),
        quote(config.text(target, "exchange", env, "amq.default"), safe=""))
    login = base64.b64encode(":".join(_login(target, env)).encode("utf-8")).decode("ascii")
    message = {"properties": {"content_type": "application/json", "delivery_mode": 2},
               "routing_key": config.text(target, "routingKey", env), "payload": body, "payload_encoding": "string"}
    answer = web.call("POST", url, {"Content-Type": "application/json", "Authorization": "Basic " + login},
                      json.dumps(message, ensure_ascii=False).encode("utf-8"), timeout)
    try:
        routed = json.loads(answer.decode("utf-8")).get("routed")
    except (ValueError, AttributeError):
        routed = None
    if routed is not True:
        raise NotifyError("the broker found no queue for the routing key")


def send(target: Mapping[str, Any], body: str, session: Optional[str], kind: str, env: Mapping[str, str],
         timeout: float) -> None:
    (_rabbitmq if target.get("engine") == "rabbitmq" else _activemq)(target, body, env, timeout)
