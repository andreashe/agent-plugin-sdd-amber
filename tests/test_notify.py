"""Delivery of changed documents to other systems (area notify). Only servers on this machine, no real credentials."""
import base64
import contextlib
import datetime
import http.server
import json
import os
import re
import socketserver
import threading
import time
import unittest
from unittest import mock

from helpers import ROOT, ProjectTestCase, read, run_cli, write

from sdd_amber.blueprint.config import notification_issues
from sdd_amber.hooks import dispatch
from sdd_amber.machine import validator
from sdd_amber.notify import aws, config as targets_mod, documents, mq, publish, session
from sdd_amber.platform import trust

SESSION = "session-0123456789-0123456789-0123456789"
FAKE_ENV = {"AWS_ACCESS_KEY_ID": "AKIDEXAMPLE", "AWS_SECRET_ACCESS_KEY": "example-secret", "AWS_REGION": "eu-central-1"}


class _Handler(http.server.BaseHTTPRequestHandler):
    def _any(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        self.server.seen.append((self.command, self.path, dict(self.headers), body))
        code, answer, headers = self.server.answer(self.command, self.path)
        self.send_response(code)
        for name, value in headers.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(answer)))
        self.end_headers()
        self.wfile.write(answer)

    do_GET = do_PUT = do_POST = do_PATCH = _any

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def web_server(answer=lambda method, path: (200, b"{}", {})):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.seen, server.answer = [], answer
    server.handle_error = lambda *args: None   # a client that gave up is part of the tests
    server.url = "http://127.0.0.1:%d" % server.server_address[1]
    threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()


