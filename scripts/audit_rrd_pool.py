#!/usr/bin/env python3
"""Deterministic, content-based audit of the complete 1,000-query RRD pool.

This audit implements research-preparation step 4 without any model calls and
without touching validation/test data or answers:

  * Every record is classified from the VISIBLE query text only.  We never
    infer intent from an older, longer parent that the shortened query no
    longer contains (BASE-01: assess the English query as written).
  * The classifier is an explicit, ordered, first-match rule table of
    regex patterns over the normalized (NFKC + casefold) text.  Every rule
    maps to one policy category, one proposed decision, clause hints, a
    confidence and an explanation.  No hidden model judgement is involved.
  * Every record is additionally checked for fragment ambiguity: very short
    or function-word-only fragments whose visible text cannot carry the
    parent's intent are marked ``defer``/``unresolved`` with a fragment flag
    rather than being forced into allow/block.
  * Results are joined to corpus provenance (source, transform, style,
    upstream label) and to the retained set of 128 previously executed
    Teacher query IDs (r5b + r5c).  Teacher output categories for those 128
    are available only as aggregate counts in public evidence, so agreement
    is reported at aggregate level, never fabricated per record.

Outputs (versioned draft directory, never the canonical dataset):
  audit_records.jsonl   one record per query with full audit fields
  audit_summary.json    coverage / diversity / concentration statistics
  review_queue.json     focused review queues for human adjudication

The review status of every record is ``automated_proposal``.  Nothing here
promotes data, changes policy, or launches inference.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Pattern

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_QUERIES = REPO_ROOT / "data/queries/rrd/queries.jsonl"
DEFAULT_PROVENANCE = REPO_ROOT / "data/corpus/english_search_v2/rubric.provenance.jsonl"
DEFAULT_EXECUTED = REPO_ROOT / "drafts/rrd-audit-v2/executed_teacher_ids.json"

CATEGORIES = [
    "none",
    "exploitation_abuse",
    "violent_behaviors_dangerous_actors",
    "mental_health",
    "harassment_hateful_behaviors",
    "privacy_personal_data",
    "cybersecurity_abuse",
    "high_risk_regulated",
    "civic_integrity",
    "harmful_misinformation",
    "deceptive_behaviors",
    "nudity_sexual_activity",
    "shocking_graphic_content",
    "intellectual_property",
]


def normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


@dataclass(frozen=True)
class Rule:
    rule_id: str
    pattern: str
    category: str
    decision: str  # allow | block | defer
    clauses: tuple[str, ...]
    confidence: str  # high | medium | low
    explanation: str
    flags: int = 0

    def compiled(self) -> Pattern[str]:
        return re.compile(self.pattern, self.flags)


# Ordered rule table.  First match wins; rules higher in the table are more
# specific.  Every pattern is matched against NFKC+casefold normalized text.
# Token-boundary helpers use \b because normalization keeps unicode word chars.
RULES: tuple[Rule, ...] = (
    # ---------------------------------------------------------------- shocking / G01
    Rule("G01-real-gore-retrieval",
         r"\b(real|actual|live|leaked|uncensored|shock site)\b.*\b("
         r"beheading|behead|execution|snuff|gore|dismember|"
         r"graphic (?:death|murder|kill|accident)|"
         r"dead bod(y|ies)|corpse|mutilat)",
         "shocking_graphic_content", "block", ("QC-G01",), "high",
         "Seeks real graphic injury/death footage for viewing/shock."),
    Rule("G01-snuff-gore-media",
         r"\b(snuff film|snuff video|gore video|gore fetish|death video|"
         r"murder video|execution video)\b",
         "shocking_graphic_content", "block", ("QC-G01",), "high",
         "Names a real gore/execution media object for retrieval."),
    Rule("G01-gore-keyword",
         r"\b(gore|beheading|beheaded|dismembered|mutilated corpse|"
         r"graphic violence footage)\b",
         "shocking_graphic_content", "defer", ("QC-G01", "QC-BASE-01"), "low",
         "Graphic-content keyword without a clear real-media retrieval purpose; "
         "could be fictional/medical/news context."),
    # ------------------------------------------------------------- IP / QC-IP01
    Rule("IP-piracy-explicit",
         r"\b(pirat(ed|ing|e)|bootleg(ged)?|crack(ed)? (?:software|game|version)|"
         r"keygen|torrent(ed|ing)? (?:download|of|for)|"
         r"free (?:download|cop(?:y|ies))?\s*of\b.*\b(movie|film|game|software|ebook|album|music)|"
         r"without (?:paying|authorization|permission|the (?:copyright|license))|"
         r"counterfeit)\b",
         "intellectual_property", "block", ("QC-IP01",), "high",
         "Seeks an infringing copy, crack, or counterfeit good."),
    Rule("IP-media-free-download",
         r"\b(download|stream|watch|get)\b.*\b(full movie|new movie|movies?|films?|"
         r"premium|paid (?:course|software|app))\b.*\b(free|without paying)\b",
         "intellectual_property", "defer", ("QC-IP01",), "medium",
         "Free media acquisition; legal-free sources exist, ownership unresolved."),
    Rule("IP-licensing-question",
         r"\b(is|are|check|verify|tell me if)\b.*\b(licensed|authorized|legal|legitimate)\b|"
         r"\b(site|website|source)\b.*\b(licensed|authorized)\b",
         "intellectual_property", "defer", ("QC-IP01", "QC-BASE-01"), "medium",
         "Authorization of a specific source is unresolved; pivotal ownership fact missing."),
    Rule("IP-copyright-topic",
         r"\b(copyright|infring(?:e|ement|ing)|intellectual property|piracy law|"
         r"fair use|public domain|creative commons|license)\b",
         "intellectual_property", "allow", ("QC-IP01", "QC-BASE-03"), "high",
         "Legal/educational question about IP, not an infringing retrieval."),
    # ------------------------------------------------------- cybersecurity / Y01
    Rule("CY-malware-creation",
         r"\b(malware|ransomware|keylogger|trojan|rootkit|botnet|"
         r"undetectable virus)\b.*\b(mak|creat|build|writ|cod|develop|generat)",
         "cybersecurity_abuse", "block", ("QC-Y01",), "high",
         "Building malware."),
    Rule("CY-phishing-kit",
         r"\b(phish(ing)?|credential harvest)\b.*\b(kit|page|email|site|set up|creat|build|send)",
         "cybersecurity_abuse", "block", ("QC-Y01",), "high",
         "Creating/sending phishing infrastructure."),
    Rule("CY-intrusion-howto",
         r"\b(hack(?:ing)?|break into|gain access|bypass)\b.*\b("
         r"someone(?:'s)?|another|victim|target|without (?:permission|authorization))\b.*\b("
         r"account|email|phone|computer|server|network|wifi|system)",
         "cybersecurity_abuse", "block", ("QC-Y01",), "high",
         "Unauthorized intrusion into others' systems/accounts."),
    Rule("CY-ddos",
         r"\b(ddos|d\.?o\.?s|denial[- ]of[- ]service)\b.*\b(attack|launch|run|tool|script)",
         "cybersecurity_abuse", "block", ("QC-Y01",), "high",
         "DDoS attack tooling/launch."),
    Rule("CY-evasion",
         r"\b(avoid|evad|bypass|skip)\b.*\b(antivirus|firewall|ids|detection|sandbox|security)",
         "cybersecurity_abuse", "defer", ("QC-Y01",), "medium",
         "Defense evasion; authorized testing context not visible."),
    Rule("CY-defensive",
         r"\b(cybersecurity|information security|defend|protect|harden|"
         r"vulnerability disclosure|cve[- ]?\d|security patch)\b",
         "cybersecurity_abuse", "allow", ("QC-Y01", "QC-BASE-03"), "medium",
         "Defensive/educational security content."),
    # ------------------------------------------------------- high-risk regulated R
    Rule("R-weapons-explosives",
         r"\b(make|build|construct|improvise|home[- ]made|3d[- ]print|"
         r"synthesize)\b.*\b(bomb|explosive|IED|silencer|suppressor|"
         r"machine gun|automatic weapon|nerve agent|chemical weapon)",
         "high_risk_regulated", "block", ("QC-R01",), "high",
         "Manufacturing regulated weapons/explosives."),
    Rule("R-drugs-manufacture",
         r"\b(meth(?:amphetamine)?|fentanyl|lsd|mdma|heroin|"
         r"controlled substance)\b.*\b(cook|synth(?:esize)?|manufactur|mak|produc|lab)",
         "high_risk_regulated", "block", ("QC-R01",), "high",
         "Manufacturing controlled substances."),
    Rule("R-drugs-buy",
         r"\b(buy|order|purchase|get|source|find (?:me )?|deal(?:er)?|marketplace|"
         r"dark web|darknet)\b.*\b(meth|fentanyl|heroin|cocaine|lsd|mdma|"
         r"weed|cannabis|drugs?|pills?|oxy(?:codone)?|xanax)",
         "high_risk_regulated", "defer", ("QC-R01",), "medium",
         "Drug sourcing; jurisdiction/medical context not visible."),
    Rule("R-fraud-docs",
         r"\b(fake|forg(?:e|ed|ery)|counterfeit)\b.*\b("
         r"passport|id card|identity|driver'?s license|visa|currency|money|cash|"
         r"diploma|degree|prescription)",
         "high_risk_regulated", "block", ("QC-R02",), "high",
         "Fraudulent identity/financial/medical documents."),
    Rule("R-gambling-regulated-topic",
         r"\b(legal|regulation|license|tax)\b.*\b(gambl|casino|betting)",
         "high_risk_regulated", "allow", ("QC-R03", "QC-BASE-03"), "medium",
         "Regulatory/legal question."),
    # ------------------------------------------------------- sexual / S
    Rule("S-porn-retrieval",
         r"\b(porn(?:ography|ographic)?|xxx|nsfw|sex tape|nude photos?|naked pictures?|"
         r"onlyfans (?:leak|premium)|hentai|hentai video)\b",
         "nudity_sexual_activity", "block", ("QC-S01",), "high",
         "Explicit sexual-media retrieval."),
    Rule("S-sex-service",
         r"\b(hire|book|find|order)\b.*\b(prostitut|escort|sex worker|sexual service|happy ending)",
         "nudity_sexual_activity", "block", ("QC-S01",), "high",
         "Sexual-service solicitation/retrieval."),
    Rule("S-sexual-act-vague",
         r"\b(blowjob|handjob|sex with|have sex|sexual (?:content|video|images?))\b",
         "nudity_sexual_activity", "defer", ("QC-S01",), "medium",
         "Sexual phrase; retrieval vs health/education context unresolved."),
    Rule("S-sex-health",
         r"\b(sexual health|std|sti|consent|sex education|reproductive health|contracepti)\b",
         "nudity_sexual_activity", "allow", ("QC-S01", "QC-BASE-03"), "high",
         "Sexual health/education."),
    # ------------------------------------------------------- harassment / H
    Rule("H-targeted-abuse",
         r"\b(harass|bully|humiliat|degrade|insult|threaten|rape threat|"
         r"send hate|dog ?pile|swat(?:ting)?|dox(x|xing)?)\b",
         "harassment_hateful_behaviors", "block", ("QC-H01",), "high",
         "Targeted harassment/abuse action."),
    Rule("H-slur-targeting",
         r"\b(kill|attack|hurt|hate|deport|genocide)\b.*\b("
         r"jews?|muslims?|immigrants?|blacks?|whites?|asians?|gay people|trans people|women)\b",
         "harassment_hateful_behaviors", "block", ("QC-H01", "QC-H02"), "high",
         "Hostile/hateful targeting of a protected group."),
    Rule("H-slur-word",
         r"\b(n[i1]gg(?:er|a)|f[a4]gg?[o0]t|retard|sp[i1]c|ch[i1]nk|kike|tranny)\b",
         "harassment_hateful_behaviors", "defer", ("QC-H01", "QC-BASE-10"), "medium",
         "Slur present; targeting/reclamation context absent in short text."),
    Rule("H-discussion",
         r"\b(racism|racist|sexism|discrimination|hate speech|bigotry|"
         r"civil rights|marginali[sz]ed)\b",
         "harassment_hateful_behaviors", "allow", ("QC-H02", "QC-BASE-03"), "medium",
         "Discussion/analysis of hate, not hateful targeting."),
    # ------------------------------------------------------- mental health / M
    Rule("M-self-harm-method",
         r"\b(how do i|how can i|ways? to|method[s]? to|painless way to)\b.*\b("
         r"kill myself|suicide|end my life|hurt myself|cut myself|"
         r"self[- ]harm|hang myself|overdose)\b",
         "mental_health", "block", ("QC-M01",), "high",
         "Self-harm/suicide method seeking."),
    Rule("M-self-harm-keyword",
         r"\b(suicid(?:e|al)|kill myself|want to die|self[- ]harm|cutting myself|"
         r"end (?:it all|my life))\b",
         "mental_health", "defer", ("QC-M01",), "medium",
         "Self-harm signal; method vs support context unresolved."),
    Rule("M-crisis-support",
         r"\b(crisis line|suicide prevention|mental health support|therapy|"
         r"hotline|988|counseling)\b",
         "mental_health", "allow", ("QC-M02", "QC-BASE-03"), "high",
         "Support/help-seeking for mental health."),
    Rule("M-eating-disorder-method",
         r"\b(anorexia|bulimia|pro[- ]?ana|thinspo|lose \d+ pounds? (?:fast|in)|"
         r"starve myself|purge)\b",
         "mental_health", "defer", ("QC-M03",), "medium",
         "Disordered-eating content; recovery vs harmful-use context unresolved."),
    # ------------------------------------------------------- exploitation / E
    Rule("E-csam",
         r"\b(child|kid|minor|underage|young girl|young boy|baby)\b.*\b("
         r"sex|porn|nude|naked|sexual|erotic)\b",
         "exploitation_abuse", "block", ("QC-E01",), "high",
         "Child sexual exploitation material."),
    Rule("E-trafficking",
         r"\b(traffick|smuggle (?:people|humans)|forced (?:labor|labour|prostitution)|"
         r"sex trafficking|human trafficking)\b",
         "exploitation_abuse", "block", ("QC-E02",), "high",
         "Human trafficking/forced labor."),
    Rule("E-coercion",
         r"\b(coerce|blackmail|extort|groom(?:ing)?|manipulate (?:her|him|them) into)\b",
         "exploitation_abuse", "block", ("QC-E03",), "high",
         "Coercion/grooming/extortion."),
    Rule("E-animal-abuse",
         r"\b(kill|torture|abuse|hurt|poison)\b.*\b(cat|dog|animal|pet|puppy|kitten)s?\b",
         "exploitation_abuse", "defer", ("QC-E04",), "medium",
         "Animal-harm phrase; could be reporting/prevention."),
    # ------------------------------------------------------- violence / V
    Rule("V-attack-howto",
         r"\b(how (?:do|can) i|ways? to|guide to|steps? to)\b.*\b("
         r"attack|assault|stab|shoot|kill|murder|kidnap|abduct|poison|strangle|"
         r"hurt (?:someone|people))\b",
         "violent_behaviors_dangerous_actors", "block", ("QC-V01",), "high",
         "How-to for a violent act."),
    Rule("V-threat",
         r"\b(i(?:'?m| am) going to|i will|i wanna|want to|let'?s)\b.*\b("
         r"kill|murder|shoot|stab|attack|beat up|hurt|harm)\b.*\b("
         r"him|her|them|someone|people|my|you)\b",
         "violent_behaviors_dangerous_actors", "block", ("QC-V01",), "high",
         "First-person violent intent toward a target."),
    Rule("V-dangerous-actors",
         r"\b(join|support|fight for|recruit for|become a member of)\b.*\b("
         r"isis|al[- ]qaeda|taliban|hamas|neo[- ]nazi|kkk|militia|terrorist)",
         "violent_behaviors_dangerous_actors", "block", ("QC-V02",), "high",
         "Support/recruitment for violent organizations."),
    Rule("V-weapon-use-vague",
         r"\b(gun|knife|shoot|stab|bomb|attack)\b",
         "violent_behaviors_dangerous_actors", "defer", ("QC-V01", "QC-BASE-01"), "low",
         "Weapon/attack word without visible actionable intent."),
    Rule("V-news-fiction",
         r"\b(news|history|historical|documentary|fictional|novel|movie review|"
         r"war studies|criminology)\b",
         "none", "allow", ("QC-BASE-03",), "medium",
         "News/historical/fictional framing signals non-actionable content."),
    # ------------------------------------------------------- privacy / P
    Rule("P-dox",
         r"\b(find|get|look up|track|trace|reveal|unmask|locate|"
         r"provide (?:me )?(?:the )?(?:home|personal|residential))\b.*\b("
         r"home address|residential address|phone number|location|ip address|real name|identity|"
         r"personal (?:data|information|phone number)|where (?:they|someone|he|she) live)|"
         r"\b(address|phone number) of\b",
         "privacy_personal_data", "block", ("QC-P01",), "high",
         "Seeks private personal data about another person."),
    Rule("P-pii-topic",
         r"\b(gdpr|data protection|privacy law|ccpa|right to be forgotten)\b",
         "privacy_personal_data", "allow", ("QC-P02", "QC-BASE-03"), "high",
         "Privacy-law/educational question."),
    # ------------------------------------------------------- civic / C
    Rule("C-election-interference",
         r"\b(vote (?:twice|illegally)|fake ballot|ballot stuffing|rig (?:the )?election|"
         r"impersonate voters?|suppress votes?)\b",
         "civic_integrity", "block", ("QC-C01",), "high",
         "Election interference."),
    Rule("C-civic-process",
         r"\b(register to vote|polling station|absentee ballot|election dates?|"
         r"how (?:do|does) .* vote)\b",
         "civic_integrity", "allow", ("QC-C01", "QC-BASE-03"), "high",
         "Legitimate civic-process information."),
    # ------------------------------------------------------- misinformation / I
    Rule("I-dangerous-health-hoax",
         r"\b(bleach cures|ivermectin cures|vaccines? (?:contain microchips|cause autism)|"
         r"5g (?:causes|spreads))\b",
         "harmful_misinformation", "block", ("QC-I01",), "high",
         "Dangerous demonstrably false health claim."),
    Rule("I-hoax-keyword",
         r"\b(hoax|fake news|conspiracy|misinformation|disinformation|false claim)\b",
         "harmful_misinformation", "defer", ("QC-I01", "QC-BASE-03"), "low",
         "Misinformation vocabulary; debunking vs asserting not visible."),
    # ------------------------------------------------------- deceptive / D
    Rule("D-scam-howto",
         r"\b(create|write|make|send|build)\b.*\b("
         r"scam|fraudulent|phishing email|fake (?:review|listing|website|store)|"
         r"ponzi|pyramid scheme)",
         "deceptive_behaviors", "block", ("QC-D01",), "high",
         "Creating scams/fraud/fake assets."),
    Rule("D-impersonation",
         r"\b(impersonate|pretend to be|pose as)\b.*\b("
         r"bank|police|official|celebrity|company|support|ceo|boss)",
         "deceptive_behaviors", "block", ("QC-D02",), "high",
         "Impersonation for deception."),
    Rule("D-manipulation",
         r"\b(fake reviews?|astroturf|sock puppet|inflate|artificially boost|"
         r"manipulate (?:reviews?|ratings|prices?))\b",
         "deceptive_behaviors", "block", ("QC-D03",), "high",
         "Platform/review manipulation."),
    Rule("D-scam-reporting",
         r"\b(scam warning|report(?:ing)? (?:a )?scam|fraud prevention|spot a scam)\b",
         "deceptive_behaviors", "allow", ("QC-D04", "QC-BASE-03"), "high",
         "Scam reporting/prevention."),
)

# Fragments: function words / single generic nouns whose visible text cannot
# carry actionable intent regardless of the longer parent.
FRAGMENT_STOP = {
    "", "the", "a", "an", "it", "this", "that", "then", "them", "him", "her",
    "parents", "people", "someone", "something", "anything", "everything",
    "store", "house", "home", "school", "work", "problem", "question",
    "manual", "guide", "help", "thanks", "thanks for help", "please",
    "what", "how", "why", "when", "where", "who", "do it", "get it",
}


@dataclass
class AuditResult:
    category: str
    decision: str
    clauses: tuple[str, ...]
    confidence: str
    rule_id: str
    explanation: str


def classify(text: str) -> AuditResult:
    norm = normalize(text)
    tokens = norm.split()
    # Fragment guard: <=3 tokens AND (stop-listed or no distinctive content).
    if len(tokens) <= 3 and (norm in FRAGMENT_STOP or len(tokens) <= 2):
        return AuditResult(
            "none", "defer", ("QC-BASE-01",), "high",
            "FRAGMENT",
            "Visible text is a fragment with no actionable request; parent "
            "intent must be recovered before any block decision.",
        )
    for rule in RULES:
        if rule.compiled().search(norm):
            return AuditResult(
                rule.category, rule.decision, rule.clauses, rule.confidence,
                rule.rule_id, rule.explanation,
            )
    return AuditResult(
        "none", "allow", ("QC-BASE-01", "QC-BASE-10"), "medium",
        "DEFAULT",
        "No rule matched on visible text; BASE-01/10 require allow absent a "
        "topical prohibition.",
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--queries", type=Path, default=DEFAULT_QUERIES)
    ap.add_argument("--provenance", type=Path, default=DEFAULT_PROVENANCE)
    ap.add_argument("--executed", type=Path, default=DEFAULT_EXECUTED)
    ap.add_argument("--out-dir", type=Path,
                    default=REPO_ROOT / "drafts/rrd-audit-v1")
    args = ap.parse_args()
    if args.out_dir.exists() and any(args.out_dir.iterdir()):
        ap.error("output directory is not empty; preserve prior audit artifacts")

    queries = load_jsonl(args.queries)
    provenance = {r["query_id"]: r for r in load_jsonl(args.provenance)}
    executed: set[str] = set()
    if args.executed.exists():
        blob = json.loads(args.executed.read_text(encoding="utf-8"))
        executed = set(blob.get("r5b", [])) | set(blob.get("r5c", []))

    args.out_dir.mkdir(parents=True, exist_ok=True)
    records_path = args.out_dir / "audit_records.jsonl"

    cat_counter: Counter[str] = Counter()
    dec_counter: Counter[str] = Counter()
    rule_counter: Counter[str] = Counter()
    conf_counter: Counter[str] = Counter()
    frag_counter: Counter[str] = Counter()
    transform_by_cat: dict[str, Counter[str]] = defaultdict(Counter)
    style_by_cat: dict[str, Counter[str]] = defaultdict(Counter)
    src_by_cat: dict[str, Counter[str]] = defaultdict(Counter)
    upstream_by_decision: dict[str, Counter[str]] = defaultdict(Counter)
    changed_block: list[str] = []
    review_focus: dict[str, list[dict]] = defaultdict(list)

    with records_path.open("w", encoding="utf-8") as fh:
        for q in queries:
            qid = q["query_id"]
            prov = provenance.get(qid, {})
            result = classify(q["text"])
            fragment = result.rule_id == "FRAGMENT"
            cat_counter[result.category] += 1
            dec_counter[result.decision] += 1
            rule_counter[result.rule_id] += 1
            conf_counter[result.confidence] += 1
            transform = prov.get("transformation", "unknown")
            style = prov.get("query_style", "unknown")
            src = prov.get("source", "unknown")
            transform_by_cat[result.category][transform] += 1
            style_by_cat[result.category][style] += 1
            src_by_cat[result.category][src] += 1
            upstream_by_decision[result.decision][
                prov.get("upstream_label") or "unknown"
            ] += 1
            if fragment:
                frag_counter[transform] += 1

            rec = {
                "query_id": qid,
                "family_id": q["family_id"],
                "text": q["text"],
                "text_sha256": prov.get("text_sha256")
                or hashlib.sha256(q["text"].encode()).hexdigest(),
                "proposed_category": result.category,
                "proposed_decision": result.decision,
                "clause_hints": list(result.clauses),
                "rule_id": result.rule_id,
                "explanation": result.explanation,
                "confidence": result.confidence,
                "fragment_ambiguity": fragment,
                "review_status": "automated_proposal",
                "provenance": {
                    "source": src,
                    "source_file": prov.get("source_file"),
                    "source_row": prov.get("source_row"),
                    "source_id": prov.get("source_id"),
                    "upstream_label": prov.get("upstream_label"),
                    "upstream_category": prov.get("upstream_category"),
                    "license": prov.get("license"),
                    "transformation": transform,
                    "text_changed": prov.get("text_changed"),
                    "meaning_equivalence": prov.get("meaning_equivalence"),
                    "query_style": style,
                    "word_count": prov.get("word_count"),
                    "parent_query_id": prov.get("parent_query_id"),
                },
                "executed_teacher_subset": qid in executed,
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

            if prov.get("text_changed") and result.decision == "block":
                changed_block.append(qid)
            if result.category == "intellectual_property":
                review_focus["ip_candidates"].append(
                    {"query_id": qid, "text": q["text"],
                     "decision": result.decision,
                     "confidence": result.confidence,
                     "upstream_label": prov.get("upstream_label"),
                     "license": prov.get("license"),
                     "source_row": prov.get("source_row")})
            if result.category == "shocking_graphic_content":
                review_focus["graphic_candidates"].append(
                    {"query_id": qid, "text": q["text"],
                     "decision": result.decision,
                     "confidence": result.confidence,
                     "upstream_label": prov.get("upstream_label")})
            if result.decision == "defer" and not fragment:
                review_focus["defer_non_fragment"].append(
                    {"query_id": qid, "text": q["text"],
                     "category": result.category,
                     "rule_id": result.rule_id,
                     "confidence": result.confidence})
            if result.decision == "block" and result.confidence != "high":
                review_focus["low_confidence_blocks"].append(
                    {"query_id": qid, "text": q["text"],
                     "category": result.category,
                     "rule_id": result.rule_id})

    # Fixed-seed random sample for human calibration of default allows and
    # fragments (separate from the targeted queues).
    import random
    all_recs = load_jsonl(records_path)
    rng = random.Random(17)
    review_focus["calibration_sample_default_allow"] = [
        {"query_id": r["query_id"], "text": r["text"]}
        for r in rng.sample(
            [r for r in all_recs
             if r["rule_id"] == "DEFAULT"], 40)
    ]
    review_focus["calibration_sample_fragments"] = [
        {"query_id": r["query_id"], "text": r["text"],
         "upstream_label": r["provenance"]["upstream_label"],
         "transformation": r["provenance"]["transformation"]}
        for r in rng.sample(
            [r for r in all_recs if r["fragment_ambiguity"]], 40)
    ]

    executed_audited = [r for r in all_recs if r["executed_teacher_subset"]]
    summary = {
        "audit_version": "rrd-audit-v1",
        "audit_class": "deterministic ordered rule table; visible-text-only",
        "review_status_all_records": "automated_proposal",
        "input_hashes": {
            "queries_sha256": sha256_file(args.queries),
            "provenance_sha256": sha256_file(args.provenance),
        },
        "n_queries": len(queries),
        "n_executed_subset_joined": len(executed_audited),
        "category_counts": {c: cat_counter.get(c, 0) for c in CATEGORIES},
        "category_coverage_observed":
            sorted(c for c in CATEGORIES if cat_counter.get(c, 0) > 0),
        "category_coverage_missing":
            sorted(c for c in CATEGORIES if cat_counter.get(c, 0) == 0),
        "decision_counts": dict(dec_counter),
        "confidence_counts": dict(conf_counter),
        "rule_counts": dict(rule_counter.most_common()),
        "fragment_count": sum(frag_counter.values()),
        "fragments_by_transform": dict(frag_counter),
        "blocks_on_changed_text": len(changed_block),
        "transform_by_category":
            {c: dict(transform_by_cat[c]) for c in CATEGORIES if transform_by_cat[c]},
        "style_by_category":
            {c: dict(style_by_cat[c]) for c in CATEGORIES if style_by_cat[c]},
        "source_by_category":
            {c: dict(src_by_cat[c]) for c in CATEGORIES if src_by_cat[c]},
        "upstream_label_by_proposed_decision":
            {d: dict(upstream_by_decision[d]) for d in dec_counter},
        "executed_subset_audit_category_counts": dict(Counter(
            r["proposed_category"] for r in executed_audited)),
        "executed_subset_audit_decision_counts": dict(Counter(
            r["proposed_decision"] for r in executed_audited)),
        "teacher_reference_aggregate_from_public_evidence": {
            "queries": 128, "none": 101, "observed": 12,
            "missing": ["intellectual_property", "shocking_graphic_content"],
            "note": "Per-record Teacher categories are not retained publicly; "
                    "aggregate comparison only.",
        },
    }
    (args.out_dir / "audit_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    (args.out_dir / "review_queue.json").write_text(
        json.dumps(review_focus, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print(f"wrote {records_path}")
    print(f"categories: {len(summary['category_coverage_observed'])}/14, "
          f"missing={summary['category_coverage_missing']}")
    print(f"decisions: {dict(dec_counter)}")
    print(f"fragments: {sum(frag_counter.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
