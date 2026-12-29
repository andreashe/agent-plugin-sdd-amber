"""A small caller for the deployed runtime (boto3 ``bedrock-agentcore``). Also the end-to-end test script.

    python client.py --arn <runtime-arn> submit "Members may pause their membership"
    python client.py --arn <arn> resolve          # runs the skill; prints open questions afterwards
    python client.py --arn <arn> questions        # shows them and asks for answers on the command line
    python client.py --arn <arn> implement        # starts the run and polls `progress` until it ends
    python client.py --arn <arn> --session <id> request                              # the questions as request.json
    python client.py --arn <arn> --session <id> respond '{"Q1": {"keys": ["a"]}}'    # answers for it
    python client.py --arn <arn> --session <id> stop                                 # ends the session
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid


class Client:
    def __init__(self, arn, region=None, session_id=None, boto_client=None):
        if boto_client is None:
            import boto3                                          # imported late: not needed by the tests
            boto_client = boto3.client("bedrock-agentcore", region_name=region)
        self.arn, self.api = arn, boto_client
        self.session_id = session_id or str(uuid.uuid4())         # 36 characters; the API demands 33 to 256
        assert 33 <= len(self.session_id) <= 256, "runtimeSessionId must have 33 to 256 characters"

    def invoke(self, action, args=None, answers=None, model=None, project=None):
        request = {"schema": "sdd-amber/agentcore-request", "schemaVersion": 1, "action": action,
                   "args": args or {}, "answers": answers, "model": model, "project": project}
        reply = self.api.invoke_agent_runtime(agentRuntimeArn=self.arn, runtimeSessionId=self.session_id,
                                              payload=json.dumps(request).encode("utf-8"))
        body = reply["response"].read().decode("utf-8")
        if "text/event-stream" in str(reply.get("contentType")):
            body = [line[6:] for line in body.splitlines() if line.startswith("data: ")][-1]
        return json.loads(body)

    def stop(self):
        """End the session from outside. Needs exactly these two values; unpushed work in the container is lost."""
        return self.api.stop_runtime_session(agentRuntimeArn=self.arn, runtimeSessionId=self.session_id)


def show_questions(response):
    for q in (response.get("result") or {}).get("questions", []):
        if q.get("answerState", "unanswered") != "unanswered":
            continue
        print("%s  %s  (%s)" % (q["id"], q["title"], q.get("select", "one")))
        for option in q.get("options", []):
            print("   %s) %s" % (option["key"], option["label"]))


def ask_answers(response, read=input):
    answers = []
    for q in (response.get("result") or {}).get("questions", []):
        if q.get("answerState", "unanswered") != "unanswered":
            continue
        reply = read("%s answer (keys like a or a,c; empty = skip): " % q["id"]).strip()
        if reply:
            answers.append({"question": q["id"], "keys": [k.strip() for k in reply.split(",")]})
    return answers


def poll(client, interval=30, out=print, sleep=time.sleep, limit=10000):
    """Poll `progress` until the run is no longer running; prints phase, percentage and estimated finish."""
    for _ in range(limit):
        response = client.invoke("progress")
        progress = response.get("progress") or {}
        run = progress.get("run") or {}
        estimate = progress.get("estimate") or {}
        out("%s %s%% phase=%s finish=%s" % (run.get("state", "no run"), (progress.get("percent") or {}).get("steps", 0),
                                            (progress.get("current") or {}).get("phase", "-") if isinstance(
                                                progress.get("current"), dict) else "-", estimate.get("finishAt", "unknown")))
        busy = ((response.get("result") or {}).get("agentcore") or {}).get("running")
        if run.get("state") != "running" and not busy:
            return response
        sleep(interval)
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--arn", required=True)
    parser.add_argument("--region")
    parser.add_argument("--session")
    parser.add_argument("command", choices=["submit", "resolve", "questions", "implement", "progress", "status",
                                            "request", "respond", "stop"])
    parser.add_argument("text", nargs="?")
    args = parser.parse_args(argv)
    if args.command == "stop" and not args.session:
        parser.error("stop needs --session")
    client = Client(args.arn, args.region, args.session)
    print("session:", client.session_id)
    if args.command == "stop":
        client.stop()
        print("session stopped")
        return 0
    if args.command == "submit":
        response = client.invoke("submit", {"text": args.text})
    elif args.command == "questions":
        response = client.invoke("questions")
        show_questions(response)
        answers = ask_answers(response)
        if answers:
            response = client.invoke("answer", {"answers": answers})
    elif args.command == "respond":
        response = client.invoke("respond", {"answers": json.loads(args.text or "{}")})
    elif args.command == "implement":
        response = client.invoke("implement")
        if response["ok"]:
            response = poll(client) or response
    else:
        response = client.invoke(args.command)
    if args.command in ("request", "respond"):
        print(json.dumps(response.get("result"), indent=2, ensure_ascii=False))
    print(json.dumps({k: response[k] for k in ("action", "ok", "error")}, indent=2))
    print("nextAction:", json.dumps(((response.get("status") or {}).get("nextAction"))))
    return 0 if response["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