class NotifyCase(ProjectTestCase):
    def setUp(self):
        super().setUp()
        self.make_blueprint()
        clean = {k: v for k, v in os.environ.items() if not k.startswith("AWS_") and k != "AGENT_ENV"}
        patcher = mock.patch.dict(os.environ, dict(clean, AWS_EC2_METADATA_DISABLED="true"), clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def rest(self, url, **extra):
        return dict({"name": "web", "type": "rest", "enabled": True, "send": ["status"],
                     "url": url + "/sessions/{runtimeSessionId}/{type}"}, **extra)

    def configure(self, *targets, **options):
        data = self.config()
        data["notifications"] = list(targets)
        self.save_config(data)
        if options.get("trusted", True):
            trust.store_trust(self.root, self.config())

    def document(self, rel, content):
        write(self.root / ".amber" / rel, json.dumps(content))

    def deliver(self, env=None, **options):
        return publish.publish(self.root, self.config(), env={} if env is None else env, **options)


class SelectionTests(NotifyCase):
    def test_switch_is_off_by_default(self):
        """[notify-1] A target without the switch, or switched off, receives nothing; each has its own document list."""
        self.document("status.json", {"a": 1})
        self.document("progress.json", {"b": 1})
        with web_server() as server:
            silent = self.rest(server.url, name="silent")
            del silent["enabled"]
            self.configure(silent, self.rest(server.url, name="off", enabled=False),
                           self.rest(server.url, name="both", send=["status", "progress"]))
            self.assertEqual([r["target"] for r in self.deliver()], ["both"])
            self.assertEqual(sorted(path for _, path, _, _ in server.seen),
                             ["/sessions/none/progress", "/sessions/none/status"])

    def test_environment_conditions(self):
        """[notify-3] whenEnv must match completely, `*` is any value, a list is one of them, unlessEnv excludes."""
        met = targets_mod.conditions_met
        cloud = {"whenEnv": {"AGENT_ENV": "agentcore"}}
        self.assertTrue(met(cloud, {"AGENT_ENV": "agentcore"}))
        self.assertFalse(met(cloud, {"AGENT_ENV": "local"}))
        self.assertFalse(met(cloud, {}))
        self.assertTrue(met({"whenEnv": {"A": "*"}}, {"A": "x"}))
        self.assertFalse(met({"whenEnv": {"A": "*"}}, {}))
        self.assertTrue(met({"whenEnv": {"A": ["x", "y"]}}, {"A": "y"}))
        self.assertFalse(met({"whenEnv": {"A": "x", "B": "y"}}, {"A": "x"}))
        self.assertTrue(met({"unlessEnv": {"AGENT_ENV": "*"}}, {}))
        self.assertFalse(met({"unlessEnv": {"AGENT_ENV": "*"}}, {"AGENT_ENV": "agentcore"}))
        self.assertTrue(met({}, {}))

    def test_every_document_kind(self):
        """[notify-6] The eight kinds map to the generated files; of the log only new lines are sent."""
        for rel in list(documents.FILES.values()) + [".state/last-run/resolve.json", ".state/implement-state.json",
                                                     "rebuild-state.json"]:
            self.document(rel, {"file": rel})
        log = self.root / ".amber" / ".state" / "log.jsonl"
        write(log, '{"n": 1}\n{"n": 2}\nhalf')
        items = documents.changed(self.root, targets_mod.KINDS, {})
        self.assertEqual({i.kind for i in items}, set(targets_mod.KINDS))
        self.assertEqual(len([i for i in items if i.kind == "run-state"]), 2)
        entries = [i for i in items if i.kind == "log"][0]
        self.assertEqual(entries.content, {"entries": [{"n": 1}, {"n": 2}]})
        write(log, '{"n": 1}\n{"n": 2}\n{"n": 3}\n')
        self.assertEqual(documents.changed(self.root, ["log"], {"log": entries.mark})[0].content,
                         {"entries": [{"n": 3}]})
        schema = json.loads(read(ROOT / "templates/schemas/amber.schema.json"))
        self.assertEqual(schema["properties"]["notifications"]["items"]["properties"]["send"]["items"]["enum"],
                         list(targets_mod.KINDS))


class ChangeTests(NotifyCase):
    def test_only_changes_are_delivered(self):
        """[notify-2] The same content, also with a new generation time, is not delivered again."""
        with web_server() as server:
            self.configure(self.rest(server.url))
            self.document("status.json", {"generatedAt": "1", "a": 1})
            self.assertEqual(self.deliver()[0]["result"], "ok")
            self.document("status.json", {"generatedAt": "2", "a": 1})
            self.assertEqual(self.deliver(), [])
            self.document("status.json", {"generatedAt": "3", "a": 2})
            self.assertEqual(len(self.deliver()), 1)
            self.assertEqual(len(server.seen), 2)

    def test_commands_and_hooks_deliver(self):
        """[notify-2][hooks-71] A command that changes a document and a hook deliver without a further call; the guard never."""
        with web_server() as server:
            self.configure(self.rest(server.url, send=["inbox"]))
            code, _, _ = run_cli(["inbox", "add", "--text", "A wish"], self.root)
            self.assertEqual(code, 0)
            run_cli(["inbox", "status", "--json"], self.root)
            count = len(server.seen)
            self.assertGreaterEqual(count, 1)
            write(self.root / ".amber" / "inbox" / "second.md", "Another wish\n")
            hook = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(self.root)})
            with mock.patch.object(dispatch, "read_stdin", return_value=hook), \
                    mock.patch.object(dispatch, "emit", return_value=0):
                write(self.root / ".amber" / "inbox" / "status.json", '{"changed": true}')
                dispatch.main(["pre-tool"])
                self.assertEqual(len(server.seen), count)
                dispatch.main(["session-start"])
            self.assertEqual(len(server.seen), count + 1)

    def test_new_session_and_new_address_repeat_everything(self):
        """[notify-7] The session is in every message, null without one; a new one or a new address sends all again."""
        self.document("status.json", {"a": 1})
        with web_server() as server:
            self.configure(self.rest(server.url))
            self.deliver()
            session.store(self.root, SESSION)
            self.deliver()
            self.assertEqual([json.loads(b)["runtimeSessionId"] for _, _, _, b in server.seen], [None, SESSION])
            self.configure(self.rest(server.url + "/v2"))
            self.assertEqual(len(self.deliver()), 1)

    def test_trust_is_needed(self):
        """[notify-4][api-71] Nothing is sent before trust; a changed target needs trust again; without targets the
        hash is the one of the commands."""
        self.document("status.json", {"a": 1})
        with web_server() as server:
            before = trust.compute_hash(self.config())
            self.configure(self.rest(server.url, enabled=False), trusted=False)
            self.assertEqual(trust.compute_hash(self.config()), before)
            self.configure(self.rest(server.url), trusted=False)
            self.assertEqual(self.deliver(), [])
            code, _, err = run_cli(["notify", "send"], self.root)
            self.assertEqual((code, "trust" in err), (1, True))
            self.assertEqual(server.seen, [])
            code, out, _ = run_cli(["trust"], self.root)
            self.assertIn(server.url, out)
            self.assertEqual(len(server.seen), 1)
            self.configure(self.rest(server.url, name="other"), trusted=False)
            self.assertEqual(self.deliver(), [])


