"""AWS without an SDK: access data and Signature Version 4 for the JSON services (D00133).

Access data is looked up in the order of the AWS tools: environment, container role, local AWS profile, machine role.
It is used for one request and never written to a file or into a message.
"""
from __future__ import annotations

import datetime
import hashlib
import hmac
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, Mapping, Optional
from urllib.parse import quote, urlsplit

from sdd_amber.notify import web
from sdd_amber.notify.config import NotifyError

METADATA = "http://169.254.169.254"
CONTAINER = "http://169.254.170.2"
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1", "169.254.170.2", "169.254.170.23")


class Credentials:
    def __init__(self, key: str, secret: str, token: Optional[str] = None) -> None:
        self.key, self.secret, self.token = key, secret, token


def _from_document(raw: bytes) -> Credentials:
    try:
        data = json.loads(raw.decode("utf-8"))
        return Credentials(data["AccessKeyId"], data["SecretAccessKey"], data.get("Token") or data.get("SessionToken"))
    except (ValueError, KeyError, TypeError, AttributeError):
        raise NotifyError("the source of the AWS credentials gave an unreadable answer")


def _container(env: Mapping[str, str], timeout: float) -> Optional[Credentials]:
    relative, full = env.get("AWS_CONTAINER_CREDENTIALS_RELATIVE_URI"), env.get("AWS_CONTAINER_CREDENTIALS_FULL_URI")
    if not relative and not full:
        return None
    url = CONTAINER + relative if relative else str(full)
    parts = urlsplit(url)
    if parts.scheme != "https" and parts.hostname not in LOCAL_HOSTS:
        raise NotifyError("AWS_CONTAINER_CREDENTIALS_FULL_URI must use https or a local address")
    token = env.get("AWS_CONTAINER_AUTHORIZATION_TOKEN")
    token_file = env.get("AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE")
    if token_file:
        try:
            token = Path(token_file).read_text(encoding="utf-8").strip()
        except OSError:
            raise NotifyError("AWS_CONTAINER_AUTHORIZATION_TOKEN_FILE cannot be read")
    return _from_document(web.call("GET", url, {"Authorization": token} if token else {}, None, timeout, proxy=False))


def _profile(env: Mapping[str, str], timeout: float) -> Optional[Credentials]:
    """A profile the user named in ``AWS_PROFILE``, also with single sign-on, through the AWS command line."""
    program = shutil.which("aws") if env.get("AWS_PROFILE") else None
    if not program:
        return None
    try:
        done = subprocess.run([program, "configure", "export-credentials", "--format", "process"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                              env=dict(env), timeout=max(timeout, 1.0))
    except (OSError, subprocess.SubprocessError):
        return None
    return _from_document(done.stdout) if done.returncode == 0 else None


def _machine(env: Mapping[str, str], timeout: float) -> Optional[Credentials]:
    """The role of the machine (EC2) or of the AgentCore session: version 2 of the metadata service."""
    if env.get("AWS_EC2_METADATA_DISABLED", "").lower() == "true":
        return None
    short, base = min(timeout, 1.0), METADATA + "/latest/meta-data/iam/security-credentials/"
    try:
        token = web.call("PUT", METADATA + "/latest/api/token", {"X-aws-ec2-metadata-token-ttl-seconds": "300"}, b"",
                         short, proxy=False).decode("ascii")
        headers = {"X-aws-ec2-metadata-token": token}
        role = web.call("GET", base, headers, None, short, proxy=False).decode("utf-8").split("\n")[0].strip()
        if not role:
            return None
        return _from_document(web.call("GET", base + quote(role), headers, None, short, proxy=False))
    except (NotifyError, UnicodeDecodeError):
        return None


def credentials(env: Mapping[str, str], timeout: float) -> Credentials:
    if env.get("AWS_ACCESS_KEY_ID") and env.get("AWS_SECRET_ACCESS_KEY"):
        return Credentials(env["AWS_ACCESS_KEY_ID"], env["AWS_SECRET_ACCESS_KEY"], env.get("AWS_SESSION_TOKEN"))
    for source in (_container, _profile, _machine):
        found = source(env, timeout)
        if found is not None:
            return found
    raise NotifyError("no AWS credentials found (environment, container role, AWS_PROFILE, machine role)")


def _hmac(key: bytes, text: str) -> bytes:
    return hmac.new(key, text.encode("utf-8"), hashlib.sha256).digest()


def sign(method: str, url: str, headers: Dict[str, str], body: bytes, service: str, region: str, creds: Credentials,
         now: Optional[datetime.datetime] = None) -> Dict[str, str]:
    """The headers plus ``X-Amz-Date`` and ``Authorization`` (Signature Version 4, address without a query)."""
    now = now or datetime.datetime.now(datetime.timezone.utc)
    stamp, day = now.strftime("%Y%m%dT%H%M%SZ"), now.strftime("%Y%m%d")
    parts = urlsplit(url)
    signed = dict(headers, **{"X-Amz-Date": stamp})
    if creds.token:
        signed["X-Amz-Security-Token"] = creds.token
    lower = {name.lower(): " ".join(value.split()) for name, value in signed.items()}
    lower["host"] = parts.netloc
    names = ";".join(sorted(lower))
    canonical = "\n".join([method, quote(parts.path or "/", safe="/-_.~"), "",
                           "".join("%s:%s\n" % (name, lower[name]) for name in sorted(lower)), names,
                           hashlib.sha256(body).hexdigest()])
    scope = "%s/%s/%s/aws4_request" % (day, region, service)
    to_sign = "\n".join(["AWS4-HMAC-SHA256", stamp, scope, hashlib.sha256(canonical.encode("utf-8")).hexdigest()])
    key = ("AWS4" + creds.secret).encode("utf-8")
    for part in (day, region, service, "aws4_request"):
        key = _hmac(key, part)
    signature = hmac.new(key, to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    signed["Authorization"] = "AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s" % (
        creds.key, scope, names, signature)
    return signed


def region_of(target: Mapping[str, Any], env: Mapping[str, str], from_address: Optional[str] = None) -> str:
    region = target.get("region") or from_address or env.get("AWS_REGION") or env.get("AWS_DEFAULT_REGION")
    if not region:
        raise NotifyError("no AWS region: set region in the target or AWS_REGION")
    return str(region)


def json_call(url: str, service: str, region: str, operation: str, version: str, body: Dict[str, Any],
              env: Mapping[str, str], timeout: float) -> bytes:
    data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/x-amz-json-" + version, "X-Amz-Target": operation}
    signed = sign("POST", url, headers, data, service, region, credentials(env, timeout))
    return web.call("POST", url, signed, data, timeout)
