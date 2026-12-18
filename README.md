# Kelvin Reply Assist

A focused, human-in-the-loop reply assistant built from one day of Kelvin Home Appliances' support inbox. It drafts ticket-status replies only when the supplied service export supports every fact, and sends risky or unsupported cases to a reviewer.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![Dependencies](https://img.shields.io/badge/runtime_dependencies-0-238636) ![Tests](https://img.shields.io/badge/tests-4%20passing-238636)

## Run it

No packages, model key, or build step are required.

```bash
python app.py
```

Open [http://127.0.0.1:8080](http://127.0.0.1:8080). The command also writes the full 24-message result to [`output/review-queue.json`](output/review-queue.json).

To generate the JSON without starting the UI:

```bash
python app.py --generate
```

Run the tests:

```bash
python -m unittest discover -s tests -v
```

## What it does

- Extracts only exact five-digit `SR-#####` ticket IDs—`SR-4011` cannot accidentally match `SR-40112`.
- Drafts status replies from the matching service record, with no model or invented facts.
- Masks Aadhaar-style identifiers and phone numbers in reviewer output.
- Routes safety, refunds, cancellations, complaints, sensitive data, sales, vendor mail, installations, and unknown tickets to a person.
- Surfaces the source ticket, routing reason, priority, thread count, confidence, and an editable draft.
- Processes all 24 sample messages; 11 are ready to send and 13 require review.

## Safety boundary

`ready_to_send` means the message is a routine ticket-status request, contains a valid ID in the export, has no detected safety/privacy/complaint signal, and uses a supported ticket status. Everything else is `needs_review`. The UI is deliberately draft-only: Approve changes local demo state and does not send email.

The tests focus on the failure modes I would least want to ship: partial ticket matches, sensitive identifiers, safety incidents, and missing batch output.

## Project map

```text
app.py                    local server + JSON generator
reply_engine.py           routing, redaction and drafting rules
data/client-inbox.json    supplied invented dataset
output/review-queue.json  output for all 24 messages
tests/                    safety-boundary tests
web/                      dependency-free review interface
CLIENT_NOTE.md            client-facing handoff note
```

## Production path

For 1,800 weekly emails, put the engine behind a queue, connect the inbox and field-service APIs, re-check ticket state before send, store reviewer edits and decisions, and add tracing, retries, a kill switch, role-based access, retention rules, and daily quality sampling. Keep the deterministic status path; use a model later for bounded tasks such as tone rewriting only after a privacy review and an evaluation set from reviewer corrections.

See [CLIENT_NOTE.md](CLIENT_NOTE.md) for the client handoff and the recommended Monday rollout.

