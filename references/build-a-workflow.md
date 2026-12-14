# Build a workflow one stage at a time

**In plain English**

Take one real example, find the next useful thing someone could check, and build just enough of the workflow to produce it. Give a fresh operator a different case. Use the first place they have to guess to improve the instructions.

Use this alongside the [extraction pipeline](distill-workflow.md) when turning a worked example or a live collaboration into a repeatable process. The extraction case records what you learned. The workflow you ship tells someone how to do the job. A run records what happened on one attempt.

## 1. Sketch the whole job lightly

Start with the deliverable someone will actually use. Replay one case, including rejected versions, and ask what changed the next action. Draw one line of candidate stages on a whiteboard. Name each stop after its output. Mark the current stage and keep the others provisional. Use the [case canvas](workflow-canvas.md) for the reviewed record.

- Drop a question that always gets the same answer and never changes the work. Put a fixed purpose in the introduction.
- Split a stage when someone can inspect, use or revise a new intermediate output. Combine closely related work while the evidence and acceptance test stay the same.
- Put alternative methods under the stage that owns their common handoff. Keep one flow. A repeated item study belongs inside the flow as a loop.
- Ask one consequential question at a time. Record the agreed answer, who decided it and which revision it applies to. Preserve the distinction between an observation, a proposal and an accepted rule.

## 2. Define just the next stage

Start from the next consumer. Ask what they need to open, what must be trustworthy and what can stay provisional. Write the smallest inspectable example of that handoff before designing the production steps. Use the [stage contract](../assets/build-method/CONTEXT.md) and [development record](../assets/build-method/review.md).

| Decision | Example from a room workflow |
|---|---|
| What changes the route? | A usable drawing goes through extraction. Unscaled photos need a scale reference and reconstruction or a new capture. |
| What has to stay consistent? | Each route hands over a drawing and matching dimensions for the same revision. |
| What can be tried early? | A draft can support a walkable shell and a proposed photo map. |
| What must wait? | A site accuracy claim needs an independent measurement. A release needs the agreed review evidence. |
| What belongs later? | Group the door, frame and handle in one study. Request close-ups when a modelling decision needs them. |

Show a proposed tree in the [folder viewer](folder-viewer.md). Review the plain-English summary, branches, checks and repair route with the owner before expanding. Add a folder when it has work. Keep a proposed folder in the specification until then.

## 3. Build in parallel, run in order

Use a short AGENTS.md entry point and a root CONTEXT.md that routes by the actual inputs. Put reusable instructions under stages, for example stages/1.0_geometry/1.1_intake and stages/1.0_geometry/1.2_build. Give each method its own folder only when its procedure differs. Put changing evidence under runs/&lt;case&gt;/&lt;revision&gt;/. Keep private inputs, temporary experiments and worked example answers out of the shipped instructions.

| Role | During development |
|---|---|
| Lead | Freeze the interface, resolve contradictions, connect the pieces and inspect the result. |
| Builders | When authorised, work on independent methods in parallel. Give each a bounded input, owned paths, output format, failure cases and return condition. |
| Independent reviewer | Inspect the original evidence or the resulting artifact against prewritten criteria before seeing the builder’s explanation. Record the first discrepancy. |
| Fresh operator | Follow the shipped entry point with an unfamiliar input. Stop at genuine missing evidence. |

For a real run of this pattern, **one operator** follows the routing instructions, opens the named inputs and records the checks. Development agents, design chats and example answers are absent. A required owner decision still belongs to the owner. Record roles actually performed. Self-review and an automated test do not establish independent review.

## 4. Make every verdict testable

Write the observable requirement and the failure route before implementing a step. Run a good case, a missing input and a contradiction. Change an earlier input after a pass and verify that dependent results lose their locks. Preserve the last good revision. Repeat the affected steps in a new revision.

Write check.md beside the outputs. Its first line is either `pass` or `fail: <reason>`. Include a plain-language observation, the named step and fingerprints of exact inputs, prior check files and outputs. State the scope precisely. A file can match a drawing without representing an independently measured room.

The [verdict helper](../scripts/verdict.py) records the result of an actual check. Here is a complete miniature example to run from the repository root with Python 3.10 or later.

```sh
python3 -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts.verdict import write_check, verified

with TemporaryDirectory() as tmp:
    run = Path(tmp)
    source = run / "input.txt"
    source.write_text("2.6")
    step = run / "1.1_convert"
    step.mkdir()
    output = step / "millimetres.txt"
    output.write_text(str(round(float(source.read_text()) * 1000)))
    ok = output.read_text() == "2600"
    write_check(step, step.name, ok,
                "2.6 metres converted to 2600 millimetres." if ok else "Check unit conversion.",
                [output], [source])
    assert verified(step, step.name, outputs=[output])
    source.write_text("2.7")
    assert not verified(step)
PY
```

For the next step, include the previous check.md in the inputs. The final stage check must cover the actual handoff and its required upstream checks. Run `python3 -B scripts/verdict.py RUN --require . --require 1.1_convert` with the real folders for the chosen route. The command lists discovered checks and fails if a required one is missing. A plain scan cannot infer an absent step. Use only trusted local records. Fingerprints detect changed files. They cannot authenticate consent or establish that a human inspected the work.

A green tick means present. Amber means work remains. A lock means the named check passed on that revision. Regenerate the viewer after a change. Keep [production verification](production-quality.md) and owner approval separate.

## 5. Hand the workflow to someone cold

Freeze the workflow and a fresh case at a defined cutoff. Keep the expected decisions and evaluation notes outside the packet. Choose individual files. Review their contents for hints, embedded example answers and dependencies. Include everything the operator legitimately receives, including the runtime requirements.

```sh
python3 -B scripts/cold_case.py /tmp/trial-01 --from-directory PROJECT \
  --include AGENTS.md --include CONTEXT.md \
  --include stages/1.0_geometry/CONTEXT.md --include incoming/brief.md
python3 -B scripts/cold_case.py /tmp/trial-01
```

Adapt the example list to the route. Give a new operator only the packet directory, the goal and the entry point. Use a fresh context with no inherited messages. Ask them to stay inside the packet, write under runs/, and report the first unsupported choice. Use a separate environment if access isolation matters. A file manifest checks the supplied bytes and new paths. It cannot prove what someone saw.

Run the second command again after the attempt. Inspect the actual outputs in their intended viewer and test that the next consumer can open them. A correct stop passes the missing-evidence test only. Exercise the success path separately. Label simulated measurements, approvals and images as test data and isolate them from live work.

## 6. Decide what is ready

Record the tested revision, routes exercised, results, failures, first guess, changes and untested paths. Fix the earliest responsible contract and retest. Choose another unseen case when prior knowledge would affect the outcome. Follow [the maturity rules](../template/05-check/CONTEXT.md). Report method maturity, run completion and owner acceptance separately.

Once the handoff is usable, repeat this cycle for the next stage. Promote a lesson to this repo only when another workflow could use it. Keep project decisions and private evidence in their original project.
