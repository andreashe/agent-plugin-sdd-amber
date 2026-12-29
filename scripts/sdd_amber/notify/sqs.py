"""Target ``sqs``: one message per delivery. A queue name ending in ``.fifo`` gets a group and a deduplication ID."""
from __future__ import annotations

import hashlib
import re
from typing import Any, Mapping, Optional
from urllib.parse import urlsplit

from sdd_amber.notify import aws, config


def send(target: Mapping[str, Any], body: str, session: Optional[str], kind: str, env: Mapping[str, str],
         timeout: float) -> None:
    queue = config.text(target, "queueUrl", env)
    parts = urlsplit(queue)
    found = re.match(r"sqs\.([a-z0-9-]+)\.", parts.hostname or "")
    message = {"QueueUrl": queue, "MessageBody": body}
    if queue.endswith(".fifo"):
        message["MessageGroupId"] = (session or "amber")[:128]
        message["MessageDeduplicationId"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
    region = aws.region_of(target, env, found.group(1) if found else None)
    aws.json_call("%s://%s/" % (parts.scheme, parts.netloc), "sqs", region, "AmazonSQS.SendMessage", "1.0", message,
                  env, timeout)