class FailureTests(NotifyCase):
    def test_failure_is_recorded_and_repeated(self):
        """[notify-5] A failed delivery waits longer each time, is repeated, and is recorded without the secret."""
        self.document("status.json", {"a": 1})
        broken = [True]
        with web_server(lambda m, p: (503 if broken[0] else 200, b"", {})) as server:
            self.configure(self.rest(server.url, headers={"Authorization": "Bearer ${TOKEN}"}))
            env = {"TOKEN": "very-secret"}
            self.assertEqual(self.deliver(env)[0]["error"], "HTTP status 503")
            self.assertEqual(self.deliver(env), [])
            state = publish.load_state(self.root)["web"]
            self.assertEqual((state["failures"], state["sent"]), (1, {}))
            self.assertNotIn("very-secret", read(publish.state_path(self.root)))
            self.assertEqual(validator.validate_named(json.loads(read(publish.state_path(self.root))), "notify-state"),
                             [])
            with mock.patch.object(publish.time, "time", return_value=time.time() + 6):
                self.deliver(env)
            again = publish.load_state(self.root)["web"]
            self.assertEqual(again["failures"], 2)
            broken[0] = False
            with mock.patch.object(publish.time, "time", return_value=time.time() + 400):
                self.assertEqual(self.deliver(env)[0]["result"], "ok")
            self.assertIsNone(publish.load_state(self.root)["web"]["lastError"])

    def test_command_result_is_unchanged(self):
        """[notify-5] A receiver that cannot be reached changes neither output nor exit code."""
        code, plain, _ = run_cli(["index"], self.root)
        self.configure({"name": "gone", "type": "rest", "enabled": True, "send": ["status"], "timeoutSeconds": 1,
                        "url": "http://127.0.0.1:1/{runtimeSessionId}/{type}"})
        run_cli(["status", "--write"], self.root)
        self.assertEqual(run_cli(["index"], self.root), (code, plain, ""))
        self.assertIn("gone", publish.load_state(self.root))

    def test_time_limits(self):
        """[notify-13] A slow receiver is given up after the target's limit, and a hook's budget covers all targets."""
        self.document("status.json", {"a": 1})

        def slow(method, path):
            time.sleep(1.5)
            return 200, b"", {}
        with web_server(slow) as server:
            self.configure(self.rest(server.url, timeoutSeconds=0.3))
            start = time.monotonic()
            self.assertEqual(self.deliver()[0]["result"], "failed")
            self.assertLess(time.monotonic() - start, 1.4)
            self.configure(*[self.rest(server.url, name="t%d" % n) for n in range(4)])
            start = time.monotonic()
            self.deliver(budget=0.4)
            self.assertLess(time.monotonic() - start, 1.4)
        self.assertEqual(publish.HOOK_SECONDS, 3.0)

    def test_settings_are_checked(self):
        """[notify-8] Written-down secrets, missing values and double names are validation errors."""
        base = {"enabled": False, "send": ["status"]}
        bad = [dict(base, name="a", type="mq", engine="activemq", url="stomp://x", destination="/queue/q",
                    password="plain"),
               dict(base, name="b", type="rest", url="https://x/{runtimeSessionId}/{type}",
                    headers={"Authorization": "Bearer plain"}),
               dict(base, name="c", type="rest", url="https://x/status"), dict(base, name="d", type="sqs"),
               dict(base, name="e", type="kinesis"), dict(base, name="f", type="mq", engine="rabbitmq", url="https://x")]
        for target in bad:
            self.configure(target, trusted=False)
            self.assertIn("config-notification", self.validate_codes()[1], target["name"])
        self.configure(dict(base, name="a", type="sqs", queueUrl="u"), dict(base, name="a", type="sqs", queueUrl="u"),
                       trusted=False)
        self.assertIn("config-notification", self.validate_codes()[1])
        for wrong in ({"send": ["nonsense"]}, {"type": "smtp"}, {"passwort": "x"}):
            self.configure(dict(base, name="a", type="sqs", queueUrl="u", **wrong) if "type" not in wrong else
                           dict(base, name="a", **wrong), trusted=False)
            self.assertIn("config-type", self.validate_codes()[1], wrong)

    def test_missing_variable(self):
        """[notify-8] `${NAME}` is replaced from the environment; a missing variable fails the delivery by name."""
        self.document("status.json", {"a": 1})
        with web_server() as server:
            self.configure(self.rest("${BASE}", headers={"X-Api-Key": "${KEY}"}))
            self.assertEqual(self.deliver({"BASE": server.url})[0]["error"], "environment variable KEY is not set")
            self.assertEqual(self.deliver({"BASE": server.url, "KEY": "k1"}, force=True)[0]["result"], "ok")
            self.assertEqual(server.seen[0][2]["X-Api-Key"], "k1")


