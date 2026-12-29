# The session: `runtimeSessionId`

Every call to AgentCore carries a `runtimeSessionId`. The same ID reaches the same container with the same project folder. A receiver of [notifications](notifications.md) needs it to know which project a message belongs to.

## Where it comes from and where it goes

```mermaid
flowchart LR
  F["Front end creates the ID"] -->|"invoke_agent_runtime"| A["agent.py: context.session_id"]
  A -->|"sdd-amber notify session ID"| S[".amber/runtime-session-id"]
  S --> N["every notification"]
  N -->|"runtimeSessionId"| F
```

1. **The caller creates the ID** and keeps it. It must have 33 to 256 characters; a UUID fits.
2. **The agent receives it.** AgentCore passes it as `context.session_id` to the entrypoint in [agent.py](../../../examples/agentcore/agent.py).
3. **The agent stores it before anything else**, in `workspace.record_session`:

   ```python
   run_cli("notify", "session", session_id)
   ```

   This writes one line to `.amber/runtime-session-id` and makes sure that `.amber/.gitignore` contains the file. It belongs to one container and must not be committed.
4. **Skills, commands and hooks read the file** whenever they send. They run in other processes and do not know the request.

A new ID makes every target receive all its documents again: for the receiver it is a new session.

If your own wrapper does not use the example, call the same command once at the start of each request. In a shell:

```sh
sdd-amber notify session 3f0c9f6e-5a0e-4c53-9d5b-0c3a1f1f8e11
sdd-amber notify session            # shows the recorded ID
sdd-amber notify session --clear    # forgets it
```

Outside AgentCore there is no file. Messages then contain `"runtimeSessionId": null`, and REST addresses contain `none`. You may record an ID of your own, for example to tell two developers apart.

## End a session from outside

A session ends by itself after its idle timeout. To end it now you need exactly two values: the ARN of the runtime (`agentRuntimeArn`) and the `runtimeSessionId`.

```python
import boto3

client = boto3.client("bedrock-agentcore", region_name="eu-central-1")
client.stop_runtime_session(agentRuntimeArn=ARN, runtimeSessionId=sid)
```

The example client does the same:

```sh
python examples/agentcore/client.py --arn <arn> --session <id> stop
```

- **`agentRuntimeArn`** is shown when you create the runtime. It is the same for all sessions. Keep it in the configuration of your front end; notifications do not contain it.
- **`runtimeSessionId`** is the ID you used to start the session. It is also in every notification, so a dashboard can offer a "stop" button for each running session.
- The caller needs the permission `bedrock-agentcore:StopRuntimeSession`. If you call the runtime through an endpoint of your own, pass its name as `qualifier`.

**Before you stop a session:** the container ends at once, also in the middle of a run. With the strategy `git`, work that was not pushed is lost. Send the action `pause` first and wait until `progress` shows that nothing is running. With the strategy `volume` the files stay, and the same skill continues in a new session.

## Example: stop a run that is stuck

A dashboard gets `progress` messages. When none arrived for a long time:

1. Ask with the action `progress`. `result.run.stalled` says whether the run moves.
2. If it is stuck, send `pause`, then stop the session with the two values above.
3. Start a new session and the same skill again.

Sources: [StopRuntimeSession](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_StopRuntimeSession.html), [Stop a running session](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-stop-session.html).
