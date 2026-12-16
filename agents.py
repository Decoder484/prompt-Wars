"""Agent orchestration, Gemini integration, deterministic checks and demo mode."""
from __future__ import annotations
import json, os, re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Iterator
from pydantic import BaseModel, Field, field_validator

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

class EventRequest(BaseModel):
    event_type: str = Field(min_length=2, max_length=100)
    date: str
    budget: Decimal = Field(gt=0, le=Decimal("100000000"))
    guests: int = Field(gt=0, le=100000)
    venue_type: str = Field(default="Indoor", max_length=30)
    notes: str = Field(default="", max_length=1500)

    @field_validator("date")
    @classmethod
    def valid_date(cls, value: str) -> str:
        try: date.fromisoformat(value)
        except ValueError as exc: raise ValueError("Date must use YYYY-MM-DD format") from exc
        return value

class RefineRequest(BaseModel):
    plan: dict[str, Any]
    instruction: str = Field(min_length=3, max_length=1000)
    event: EventRequest


def resolve_api_key(header_key: str | None = None) -> str | None:
    return (header_key or os.getenv("GEMINI_API_KEY") or "").strip() or None


def _gemini_json(system: str, payload: dict[str, Any], api_key: str) -> dict[str, Any]:
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=MODEL,
        contents=json.dumps(payload, ensure_ascii=False, default=str),
        config=types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.25,
            response_mime_type="application/json",
        ),
    )
    raw = response.text or ""
    match = re.search(r"\{.*\}", raw, re.S)
    if not match: raise ValueError("Gemini returned no valid JSON object")
    data = json.loads(match.group(0))
    if not isinstance(data, dict): raise ValueError("Gemini response must be a JSON object")
    return data

MASTER_PROMPT = """You are Mastermind, an experienced event-planning lead. Decompose the event into exactly three workstreams: schedule, budget, checklist. Consider event type, date, INR budget, guest count, venue type and notes. Return JSON only: {\"tasks\":[{\"name\":\"schedule|budget|checklist\",\"goal\":\"...\",\"constraints\":[\"...\"],\"done_when\":\"...\"}]}"""
WORK_PROMPT = """You are Workhorse, an operations planner. Create a practical event plan. Budget line items must sum exactly to the provided INR budget. Schedule uses 24-hour HH:MM and must not overlap. Scale quantities to guests. Include venue, food/water, AV/power, permissions, first aid, accessibility and cleanup as relevant. Return JSON only with keys schedule:[{start,end,activity,owner}], budget:[{category,amount,note}], checklist:[{item,due,priority}], risks:[{risk,mitigation,level}]."""
DEVIL_PROMPT = """You are Devil's Advocate, a strict auditor. Review budget arithmetic, schedule order and overlap, guest-scaled quantities, safety, permits, first aid, accessibility and cleanup. Return JSON only: {\"approved\":boolean,\"issues\":[{\"area\":\"budget|schedule|checklist|risks\",\"severity\":\"high|medium|low\",\"problem\":\"...\",\"fix_hint\":\"...\"}]}. Approve only when no high-severity issue remains. Do not claim real-world permits are obtained; identify them as tasks to verify."""