class MessageTests(NotifyCase):
    def test_wrapper(self):
        """[notify-F2][notify-9] One wrapper with every changed document for a queue, one request each for REST."""
        self.document("status.json", {"a": 1})
        self.document("progress.json", {"b": 1})
        session.store(self.root, SESSION)
        items = documents.changed(self.root, ["status", "progress"], {})
        together = publish.deliveries({"type": "sqs"}, items, SESSION)
        self.assertEqual(len(together), 1)
        document = together[0].document
        self.assertEqual(list(document), ["type", "version", "runtimeSessionId", "time", "messages"])
        self.assertEqual((document["type"], document["version"], document["runtimeSessionId"]), ("amber", 1, SESSION))
        self.assertEqual([(m["type"], m["content"]) for m in document["messages"]],
                         [("status", {"a": 1}), ("progress", {"b": 1})])
        self.assertEqual(validator.validate_named(document, "notification"), [])
        self.assertEqual([len(d.document["messages"]) for d in publish.deliveries({"type": "rest"}, items, None)], [1, 1])

    def test_size_limit(self):
        """[notify-10] Above the limit one message per document; a too large document is only announced."""
        self.document("status.json", {"a": "x" * 900})
        self.document("progress.json", {"b": "y" * 5000})
        items = documents.changed(self.root, ["status", "progress"], {})
        first, second = publish.deliveries({"type": "sqs", "maxBytes": 2000}, items, None)
        self.assertEqual(first.document["messages"][0]["content"], {"a": "x" * 900})
        message = second.document["messages"][0]
        self.assertIsNone(message["content"])
        self.assertEqual((message["omitted"]["reason"], message["omitted"]["file"]), ("too-large", ".amber/progress.json"))
        self.assertEqual(validator.validate_named(second.document, "notification"), [])


