# ASAYTECH Voice Support

**v0.2.0 — offline, text-first Turkish/English customer support. Voice-ready, not a live phone or audio agent.**

An evidence-bound helpdesk for businesses that want to prototype support before connecting an external model, telephony, or speech system. The example customer policies are wholly fictional. No account changes, payment, live call, audio synthesis, model or network request occurs.

## Quick start

Python 3.11+; no install, key, or paid API.

```bash
python -X utf8 support.py ask "Kargo kaç gün sürer?" --language tr
python -X utf8 support.py ask "What is the returns policy?" --language en
python -X utf8 -m unittest discover -s tests -v
```

For the adapter demo in PowerShell:

```powershell
python -X utf8 support.py jsonl --input examples/demo.jsonl
```

In bash: `python -X utf8 support.py jsonl --input examples/demo.jsonl`. See [example responses](examples/demo-responses.jsonl). Never put real customer information into shell command arguments; shell history or surrounding applications may retain it. The CLI is a local demo and should not be exposed directly to public/untrusted users.

## Offline review queue

Run the first command repeatedly to preview the same JSON. The second creates a new local file and refuses to overwrite an existing path. Use only synthetic final transcripts and the bundled policies.

```text
python -X utf8 support.py triage --input examples/demo.jsonl
python -X utf8 support.py triage --input examples/demo.jsonl --output review.json
```

The demo yields three policy answers, one clarification, one unknown and one escalation. Only escalations enter `review_queue` (here `SYN-0004`). No transfer or account action occurs. `summary` counts routes and required reviews. Each item in `records` contains a batch-local ID based on line position, language, status, fixed reason code, policy IDs for answers only, and review and handoff flags. Reordering input changes ID assignments. The audit omits transcripts, replies and contact details.

Use 1–1,000 UTF-8 JSONL events in the [adapter format](docs/adapter.md), one per line (16,384 characters including the line ending, up to 1,000 per transcript). Invalid batches fail before export. Exit code 2 signals an input or file error.

## Workflow

```text
approved local bilingual JSON policy
    ↓ validated evidence records
final transcript (tr/en) → privacy & action guard → exact normalized intent match
    ↓                                                    ↓
clarify / unknown / human-review                 exact policy quotation
    └────────────────→ text reply + evidence + speech_text
                         [separate authorized speech adapter if integrated]
```

- **Grounded answer:** exact policy excerpt + evidence ID, source label, revision. No invented prices or account status. No generated summary from a model.
- **Deterministic routing:** known topic, multiple matches, unknown subtopic, or escalation. No confidence percentages.
- **Privacy:** best-effort pattern detection for common email, phone, card, ID, IBAN, order identifiers and credentials; flagged requests route to a human-review state. Input text never appears in the reply and is not stored by this core.
- **Safety:** account-specific or transactional requests are not executed; known injection phrases trigger escalation, and no input text is executed as instructions.
- **Voice boundary:** JSONL final-transcript input; speech-ready plain text plus citations for display, separate `audio_generated: false`. No speech or audio plugin is called.

## Knowledge base

The supplied [synthetic policies](examples/synthetic-kb.json) use reserved example-invalid source labels, not real business sites. The file contains a version, company name and approved local records, each with a unique ID, HTTPS provenance label, revision date, intent phrases, and Turkish/English policy paragraphs. Use an owner-approved **non-private** set of policies for your own prototype:

```bash
python -X utf8 support.py --kb my-approved-kb.json ask "What is the return policy?" --language en
```

The program never visits source URLs or verifies the claims behind a supplied KB; maintaining accurate and current approved policies is the owner's responsibility. The built-in routing rules are tuned to the example, so custom policies require a separately reviewed vocabulary, scope, and tests.

## Agent / voice integration

See [adapter contract](docs/adapter.md) and [reusable Hermes/Codex skill](skills/asaytech-voice-support/SKILL.md). An authorized speech system **could** supply final language-tagged transcripts and render speech_text. This repository has no speech recognition, speech generation, media transport, phone/SIP connector, microphone access, human handoff, or actual identity check. Neither adapter integration nor real calls have been tested; a human-review status is a routing signal, not a completed transfer.

## Limits

Phrase matching is heuristic and can miss unfamiliar Turkish morphology, ASR errors, negation, requests mixing several intents, or novel sensitive requests. A matched policy is only relevant evidence, not a full answer to every aspect of a question. PII detection is partial, not anonymization or KVKK/GDPR compliance. Do not use with real sensitive transcripts without a separate privacy/security assessment, explicit permissions, approved human channels and tests. No uptime or production security guarantee.

## Attribution

Inspired by the [Customer Support Voice Agent](https://github.com/Shubhamsaboo/awesome-llm-apps/tree/4e7cb56c5d241f000c744a4cbb7246666c8b5f09/voice_ai_agents/customer_support_voice_agent) from Awesome LLM Apps (Shubham Saboo and contributors, Apache-2.0). The upstream system uses Firecrawl, Qdrant/FastEmbed, an OpenAI agent and TTS; ASAYTECH implements its own no-dependency extractive support workflow with explicit voice and escalation boundaries. No upstream code copied. [NOTICE](NOTICE) · [LICENSE](LICENSE) · [Türkçe](README.tr.md).