def _demo_plan(ev: EventRequest) -> dict[str, Any]:
    total = Decimal(ev.budget).quantize(Decimal("0.01"))
    # Percentages sum to 100; assign rounding remainder to final category.
    specs = [("Venue & infrastructure", 25), ("Food & hydration", 30), ("Audio-visual & power", 12), ("Speakers & activities", 10), ("Safety & permissions", 8), ("Marketing & materials", 7), ("Contingency", 8)]
    amounts = [(name, (total * Decimal(p) / 100).quantize(Decimal("0.01"))) for name,p in specs]
    amounts[-1] = (amounts[-1][0], amounts[-1][1] + total - sum((a for _,a in amounts), Decimal("0")))
    budget = [{"category": n, "amount": float(a), "note": f"Planning estimate ({p}% allocation)"} for (n,p),(_,a) in zip(specs,amounts)]
    schedule = [
        {"start":"09:00","end":"09:30","activity":"Registration, welcome desk and attendee check-in","owner":"Registration team"},
        {"start":"09:30","end":"09:45","activity":"Welcome, safety briefing and event overview","owner":"Host / coordinator"},
        {"start":"09:45","end":"11:00","activity":"Main session, keynote or opening activities","owner":"Program team"},
        {"start":"11:00","end":"11:20","activity":"Refreshment and networking break","owner":"Hospitality team"},
        {"start":"11:20","end":"13:00","activity":"Workshops, competitions or core activities","owner":"Activity leads"},
        {"start":"13:00","end":"14:00","activity":"Lunch and hydration break","owner":"Catering team"},
        {"start":"14:00","end":"15:30","activity":"Team activity, demonstrations or cultural program","owner":"Program team"},
        {"start":"15:30","end":"16:00","activity":"Awards, closing remarks and feedback","owner":"Host / coordinator"},
        {"start":"16:00","end":"16:30","activity":"Managed dispersal and venue handover","owner":"Operations team"},
    ]
    checklist = [
        {"item":"Confirm venue booking, capacity, accessibility and emergency exits","due":"7 days before","priority":"high"},
        {"item":f"Confirm catering and drinking water for {ev.guests} guests plus a reasonable buffer","due":"3 days before","priority":"high"},
        {"item":"Verify required permissions, insurance and venue safety rules with the relevant authority","due":"7 days before","priority":"high"},
        {"item":"Arrange first-aid kit, emergency contacts and named safety lead","due":"2 days before","priority":"high"},
        {"item":"Test microphones, projector, internet and backup power","due":"1 day before","priority":"medium"},
        {"item":"Prepare registration list, signage, badges and feedback form","due":"1 day before","priority":"medium"},
        {"item":"Assign cleanup team and confirm waste segregation / venue handover","due":"Event day","priority":"medium"},
    ]
    risks = [
        {"risk":"Attendance exceeds planned capacity","mitigation":"Use RSVP cap, live headcount and a documented overflow plan.","level":"high"},
        {"risk":"Power, AV or connectivity failure","mitigation":"Test equipment in advance and keep backup cables, offline slides and power support.","level":"medium"},
        {"risk":"Medical or safety incident","mitigation":"Identify first-aid lead, emergency exits and escalation contacts before doors open.","level":"high"},
    ]
    return {"schedule":schedule,"budget":budget,"checklist":checklist,"risks":risks}


def hard_checks(plan: dict[str, Any], total: Decimal | float) -> list[dict[str,str]]:
    errors: list[dict[str,str]] = []
    try:
        rows = plan["budget"]
        if not rows: raise ValueError()
        actual = sum((Decimal(str(x["amount"])) for x in rows), Decimal("0"))
        expected = Decimal(str(total)).quantize(Decimal("0.01"))
        if abs(actual - expected) > Decimal("0.01"):
            errors.append({"area":"budget","severity":"high","problem":f"Budget totals ₹{actual}, expected ₹{expected}.","fix_hint":"Adjust line items so they sum to the exact total budget."})
        if any(Decimal(str(x["amount"])) < 0 for x in rows): raise ValueError()
    except Exception:
        errors.append({"area":"budget","severity":"high","problem":"Budget data is missing or invalid.","fix_hint":"Provide non-negative numeric amounts and categories."})
    try:
        rows = sorted(plan["schedule"], key=lambda x: _minutes(x["start"]))
        if not rows: raise ValueError()
        for item in rows:
            if _minutes(item["start"]) >= _minutes(item["end"]):
                errors.append({"area":"schedule","severity":"high","problem":f"Invalid time range for {item.get('activity','activity')}.","fix_hint":"Ensure end time is after start time."})
        for a,b in zip(rows, rows[1:]):
            if _minutes(a["end"]) > _minutes(b["start"]):
                errors.append({"area":"schedule","severity":"high","problem":f"{a.get('activity','Activity')} overlaps {b.get('activity','next activity')}.","fix_hint":"Move one activity so time slots do not overlap."})
    except Exception:
        errors.append({"area":"schedule","severity":"high","problem":"Schedule times are missing or invalid.","fix_hint":"Use valid 24-hour HH:MM start and end times."})
    for key in ("checklist","risks"):
        if not isinstance(plan.get(key), list) or not plan[key]:
            errors.append({"area":key,"severity":"medium","problem":f"{key.title()} is empty or missing.","fix_hint":f"Add actionable {key} items."})
    return errors


