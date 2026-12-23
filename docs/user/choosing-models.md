# Choosing models

sdd-amber gives its work to agents. Each kind of work has its own model setting, so you can use a strong model for difficult work and a cheaper one for simple work. Where you set the models depends on what you are doing:

| Scenario | Where to set the models |
|---|---|
| [1. You continue your current project](#scenario-1-continue-the-current-project) | `models` in `.amber/amber.json` |
| [2. You rebuild the software in a new project](#scenario-2-rebuild-in-a-new-project) | `Models` in `.amber/rebuild.md` of the **new** project |

**Allowed values** in both files:

- `haiku`, `sonnet`, `opus`, `fable`: short names for model families. Claude Code decides which version a name stands for.
- `inherit`: the agent gets no model from sdd-amber. Normally it then uses the model of your session.

Full model IDs such as `claude-opus-5-6` are not allowed. To use a model that has no short name here, set the key to `inherit` and start your session with that model.

## Scenario 1: continue the current project

**Example:** the sports club program gets new fee rules. They are complex, so a stronger model should write the code.

1. Open `.amber/amber.json` and find the `models` block.
2. Change the values you want and keep the other keys. Here only `implement` changes, from `sonnet` to `fable`:

   ```json
   "models": {
     "extract": "haiku",
     "resolve": "sonnet",
     "review": "opus",
     "architect": "opus",
     "judge": "sonnet",
     "tests": "sonnet",
     "implement": "fable"
   }
   ```

3. Ask Claude to run `sdd-amber validate`. It reports a value that is not allowed.
4. Build the planned rules. This command builds only the fee rules:

   ```
   /sdd-amber:implement --area fees
   ```

5. If the stronger model was only for this work, set `implement` back to `sonnet` when the run is finished. Otherwise leave it.

You cannot store a different model per area. Changing the file for one run, as above, is the way to do it. For a single feature use `--feature <event ID>` instead of `--area`.

### What each key controls

| Key | Default | Used for |
|---|---|---|
| `extract` | `haiku` | reading existing code and past sessions (`/sdd-amber:extract`) |
| `resolve` | `sonnet` | deciding inbox items and writing rules (`/sdd-amber:resolve`) |
| `tests` | `sonnet` | writing the tests in `/sdd-amber:implement` |
| `implement` | `sonnet` | writing code and documentation in `/sdd-amber:implement` |
| `review` | `opus` | the independent review, also at the end of `/sdd-amber:implement` |
| `architect` | `opus` | designing architecture variants, and the third judging pass if it is needed |
| `judge` | `sonnet` | scoring architecture variants in the first two passes |

### Good to know

- **When it takes effect:** the next time you start a skill. An `implement` run or architecture comparison that is already in progress keeps its old models, also after a pause.
- **Whole team:** once you commit `amber.json`, the choice applies to everyone who works on the project.
- **One review only:** name the model in the command, for example `/sdd-amber:review --area fees --model fable`. The file stays unchanged.
- **Direct requests:** if you ask Claude for a change without a skill, the model of your session does the work. Change it with `/model`.

## Scenario 2: rebuild in a new project

**Example:** the sports club program is written again in a new project. A stronger model should design it and write the code.

1. **Old project:** run `/sdd-amber:rebuild-export`.
2. **New project:** run `/sdd-amber:init`, then copy the content of the export folder into `.amber/rebuild/import/`.
3. **New project:** run `/sdd-amber:rebuild-import`. It writes `.amber/rebuild.md` and takes the models from the `amber.json` of the **old** project.
4. **New project:** open `.amber/rebuild.md` and change the section `Models`. Keep all six lines:

   ```
   ## Models
   architect: fable
   judge:     sonnet
   tests:     sonnet
   implement: fable
   verify:    sonnet
   review:    opus
   ```

5. **New project:** run `/sdd-amber:rebuild`.

Change the models **before** step 5. The rebuild remembers them when it starts; a later change has no effect on it. All steps are explained in [workflow-rebuild.md](workflow-rebuild.md).

### What each line controls

| Line | Used for |
|---|---|
| `architect` | the technical design, and the architecture variants if the technology is decided again |
| `judge` | scoring the architecture variants |
| `tests` | writing the tests |
| `implement` | writing, improving and repairing the code, and the documentation |
| `verify` | checking what scripts cannot check. Not in `amber.json`; the import uses the value of `judge` |
| `review` | the independent review at the end |

### Good to know

- **The new `amber.json` does not count here.** Changing `models` in the `amber.json` of the new project does not change the models of the rebuild.
- **Set them in the old project instead:** if you change `amber.json` there before the export, step 4 is not needed.
- **One model per kind of work:** a line applies to all areas. You cannot use a stronger model for one area only.
- **After the rebuild,** you continue with scenario 1. Check the `models` block in the `amber.json` of the new project then.

## Which model for which work

- Spend on `architect` and `review` first. They run rarely, and a mistake there is expensive.
- `extract`, `tests` and `implement` do the most work. A stronger model there costs the most.
- Use different models for `review` and `implement`. A second model is more likely to notice what the first one missed.

## If the setting seems to have no effect

- The run was already in progress when you changed the file. It keeps its old models.
- You changed `amber.json`, but a rebuild reads `rebuild.md`.
- The environment variable `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`, together with `CLAUDE_CODE_SUBAGENT_MODEL`, forces one model for all agents.
- The Claude Code setting `availableModels` can exclude a model. An agent with an excluded model fails to start.

All other keys of `amber.json` are described in [configuration.md](configuration.md).
