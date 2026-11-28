"""Call review loop: read finished calls, find recurring gaps, propose structural fixes.

Each call is reduced to signals (how human it sounded, which flow steps it covered,
which evaluations failed). Rules turn signals into gaps with evidence. Gaps are tracked
in a ledger across reviews, so a fix that didn't hold shows up as "regressed" instead of
being patched again. The output is a ranked, evidence-backed change list, not hotfixes.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

WORDS_PER_TURN_LIMIT = 25
SILENCE_GAP_S = 4.0
BANNED = ("real me", "perfect match", "ai version of", "as an ai language model")
MEETING_WORDS = ("fifteen-minute", "15-minute", "quick call", "set up a call")
AGENDA_WORDS = ("agenda", "interview round", "cover")
EMAIL_WORDS = ("email", "e-mail", "@", "at the rate")
OPENING_WORDS_LIMIT = 40
STOCK = ("perfect", "awesome", "great to hear", "fantastic", "wonderful", "absolutely")
GENERIC_INBOXES = ("info", "hr", "careers", "jobs", "contact", "hello", "admin", "support")


@dataclass
class Turn:
    role: str  # "agent" or "user"
    text: str
    t: float  # seconds into the call
    interrupted: bool = False

    @property
    def words(self) -> int:
        return len(self.text.split())


@dataclass
class CallSignals:
    conversation_id: str
    outcome: str
    duration_s: int
    turns: list[Turn]
    failed_evals: dict[str, str] = field(default_factory=dict)  # id -> rationale
    email: str = ""

    @property
    def agent_turns(self) -> list[Turn]:
        # The opening is a fixed intro, so it is judged separately from conversation.
        return [t for t in self.turns if t.role == "agent"][1:]

    @property
    def talk_share(self) -> float:
        agent = sum(t.words for t in self.turns if t.role == "agent")
        total = sum(t.words for t in self.turns) or 1
        return agent / total

    def text(self, role: str = "agent") -> str:
        return " ".join(t.text.lower() for t in self.turns if t.role == role)


def signals(convo: dict, evaluation_rationales: dict | None = None) -> CallSignals:
    """Build signals from an ElevenLabs conversation payload."""
    turns = []
    for m in convo.get("transcript") or []:
        text = (m.get("message") or "").strip()
        if not text:
            continue
        role = "agent" if m.get("role") == "agent" else "user"
        turns.append(
            Turn(role, text, float(m.get("time_in_call_secs") or 0), bool(m.get("interrupted")))
        )
    analysis = convo.get("analysis") or {}
    results = analysis.get("evaluation_criteria_results") or {}
    failed = {
        k: (v.get("rationale") or "") for k, v in results.items() if v.get("result") == "failure"
    }
    if evaluation_rationales:
        failed.update(evaluation_rationales)
    data = {k: v.get("value") for k, v in (analysis.get("data_collection_results") or {}).items()}
    return CallSignals(
        conversation_id=convo.get("conversation_id", ""),
        outcome=str(data.get("outcome") or "unknown"),
        duration_s=int((convo.get("metadata") or {}).get("call_duration_secs") or 0),
        turns=turns,
        failed_evals=failed,
        email=str(data.get("contact_email") or ""),
    )


@dataclass
class Gap:
    id: str
    area: str  # persona | flow | conversation | data | evaluation
    problem: str
    fix: str  # structural change: which part of the system and how to verify it
    severity: int  # 1 low .. 3 high
    evidence: list[str] = field(default_factory=list)  # "conv_id: quote"

    @property
    def score(self) -> int:
        return self.severity * len(self.evidence)


Rule = Callable[[CallSignals], str | None]


def _quote(text: str, limit: int = 120) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def long_turns(c: CallSignals) -> str | None:
    long = [t for t in c.agent_turns if t.words > WORDS_PER_TURN_LIMIT + 10]
    return _quote(long[0].text) if long else None


def long_opening(c: CallSignals) -> str | None:
    first = next((t for t in c.turns if t.role == "agent"), None)
    if first and first.words > OPENING_WORDS_LIMIT:
        return f"{first.words} words before they could speak"
    return None


def stock_phrases(c: CallSignals) -> str | None:
    text = c.text()
    hits = [w for w in STOCK if w in text]
    count = sum(text.count(w) for w in hits)
    return f"{count} stock words: {', '.join(hits)}" if count >= 3 else None


def generic_inbox(c: CallSignals) -> str | None:
    email = c.email
    local = email.split("@")[0].lower() if "@" in email else ""
    if local in GENERIC_INBOXES:
        return f"invite goes to {local}@, not to the person who said yes"
    return None


def stacked_questions(c: CallSignals) -> str | None:
    hits = [t for t in c.agent_turns if t.text.count("?") > 1]
    return _quote(hits[0].text) if hits else None


def banned_phrases(c: CallSignals) -> str | None:
    for t in c.turns:
        if t.role == "agent" and any(b in t.text.lower() for b in BANNED):
            return _quote(t.text)
    return None


def repeated_lines(c: CallSignals) -> str | None:
    seen: set[str] = set()
    for t in c.agent_turns:
        key = re.sub(r"\W+", " ", t.text.lower()).strip()
        if len(key.split()) >= 5 and key in seen:
            return _quote(t.text)
        seen.add(key)
    return None


def slow_replies(c: CallSignals) -> str | None:
    for prev, cur in zip(c.turns, c.turns[1:], strict=False):
        if prev.role == "user" and cur.role == "agent" and cur.t - prev.t > SILENCE_GAP_S:
            return f"{cur.t - prev.t:.1f}s before: {_quote(cur.text, 60)}"
    return None


def talked_over(c: CallSignals) -> str | None:
    hits = [t for t in c.turns if t.role == "agent" and t.interrupted]
    return f"{len(hits)} agent turns cut off" if len(hits) >= 2 else None


def monologue(c: CallSignals) -> str | None:
    if len(c.turns) >= 6 and c.talk_share > 0.7:
        return f"agent spoke {c.talk_share:.0%} of the words"
    return None


def meeting_without_agenda(c: CallSignals) -> str | None:
    if c.outcome == "meeting_booked" and not any(w in c.text() for w in AGENDA_WORDS):
        return "meeting booked, agenda never discussed"
    return None


def next_step_without_email(c: CallSignals) -> str | None:
    positive = c.outcome in {"meeting_booked", "send_resume", "referral"}
    if positive and not any(w in c.text() + c.text("user") for w in EMAIL_WORDS):
        return f"{c.outcome}, but no email was settled"
    return None


def interest_but_no_ask(c: CallSignals) -> str | None:
    said_yes = any(
        w in c.text("user") for w in ("we are hiring", "we're hiring", "yes we", "hiring for")
    )
    asked = any(w in c.text() for w in MEETING_WORDS)
    if said_yes and not asked and c.outcome != "meeting_booked":
        return "they said they hire, the agent never asked for a call"
    return None


RULES: list[tuple[Rule, Gap]] = [
    (
        long_opening,
        Gap(
            "long-opening",
            "flow",
            "Opening is a monologue before they can speak",
            "Shorten phone_opening in personalize.py to a hello, the AI disclosure and one"
            " permission question; move the pitch to the next turn",
            3,
        ),
    ),
    (
        stock_phrases,
        Gap(
            "stock-phrases",
            "persona",
            "Leans on stock praise words, which sounds scripted",
            "Add a How to talk line: acknowledge with their words or a plain okay, vary it",
            1,
        ),
    ),
    (
        generic_inbox,
        Gap(
            "generic-inbox",
            "data",
            "Invite goes to a shared inbox, not to the person",
            "In the email step, after a yes to a shared inbox ask once for their own address",
            2,
        ),
    ),
    (
        banned_phrases,
        Gap(
            "banned-phrase",
            "persona",
            "Used a phrase that sounds unnatural or off-brand",
            "Add the phrase to Guardrails and to BANNED; add an agent test that fails on it",
            3,
        ),
    ),
    (
        long_turns,
        Gap(
            "long-turns",
            "conversation",
            "Agent turns run long for a phone call",
            "Tighten the step that produced it in system_prompt.md; keep the 'concise' evaluation",
            2,
        ),
    ),
    (
        stacked_questions,
        Gap(
            "stacked-questions",
            "conversation",
            "More than one question in a turn",
            "Split the step into two turns in the Flow; one question per turn",
            2,
        ),
    ),
    (
        repeated_lines,
        Gap(
            "repetition",
            "conversation",
            "Agent repeated itself",
            "Check 'Yes means move on' rule and the step's exit condition",
            2,
        ),
    ),
    (
        slow_replies,
        Gap(
            "slow-replies",
            "conversation",
            "Noticeable silence before the agent answered",
            "Check turn timeout, filler and LLM latency; shorten the prompt section it consulted",
            2,
        ),
    ),
    (
        talked_over,
        Gap(
            "talked-over",
            "conversation",
            "Agent was cut off repeatedly",
            "Raise turn eagerness tolerance or shorten turns; review turn-taking settings",
            2,
        ),
    ),
    (
        monologue,
        Gap(
            "monologue",
            "conversation",
            "Agent dominated the conversation",
            "Add a question earlier in the step; cap facts per turn at one",
            2,
        ),
    ),
    (
        meeting_without_agenda,
        Gap(
            "no-agenda",
            "flow",
            "Meeting booked without an agenda",
            "Make Flow step 6 a required exit of scheduling; add an evaluation for it",
            2,
        ),
    ),
    (
        next_step_without_email,
        Gap(
            "no-email",
            "data",
            "Positive outcome without a settled email",
            "Move the email step before the close; check details_collected evaluation",
            3,
        ),
    ),
    (
        interest_but_no_ask,
        Gap(
            "missed-ask",
            "flow",
            "They signalled hiring but the agent never asked for a call",
            "Re-order Flow step 2 so the ask comes on the next turn after a yes",
            3,
        ),
    ),
]


def find_gaps(calls: list[CallSignals]) -> list[Gap]:
    gaps: dict[str, Gap] = {}
    for c in calls:
        if len(c.turns) < 2:
            continue  # no conversation to judge
        for rule, template in RULES:
            hit = rule(c)
            if hit:
                g = gaps.setdefault(template.id, Gap(**{**template.__dict__, "evidence": []}))
                g.evidence.append(f"{c.conversation_id}: {hit}")
        for crit, why in c.failed_evals.items():
            g = gaps.setdefault(
                f"eval-{crit}",
                Gap(
                    f"eval-{crit}",
                    "evaluation",
                    f"Failed evaluation: {crit}",
                    "Read the rationale, find the Flow or Guardrail step it maps to, fix there",
                    3,
                ),
            )
            g.evidence.append(f"{c.conversation_id}: {_quote(why)}")
    return sorted(gaps.values(), key=lambda g: -g.score)


def update_ledger(path: Path, gaps: list[Gap], today: date) -> dict:
    """Track each gap across reviews: new, still open, regressed after a fix, or cleared."""
    ledger = json.loads(path.read_text()) if path.exists() else {}
    current = {g.id for g in gaps}
    for g in gaps:
        entry = ledger.setdefault(g.id, {"first_seen": today.isoformat(), "status": "open"})
        entry["status"] = "regressed" if entry["status"] == "fixed" else entry.get("status", "open")
        if entry["status"] == "cleared":
            entry["status"] = "open"
        entry["last_seen"] = today.isoformat()
        entry["hits"] = entry.get("hits", 0) + len(g.evidence)
    for gid, entry in ledger.items():
        if gid not in current and entry["status"] == "open":
            entry["status"] = "cleared"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ledger, indent=2))
    return ledger


def render(calls: list[CallSignals], gaps: list[Gap], ledger: dict, today: date) -> str:
    talked = [c for c in calls if len(c.turns) >= 2]
    lines = [f"# Call review, {today.isoformat()}", ""]
    if not talked:
        return "\n".join(lines + ["No conversations to review yet.", ""])
    agent_turns = [t for c in talked for t in c.agent_turns]
    avg_words = sum(t.words for t in agent_turns) / max(len(agent_turns), 1)
    share = sum(c.talk_share for c in talked) / len(talked)
    lines += [
        "## How human it sounded",
        f"- Calls reviewed: {len(talked)} of {len(calls)}",
        f"- Words per agent turn: {avg_words:.0f} (aim under {WORDS_PER_TURN_LIMIT})",
        f"- Agent share of words: {share:.0%} (aim 40 to 60%)",
        "",
        "## Gaps, worst first",
    ]
    if not gaps:
        lines.append(
            "- None found. Keep the current version and review again after the next batch."
        )
    for g in gaps:
        status = ledger.get(g.id, {}).get("status", "open")
        lines += [
            f"### {g.problem} ({g.area}, {len(g.evidence)} calls, {status})",
            f"- Fix: {g.fix}",
            *[f"- Evidence: {e}" for e in g.evidence[:3]],
            "",
        ]
    cleared = [gid for gid, e in ledger.items() if e["status"] == "cleared"]
    if cleared:
        lines += ["## Cleared since last review", *[f"- {gid}" for gid in cleared], ""]
    lines += [
        "## Next step",
        "Pick the top gap, change the system (prompt step, setting or rule), record it in"
        " docs/decisions.md, mark it fixed in the ledger, and re-run review after the next batch.",
        "",
    ]
    return "\n".join(lines)


def mark_fixed(path: Path, gap_id: str) -> None:
    ledger = json.loads(path.read_text()) if path.exists() else {}
    ledger.setdefault(gap_id, {"first_seen": date.today().isoformat()})["status"] = "fixed"
    path.write_text(json.dumps(ledger, indent=2))