def _minutes(value: str) -> int:
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", str(value)): raise ValueError("Invalid HH:MM")
    h,m = map(int, value.split(":")); return h*60+m


def _normalise_plan(plan: dict[str, Any]) -> dict[str, Any]:
    for key in ("schedule","budget","checklist","risks"):
        if not isinstance(plan.get(key), list): plan[key] = []
    return plan


def iter_plan_events(ev: EventRequest, api_key: str | None = None) -> Iterator[dict[str, Any]]:
    event = ev.model_dump(mode="json")
    log: list[dict[str,str]] = []
    def say(agent: str, msg: str):
        item={"agent":agent,"msg":msg}; log.append(item); return {"type":"log",**item}
    try:
        yield say("Mastermind", "Breaking the brief into schedule, budget and checklist workstreams.")
        if api_key:
            try:
                tasks = _gemini_json(MASTER_PROMPT, event, api_key)
                yield say("Mastermind", "Created the three planning workstreams.")
                yield say("Workhorse", "Building the event blueprint with the Gemini model.")
                plan = _normalise_plan(_gemini_json(WORK_PROMPT, {"event":event,"tasks":tasks}, api_key))
            except Exception as exc:
                yield say("System", f"Live Gemini request failed; switching to demo mode: {str(exc)[:180]}")
                plan = _demo_plan(ev)
        else:
            yield say("System", "Demo mode enabled: no API key supplied. Using deterministic sample planning data.")
            yield say("Workhorse", "Creating a sample schedule, budget, checklist and risk register.")
            plan = _demo_plan(ev)
        approved = False
        issues: list[dict[str,str]] = []
        for rnd in range(1,4):
            yield say("Devil's Advocate", f"Audit round {rnd}: checking budget arithmetic, schedule and readiness.")
            issues = hard_checks(plan, ev.budget)
            if api_key:
                try:
                    review = _gemini_json(DEVIL_PROMPT, {"event":event,"plan":plan}, api_key)
                    issues.extend(review.get("issues", []))
                    approved = bool(review.get("approved")) and not any(x.get("severity")=="high" for x in issues)
                except Exception:
                    approved = not any(x.get("severity")=="high" for x in issues)
            else:
                approved = not any(x.get("severity")=="high" for x in issues)
            if approved:
                yield say("Devil's Advocate", f"Round {rnd}: automated checks passed; no high-severity issue remains.")
                break
            for issue in issues: yield say("Devil's Advocate", f"{issue.get('severity','medium').upper()} · {issue.get('area','general')}: {issue.get('problem','Issue found')}")
            if api_key and rnd < 3:
                yield say("Workhorse", "Revising the plan against audit feedback.")
                try: plan = _normalise_plan(_gemini_json(WORK_PROMPT, {"event":event,"previous_plan":plan,"feedback":issues}, api_key))
                except Exception: break
        yield {"type":"result","plan":plan,"log":log,"approved":approved,"issues":issues,"mode":"live" if api_key else "demo"}
    except Exception as exc:
        yield {"type":"error","error":str(exc),"log":log}


def iter_refine_events(req: RefineRequest, api_key: str | None = None) -> Iterator[dict[str, Any]]:
    yield {"type":"log","agent":"Mastermind","msg":f"Refinement request received: {req.instruction}"}
    if api_key:
        try:
            prompt = WORK_PROMPT + " Apply the user's refinement instruction while preserving all existing valid constraints."
            revised = _normalise_plan(_gemini_json(prompt, {"event":req.event.model_dump(mode="json"),"previous_plan":req.plan,"instruction":req.instruction}, api_key))
        except Exception as exc:
            yield {"type":"error","error":f"Gemini refinement failed: {exc}","log":[]}; return
    else:
        revised = dict(req.plan)
        yield {"type":"log","agent":"System","msg":"No API key supplied. Demo mode keeps the existing plan; live refinement requires Gemini."}
    issues = hard_checks(revised, req.event.budget)
    approved = not any(x["severity"]=="high" for x in issues)
    yield {"type":"log","agent":"Devil's Advocate","msg":"Re-checked budget and schedule after refinement."}
    yield {"type":"result","plan":revised,"approved":approved,"issues":issues,"mode":"live" if api_key else "demo","log":[]}
