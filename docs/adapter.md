# Final transcript boundary, version 1

Input contains exactly four keys:

```json
{"version":1,"type":"transcript","language":"tr","text":"Kargo kaç gün sürer?"}
```

Inputs are final already-transcribed text, max 1000 characters, explicit tr or en. JSON lines are capped at 16,384 characters. For malformed or unsupported input the CLI returns a generic error without echoing input and exits nonzero (after processing valid following lines, except oversized input stops immediately).

Output is a local JSON object containing version, language, status, reason, answer, speech_text, citations, action, redaction_count, audio_generated. Example: an answered request gives exact policy text and citation. For clarify or unknown, do not invent a fact. For escalate, human_review_required does not imply an actual transfer. A caller must handle that state outside this project, with authorized support personnel; do not automatically route or send transcripts.

The optional voice integration boundary is conceptual:
1. Authorized transcription service provides the final transcript and language.
2. Application invokes handle_event(agent,event), using only allowed input.
3. Client displays evidence and honors status.
4. If explicitly authorized, separate speech system may read only speech_text; never read citation IDs/URLs aloud unless the human requests that information. No actual synthesis, recording, transcription, SIP or telephone service is included or tested.

The core does not store transcripts, use a network, collect account information, or perform external actions. An external transport, logs, model, shell or TTS service may retain information; deployments must implement their own retention and consent controls. Never expose this script directly as a service. Use only a synthetic or reviewed non-private KB. PII pattern checks are limited; always treat transcripts and output as potentially sensitive. No real customer data or policy modification by end users.
