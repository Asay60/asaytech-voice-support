# Design

The upstream customer-support voice application connects document retrieval and response generation to TTS. This independent local prototype focuses on a reusable contract for Turkish SMB support: validated bilingual policy entries, deterministic phrase-level routing, exact evidence, abstain on unsupported subtopics, clarify on multiple topics, and human-review-only handling for known sensitive/action requests.

The request handler is stateless and uses only Python standard-library modules. The CLI returns speech-ready text but never synthesizes or transcribes audio. No model or paid API is necessary. Real phone and speech integrations are explicitly out of scope.

Acceptance: Turkish/English synthetic examples, deterministic policy lookup, evidence citations, tests for unknown/ambiguous/private/action requests, source validation, JSONL error behavior, a reusable skill and license attribution. Actual human escalation, legal compliance, or real field performance are not asserted.