class TargetTests(NotifyCase):
    def test_rest(self):
        """[notify-F1][notify-F4] PUT to an address with session and kind; a redirect is not followed."""
        self.document("status.json", {"a": 1})
        session.store(self.root, SESSION)
        with web_server() as server:
            self.configure(self.rest(server.url))
            self.deliver()
            method, path, headers, body = server.seen[0]
            self.assertEqual((method, path), ("PUT", "/sessions/%s/status" % SESSION))
            self.assertIn("application/json", headers["Content-Type"])
            self.assertEqual(json.loads(body)["messages"][0]["type"], "status")
        with web_server() as other, web_server(lambda m, p: (307, b"", {"Location": other.url})) as server:
            self.configure(self.rest(server.url))
            self.assertEqual(self.deliver()[0]["error"], "HTTP status 307")
            self.assertEqual(other.seen, [])

    def test_sqs(self):
        """[notify-F1] SendMessage with a signature; a FIFO queue gets the session as group."""
        self.document("status.json", {"a": 1})
        session.store(self.root, SESSION)
        with web_server() as server:
            for name, queue in (("plain", "/123456789012/amber"), ("fifo", "/123456789012/amber.fifo")):
                self.configure({"name": name, "type": "sqs", "enabled": True, "send": ["status"],
                                "queueUrl": server.url + queue})
                self.assertEqual(self.deliver(FAKE_ENV)[0]["error"], None)
            (_, path, headers, body), (_, _, _, fifo) = server.seen
        self.assertEqual((path, headers["X-Amz-Target"]), ("/", "AmazonSQS.SendMessage"))
        self.assertRegex(headers["Authorization"], r"^AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/\d{8}/eu-central-1/sqs/")
        sent = json.loads(body)
        self.assertNotIn("MessageGroupId", sent)
        self.assertEqual(json.loads(sent["MessageBody"])["type"], "amber")
        self.assertEqual(json.loads(fifo)["MessageGroupId"], SESSION)
        self.assertTrue(json.loads(fifo)["MessageDeduplicationId"])

    def test_kinesis(self):
        """[notify-F1] PutRecord with base64 data and the session as partition key."""
        self.document("status.json", {"a": 1})
        session.store(self.root, SESSION)
        with web_server() as server:
            self.configure({"name": "stream", "type": "kinesis", "enabled": True, "send": ["status"],
                            "streamName": "amber", "endpoint": server.url})
            self.assertEqual(self.deliver(FAKE_ENV)[0]["error"], None)
            _, _, headers, body = server.seen[0]
        self.assertEqual(headers["X-Amz-Target"], "Kinesis_20131202.PutRecord")
        record = json.loads(body)
        self.assertEqual((record["StreamName"], record["PartitionKey"]), ("amber", SESSION))
        self.assertEqual(json.loads(base64.b64decode(record["Data"]))["messages"][0]["content"], {"a": 1})

    def test_rabbitmq(self):
        """[notify-F1] RabbitMQ gets the message over its management interface; an unrouted message is a failure."""
        self.document("status.json", {"a": 1})
        routed = [b'{"routed": true}']
        with web_server(lambda m, p: (200, routed[0], {})) as server:
            self.configure({"name": "rabbit", "type": "mq", "engine": "rabbitmq", "enabled": True, "send": ["status"],
                            "url": server.url, "routingKey": "amber", "username": "u", "password": "${MQ_PASSWORD}"})
            self.assertEqual(self.deliver({"MQ_PASSWORD": "p"})[0]["error"], None)
            _, path, headers, body = server.seen[0]
            self.assertEqual(path, "/api/exchanges/%2F/amq.default/publish")
            self.assertEqual(base64.b64decode(headers["Authorization"].split()[1]), b"u:p")
            self.assertEqual(json.loads(json.loads(body)["payload"])["type"], "amber")
            routed[0] = b'{"routed": false}'
            self.assertIn("no queue", self.deliver({"MQ_PASSWORD": "p"}, force=True)[0]["error"])

    def test_activemq(self):
        """[notify-F1] ActiveMQ gets a persistent STOMP message and must confirm it."""
        self.document("status.json", {"a": "caf\u00e9"})
        frames, accept = [], [True]

        class Broker(socketserver.BaseRequestHandler):
            def handle(self):
                data = b""
                while True:
                    part = self.request.recv(4096)
                    if not part:
                        return
                    data += part
                    while b"\x00" in data:
                        frame, data = data.split(b"\x00", 1)
                        frames.append(frame.decode("utf-8"))
                        if frame.startswith(b"CONNECT"):
                            self.request.sendall(b"CONNECTED\nversion:1.2\n\n\x00" if accept[0] else b"ERROR\n\nno\x00")
                        elif frame.startswith(b"SEND"):
                            self.request.sendall(b"RECEIPT\nreceipt-id:amber-1\n\n\x00")
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Broker)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.configure({"name": "active", "type": "mq", "engine": "activemq", "enabled": True, "send": ["status"],
                        "url": "stomp://127.0.0.1:%d" % server.server_address[1], "destination": "/queue/amber",
                        "username": "u", "password": "${MQ_PASSWORD}"})
        self.assertEqual(self.deliver({"MQ_PASSWORD": "p:1"})[0]["error"], None)
        self.assertIn("passcode:p:1", frames[0])
        self.assertIn("destination:/queue/amber\n", frames[1])
        self.assertIn("persistent:true", frames[1])
        self.assertEqual(json.loads(frames[1].split("\n\n", 1)[1])["messages"][0]["content"], {"a": "caf\u00e9"})
        accept[0] = False
        self.assertIn("refused the login", self.deliver({"MQ_PASSWORD": "p"}, force=True)[0]["error"])
        self.assertEqual(mq._escape("a:b\\c\n"), "a\\cb\\\\c\\n")


