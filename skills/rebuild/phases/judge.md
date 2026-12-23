# Steps 1 judge-1, judge-2, judge-3 (architecture comparison, scoring)

**Who acts:** a **fresh** `sdd-amber:amber-judge` agent for each judge step. Model from `next`: `judge` for passes 1 and 2, `architect` for pass 3 (the step `judge-3` runs only when the two passes disagree; otherwise it is skipped).

**Inputs from `next`:** `inputs.comparison`, `inputs.folder`, `inputs.next` (the comparison's next action). Find your pass in `inputs.next.pending`: the entry with the pass number of this step (`judge-1` → pass 1, `judge-2` → pass 2, `judge-3` → pass 3). It gives `inputs` (the files to read, in order), `order` (the variant order), `output` (the score file name) and `rerun`.

**Task text for the agent:**
> Pass `<pass>`. Read only these files, in this order: `<entry.inputs, one per line>`. Score the variants in the order `<entry.order>` with the rubric. Write `<inputs.folder>/<entry.output>` with `"pass": <pass>` and `"order": <entry.order>`. Do not read code or other blueprint files.

If `entry.rerun` is true or `lastFailure` is set, add: "Your previous file was rejected: <lastFailure>. Cite only names that exist in the variant you score; K5, K6 and K8 stay within one point of the anchors in metrics.json."

**May read:** exactly the listed files. **May write:** only `.amber/layers/tech/comparisons/A*/scores-*.json` (guard policy C). The judge cannot write the inbox; its result's `Open points:` line is for you: record each with `sdd-amber inbox add --kind note --source architect --text "<point>"` when it is a real finding.

**Gate (CLI):** `judge-1` needs a valid JSON score file; `judge-2` and `judge-3` run `arch score`: files valid, cited names exist, weighted result computed, tie-breaks applied. A rejected file moves aside and the step is retried with the problems in `lastFailure`. When a winner is determined the CLI records the decision record in `layers/tech` (supersede links) and the `architecture` audit event.

**Result format:** the judge's short result block; details are in the score file.
