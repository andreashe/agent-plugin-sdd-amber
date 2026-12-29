"""Target ``kinesis``: one record per delivery; the session is the partition key, so one shard gets its records."""
from __future__ import annotations

import base64
from typing import Any, Mapping, Optional

from sdd_amber.notify import aws, config


def send(target: Mapping[str, Any], body: str, session: Optional[str], kind: str, env: Mapping[str, str],
         timeout: float) -> None:
    arn = config.text(target, "streamArn", env)
    region = aws.region_of(target, env, arn.split(":")[3] if arn.count(":") >= 5 else None)
    record = {"StreamARN": arn} if arn else {"StreamName": config.text(target, "streamName", env)}
    record.update({"Data": base64.b64encode(body.encode("utf-8")).decode("ascii"), "PartitionKey": session or "amber"})
    url = config.text(target, "endpoint", env) or "https://kinesis.%s.amazonaws.com" % region
    aws.json_call(url.rstrip("/") + "/", "kinesis", region, "Kinesis_20131202.PutRecord", "1.1", record, env, timeout)