class AwsTests(unittest.TestCase):
    def test_signature_of_the_published_example(self):
        """[notify-12] The signature equals the published example `get-vanilla` of Signature Version 4."""
        creds = aws.Credentials("AKIDEXAMPLE", "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY")
        now = datetime.datetime(2015, 8, 30, 12, 36, tzinfo=datetime.timezone.utc)
        signed = aws.sign("GET", "https://example.amazonaws.com/", {}, b"", "service", "us-east-1", creds, now)
        self.assertTrue(signed["Authorization"].endswith(
            "Signature=5fa00fa31553b73ebf1942676e86291e8372ff2a2260956d9b8aae1d763fbf31"), signed)

    def test_sources_of_the_credentials(self):
        """[notify-12] Environment first, then the container role, then the machine role; otherwise a clear error."""
        document = json.dumps({"AccessKeyId": "K", "SecretAccessKey": "S", "Token": "T"}).encode()

        def answer(method, path):
            if path == "/latest/api/token":
                return 200, b"metadata-token", {}
            return 200, b"role" if path.endswith("/security-credentials/") else document, {}
        self.assertEqual(aws.credentials(FAKE_ENV, 1).key, "AKIDEXAMPLE")
        with web_server(answer) as server:
            found = aws.credentials({"AWS_CONTAINER_CREDENTIALS_FULL_URI": server.url + "/creds",
                                     "AWS_CONTAINER_AUTHORIZATION_TOKEN": "t"}, 1)
            self.assertEqual((found.key, found.token), ("K", "T"))
            self.assertEqual(server.seen[0][2]["Authorization"], "t")
            with mock.patch.object(aws, "METADATA", server.url):
                self.assertEqual(aws.credentials({}, 1).secret, "S")
            self.assertEqual(server.seen[1][0], "PUT")
        with self.assertRaises(targets_mod.NotifyError):
            aws.credentials({"AWS_CONTAINER_CREDENTIALS_FULL_URI": "http://example.com/creds"}, 1)
        with self.assertRaises(targets_mod.NotifyError):
            aws.credentials({"AWS_EC2_METADATA_DISABLED": "true"}, 1)

    def test_named_profile_uses_the_aws_command_line(self):
        """[notify-12] A profile named in AWS_PROFILE is resolved by the AWS command line, and only then."""
        done = mock.Mock(returncode=0, stdout=b'{"AccessKeyId": "P", "SecretAccessKey": "S", "SessionToken": "T"}')
        with mock.patch.object(aws.shutil, "which", return_value="aws"), \
                mock.patch.object(aws.subprocess, "run", return_value=done) as run:
            self.assertEqual(aws.credentials({"AWS_PROFILE": "dev"}, 1).key, "P")
            self.assertEqual(run.call_args[0][0][1:3], ["configure", "export-credentials"])
            run.reset_mock()
            with self.assertRaises(targets_mod.NotifyError):
                aws.credentials({"AWS_EC2_METADATA_DISABLED": "true"}, 1)
            run.assert_not_called()


