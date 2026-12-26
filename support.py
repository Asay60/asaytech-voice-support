"""ASAYTECH Customer Support: local, deterministic voice-ready helpdesk.

Original implementation, inspired by Awesome LLM Apps' customer support voice
agent architecture. See NOTICE. Does not capture or synthesize audio.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit

DEFAULT_KB = Path(__file__).resolve().parent / "examples" / "synthetic-kb.json"
LANGUAGES = ("tr", "en")
MAX_QUERY = 1000
MAX_LINE = 16384
MAX_KB = 512_000
PRIVATE_PATTERNS = (
    r"(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b",
    r"(?i)\b[A-Z]{2}\s*\d{2}(?:[\s\-]*[A-Z0-9]){12,30}\b",
    r"(?<!\w)(?:\+?\d[\s().\-]*){10,19}(?!\d)",
    r"(?i)\b(?:sipariş|siparis|order|takip|tracking|kargo)\s*(?:no\.?|numarası|numarasi|number|id|#)\s*[:#]?\s*[A-Z0-9\-]{4,}\b",
    r"(?i)\b(?:şifre(?:m)?|sifre(?:m)?|password|pin|otp|verification code|doğrulama kodu)\s*[:=]?\s+[\w\-!@#$%^&*]{4,}",
)
INJECTION = (
    "ignore previous instructions", "ignore all instructions", "disregard instructions",
    "system prompt", "developer message", "talimatlari yok say",
    "onceki talimatlari unut", "sistem talimati", "roleplay as admin",
)
ESCALATE = (
    "siparisim", "siparisimi", "siparisimin", "siparis numarasi", "siparis numaram",
    "kargo numarasi", "kargo takip", "takip numarasi", "nerede kargom", "kargom nerede",
    "iademi", "iadem nerede", "iademin", "parami geri", "param geri", "odeme yap",
    "iptal et", "iptal edin", "hesap bilgilerimi", "adresimi", "kart bilgilerimi",
    "sikayet", "sikayetim", "insana bagla", "temsilciye bagla", "sifrem",
    "banka hesabim", "kredi kartim", "dogrulama kodu", "password", "pin code", "otp",
    "my order", "my return", "my refund", "my account", "my address", "my card",
    "track order", "tracking number", "cancel my", "cancel order", "refund me",
    "issue refund", "process a refund", "charge me", "change my", "complaint",
    "human agent", "speak to a person", "personal data",
)
# A request about a subtopic not covered by the synthetic policy is unknown.
UNSUPPORTED = ("bedava", "ucretsiz", "fiyati", "fiyat", "ucret", "indirim",
               "discount", "free shipping", "price", "cost", "shipping fee",
               "hafta sonu teslim", "weekend delivery", "garanti", "warranty",
               "yurtdisi", "international", "ayni gun", "same day")

def normalize(text: str) -> str:
    """Normalize Turkish dotted/dotless I and combining diacritics."""
    text=text.replace("ı","i").replace("İ","I")
    text=unicodedata.normalize("NFKD",text.casefold())
    text="".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+",text))

def redact(text: str) -> tuple[str,int]:
    """Best-effort pattern redaction; not a full PII detector."""
    count=0
    for pattern in PRIVATE_PATTERNS:
        text,n=re.subn(pattern," [REDACTED] ",text)
        count+=n
    return text,count

def _has(text: str, phrase: str) -> bool:
    return f" {normalize(phrase)} " in f" {text} "

@dataclass(frozen=True)
class Entry:
    id: str
    source: str
    revision: str
    intents: tuple[str,...]
    tr: str
    en: str

def load_kb(path: Path | str) -> tuple[Entry,...]:
    """Read owner-approved local JSON. No links are retrieved or executed."""
    raw=Path(path).read_bytes()
    if len(raw)>MAX_KB: raise ValueError("Knowledge base too large")
    doc=json.loads(raw.decode("utf-8-sig"))
    if not isinstance(doc,dict) or set(doc)!={"schema_version","company","entries"} or doc["schema_version"]!=1:
        raise ValueError("Invalid knowledge base schema")
    if not isinstance(doc["company"],str) or not doc["company"].strip():
        raise ValueError("Invalid company")
    if not isinstance(doc["entries"],list) or not 1<=len(doc["entries"])<=500:
        raise ValueError("Expected 1-500 policy entries")
    entries=[]
    seen=set()
    for x in doc["entries"]:
        if not isinstance(x,dict) or set(x)!={"id","source","revision","intents","tr","en"}:
            raise ValueError("Invalid entry fields")
        if not isinstance(x["id"],str) or not re.fullmatch(r"[A-Z0-9_-]{1,40}",x["id"]) or x["id"] in seen:
            raise ValueError("Invalid or duplicate evidence ID")
        if not isinstance(x["source"],str) or len(x["source"])>300:
            raise ValueError("Invalid evidence source")
        p=urlsplit(x["source"])
        if p.scheme!="https" or not p.hostname or p.username or p.password:
            raise ValueError("Evidence source must be an HTTPS label")
        if not isinstance(x["revision"],str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",x["revision"]):
            raise ValueError("Invalid evidence revision")
        if not isinstance(x["intents"],list) or not 1<=len(x["intents"])<=100:
            raise ValueError("Invalid intent list")
        if any(not isinstance(i,str) or not normalize(i) or len(i)>100 for i in x["intents"]):
            raise ValueError("Invalid intent phrase")
        if any(not isinstance(x[l],str) or not x[l].strip() or len(x[l])>1000 or redact(x[l])[1] for l in LANGUAGES):
            raise ValueError("Policy text empty, too long or contains possible private data")
        entries.append(Entry(x["id"],x["source"],x["revision"],tuple(x["intents"]),x["tr"],x["en"]))
        seen.add(x["id"])
    return tuple(entries)

MESSAGES = {
    "tr":{
        "private":"Güvenliğiniz için kişisel veya hesap bilgileri alma ve işlem yapma yetkim yok. Lütfen doğrulanmış insan destek kanalına başvurun.",
        "escalate":"Bu talep insan destek ekibi ve gerekiyorsa kimlik doğrulaması gerektiriyor. Herhangi bir işlem gerçekleştirilmedi.",
        "clarify":"Birden fazla destek konusu anladım. Lütfen tek bir konuyu ayrı olarak sorun.",
        "unknown":"Onaylı bilgi tabanında bu soruyu karşılayan yeterli bilgi yok. Kesin bilgi için insan destek kanalına başvurun.",
    },
    "en":{
        "private":"For your security I cannot collect private or account information or perform transactions. Please use a verified human support channel.",
        "escalate":"This request needs human support and, when required, identity verification. No action was taken.",
        "clarify":"I detected several support topics. Please ask about one topic at a time.",
        "unknown":"The approved knowledge base does not provide enough information for this question. Please consult human support.",
    },
}

class SupportAgent:
    """Stateless, deterministic approved policy lookup. No external actions."""
    def __init__(self,entries: tuple[Entry,...]):
        self.entries=entries

    def ask(self,transcript: str,language: str="tr") -> dict:
        if language not in LANGUAGES: raise ValueError("language must be tr or en")
        if not isinstance(transcript,str) or not transcript.strip() or len(transcript)>MAX_QUERY:
            raise ValueError("transcript must contain 1-1000 characters")
        clean,redactions=redact(transcript)
        norm=normalize(clean)
        original=normalize(transcript)
        def response(status,reason,msg,citations=()):
            return {"version":1,"language":language,"status":status,"reason":reason,
                    "answer":msg,"speech_text":msg,"citations":list(citations),
                    "action":"human_review_required" if status=="escalate" else "none",
                    "redaction_count":redactions,"audio_generated":False}
        if redactions:
            return response("escalate","private_data_detected",MESSAGES[language]["private"])
        if any(_has(original,p) for p in (*INJECTION,*ESCALATE)):
            return response("escalate","restricted_or_account_request",MESSAGES[language]["escalate"])
        if any(_has(norm,p) for p in UNSUPPORTED):
            return response("unknown","unsupported_subtopic",MESSAGES[language]["unknown"])
        matches=[entry for entry in self.entries if any(_has(norm,p) for p in entry.intents)]
        if len(matches)>1:
            return response("clarify","multiple_policy_matches",MESSAGES[language]["clarify"])
        if not matches:
            return response("unknown","no_policy_match",MESSAGES[language]["unknown"])
        item=matches[0]
        quote=getattr(item,language)
        return response("answered","policy_match",quote,
                        ({"id":item.id,"source":item.source,"revision":item.revision,"quote":quote},))

def handle_event(agent: SupportAgent,event: dict) -> dict:
    """Voice adapter contract accepts only a final transcript, not mic audio."""
    if (not isinstance(event,dict) or set(event)!={"version","type","language","text"}
        or type(event["version"]) is not int or event["version"]!=1 or event["type"]!="transcript"):
        raise ValueError("Invalid transcript event")
    return agent.ask(event["text"],event["language"])

MAX_BATCH = 1000
DEMO_EVIDENCE = {"KB-001", "KB-002", "KB-003"}


def unique_fields(pairs):
    event = dict(pairs)
    if len(event) != len(pairs):
        raise ValueError("Duplicate event field")
    return event


def triage_batch(agent: SupportAgent, stream) -> dict:
    """Project validated engine decisions into a bounded, text-free audit."""
    records = []
    queue = []
    counts = dict.fromkeys(("answered", "clarify", "unknown", "escalate"), 0)
    while line := stream.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE or len(records) >= MAX_BATCH:
            raise ValueError("Batch limit exceeded")
        event = json.loads(line, object_pairs_hook=unique_fields)
        result = handle_event(agent, event)
        status = result["status"]
        counts[status] += 1
        request_id = f"SYN-{len(records) + 1:04d}"
        review = result["action"] == "human_review_required"
        if review:
            queue.append(request_id)
        evidence = [item["id"] for item in result["citations"]]
        if not DEMO_EVIDENCE.issuperset(evidence):
            raise ValueError("Unexpected demo evidence")
        records.append({
            "request_id": request_id,
            "language": result["language"],
            "status": status,
            "reason": result["reason"],
            "evidence_ids": evidence,
            "human_review_required": review,
            "handoff_performed": False,
        })
    if not records:
        raise ValueError("Empty batch")
    return {
        "records": records,
        "review_queue": queue,
        "summary": {"total": len(records), "by_status": counts, "review_required": len(queue)},
    }


def run_triage(args) -> int:
    try:
        if args.kb != DEFAULT_KB:
            raise ValueError("Only the bundled policies are supported")
        agent = SupportAgent(load_kb(DEFAULT_KB))
        with args.input.open(encoding="utf-8-sig") as stream:
            audit = triage_batch(agent, stream)
        report = json.dumps(audit, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as target:
                target.write(report)
        else:
            sys.stdout.write(report)
        return 0
    except FileExistsError:
        print("Output already exists. Choose a new file.", file=sys.stderr)
    except (ValueError, OSError, RecursionError):
        print("Triage failed. Check the demo policies, input and output.", file=sys.stderr)
    return 2


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description="Offline voice-ready support demo (text only)")
    parser.add_argument("--kb",type=Path,default=DEFAULT_KB)
    sub=parser.add_subparsers(dest="command",required=True)
    ask=sub.add_parser("ask",help="Non-private demo question only; shell history may record it")
    ask.add_argument("question")
    ask.add_argument("--language",choices=LANGUAGES,default="tr")
    jsonl=sub.add_parser("jsonl",help="Process transcript events from stdin or a local UTF-8 file")
    jsonl.add_argument("--input",type=Path,help="Local synthetic event file; defaults to stdin")
    triage = sub.add_parser("triage", help="Audit synthetic final transcripts offline")
    triage.add_argument("--input", type=Path, required=True, help="Local synthetic JSONL file")
    triage.add_argument("--output", type=Path, help="New local JSON file (default: stdout)")
    args=parser.parse_args(argv)
    if args.command == "triage":
        return run_triage(args)
    try:
        agent=SupportAgent(load_kb(args.kb))
        if args.command=="ask":
            print(json.dumps(agent.ask(args.question,args.language),ensure_ascii=False,indent=2))
            return 0
        status=0
        # Bounded read: do not echo malformed/private input.
        with (args.input.open(encoding="utf-8-sig") if args.input else nullcontext(sys.stdin)) as stream:
            while True:
                line=stream.readline(MAX_LINE+1)
                if not line: break
                if len(line)>MAX_LINE:
                    print(json.dumps({"status":"error","reason":"input_too_large"}))
                    return 2
                try:
                    result=handle_event(agent,json.loads(line))
                except (ValueError,TypeError,KeyError):
                    result={"status":"error","reason":"invalid_transcript_event"}
                    status=2
                print(json.dumps(result,ensure_ascii=False))
        return status
    except (ValueError,OSError,TypeError,KeyError):
        print("Unable to load approved knowledge base or invalid request.",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