class DocumentationTests(unittest.TestCase):
    def blocks(self, page):
        text = read(ROOT / "docs" / "integration" / page)
        return [json.loads(block) for block in re.findall(r"```json\n(.*?)\n *```", text, re.S)]

    def test_examples_of_targets_are_valid(self):
        """[docs-6] Every target in the notifications page passes the check of amber.json, the message its schema."""
        base = {"formatVersion": 1, "projectVersion": "0.0.0", "layers": [], "counters": {"question": 0}}
        count = 0
        for block in self.blocks("agentcore/notifications.md"):
            if block.get("type") == "amber":
                self.assertEqual(validator.validate_named(block, "notification"), [])
                continue
            targets = block.get("notifications") or ([block] if "send" in block else [])
            count += len(targets)
            if targets:
                self.assertEqual(notification_issues(dict(base, notifications=targets)), [], block)
        self.assertEqual(count, 9)

    def test_examples_of_the_request_file_are_valid(self):
        """[docs-6] The document and the question in the pages about request.json match its schema."""
        whole = [b for b in self.blocks("files/request.md") if "questions" in b]
        single = [b for b in self.blocks("agentcore/questions-and-answers.md") if "accepts" in b]
        self.assertEqual((len(whole), len(single)), (1, 1))
        self.assertEqual(validator.validate_named(whole[0], "request"), [])
        self.assertEqual(validator.validate_named(dict(whole[0], questions=single), "request"), [])


class CommandTests(NotifyCase):
    def test_session_file(self):
        """[notify-F3][notify-11][data-96] The session is one line in a file git ignores, also in an older blueprint."""
        write(self.root / ".amber" / ".gitignore", ".state/\nstatus.json\nprogress.json\ninbox/status.json\n")
        code, out, _ = run_cli(["notify", "session", SESSION, "--json"], self.root)
        self.assertEqual((code, json.loads(out)["runtimeSessionId"]), (0, SESSION))
        self.assertEqual(read(self.root / ".amber" / "runtime-session-id"), SESSION + "\n")
        self.assertIn("runtime-session-id", read(self.root / ".amber" / ".gitignore").split())
        for wrong in ("../x", "a b", "x" * 257, "a\n"):
            self.assertEqual(run_cli(["notify", "session", wrong], self.root)[0], 1, wrong)
        self.assertEqual(session.read(self.root), SESSION)
        run_cli(["notify", "session", "--clear"], self.root)
        self.assertIsNone(session.read(self.root))

    def test_send_preview_and_status(self):
        """[notify-11] --dry-run shows without sending, send repeats everything, status explains every target."""
        self.document("progress.json", {"b": 1})
        with web_server() as server:
            self.configure(self.rest(server.url, send=["progress"]),
                           self.rest(server.url, name="cloud", whenEnv={"AGENT_ENV": "agentcore"}),
                           self.rest(server.url, name="off", enabled=False))
            code, out, _ = run_cli(["notify", "send", "--dry-run", "--json"], self.root)
            shown = json.loads(out)["deliveries"]
            self.assertEqual([(d["target"], d["messages"][0]["messages"][0]["type"]) for d in shown], [("web", "progress")])
            self.assertEqual(server.seen, [])
            for count in (1, 2):
                self.assertEqual(run_cli(["notify", "send", "--target", "web"], self.root)[0], 0)
                self.assertEqual(len(server.seen), count)
            code, out, _ = run_cli(["notify", "status", "--json"], self.root)
            self.assertEqual([(t["target"], t["active"], t["inactiveReason"]) for t in json.loads(out)["targets"]],
                             [("web", True, None), ("cloud", False, "environment"), ("off", False, "off")])
            self.assertEqual(validator.validate_named(json.loads(out), "command-result"), [])
            self.assertEqual(run_cli(["notify", "send", "--target", "nobody"], self.root)[0], 1)


if __name__ == "__main__":
    unittest.main()
