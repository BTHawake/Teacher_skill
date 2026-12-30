"""Reconstruct one course's learning opportunities from receipts and active grades.

This read-only command does not export answers, local paths, comments or identifiers.
"""
from __future__ import annotations

from argparse import Namespace
from collections import Counter, defaultdict
from datetime import datetime

if __package__:
    from . import assessment, curriculum, followup, teaching
    from .state_store import digest
else:
    import assessment, curriculum, followup, teaching
    from state_store import digest


def classify(event, cid):
    if event is None:
        return "pending"
    marks = [m for m in event["results"].values() if m["concept_id"] == cid]
    if not marks:
        return "unknown"
    if any(m["result"]=="missing" for m in marks):
        return "missing"
    if any(m.get("assisted") for m in marks):
        return "assisted"
    if any(m.get("evidence")=="unknown" for m in marks):
        return "unknown"
    if any(not m.get("independent") for m in marks):
        return "repeat"
    return "pass" if all(m["result"]=="pass" for m in marks) else "fail"


def counts(values):
    c = Counter(values)
    valid = c["pass"] + c["fail"]
    due = len(values) - c["upcoming"]
    keys = ("pass","fail","missing","assisted","unknown","pending","repeat","skipped",
            "unobserved","expired","upcoming","outside_window")
    return dict(counts={k:c[k] for k in keys}, due=due, valid=valid,
                rate=c["pass"]/valid if valid else None, coverage=valid/due if due else None)


def report(course, state):
    timelines = defaultdict(list)
    units = curriculum.route_units(state["route"])
    sheets = {}
    receipts = {path.stem for path in (course.private/"submissions").glob("*.json")}
    if state["grades"].keys() - receipts:
        raise ValueError("存在缺少答卷的评分，请先核对原记录")
    for sid in receipts:
        obj = assessment.receipt(course,sid)
        key = assessment.key_for(obj)
        if key not in sheets:
            sheets[key] = assessment.sheet_for(course,state,obj)
        sheet = sheets[key]
        if (any(sheet[k] != obj.get(k) for k in assessment.BINDINGS)
                or digest([key,obj["answers"]])!=obj["request_digest"]):
            raise ValueError("答卷校验失败")
        event = assessment.active_grade(course,state,sid,sheet)
        for cid in {p["concept_id"] for p in sheet["parts"]}:
            timelines[cid].append((obj["received_at"],sid,key,sheet,event))
    slots = {(slot["target"],slot["window"]):slot for slot in followup.opportunities(state)}
    data = defaultdict(lambda:defaultdict(list))
    for uid, targets in state["requirements"].items():
        profile = teaching.brief(course.name,state["route"],units[uid],Namespace(),state["user"]["level"])
        group = data[profile["task"], profile["level"]]
        for cid in targets:
            rows = sorted(timelines[cid])
            first = next((r for r in rows if r[3]["kind"]=="first" and classify(r[4],cid)=="pass"),None)
            if first:
                anchor = first[4].get("original_grade_time",first[4]["at"])
                candidate = next((r for r in rows if r[0]>anchor and r[3]["kind"]=="variant"),None)
                outcome = "unobserved"
                if candidate:
                    event = candidate[4]
                    outcome = classify(event,cid)
                    if outcome in ("pass","fail") and (not event.get("transfer_checked")
                            or not first[4].get("prompts") or not event.get("prompts")
                            or set(first[4]["prompts"]).intersection(event["prompts"])):
                        outcome = "unknown"
                group["first_transfer"].append(outcome)
            intervention = next((r for r in rows if state["artifacts"].get(r[3]["artifact_id"],{}).get("purpose")
                                 == "reteach" and r[4]),None)
            if intervention:
                start = intervention[4].get("original_grade_time",intervention[4]["at"])
                later = next((r for r in rows if r[0]>start and r[3]["mode"]=="assessment"
                              and r[3]["kind"] in ("first","variant") and r[2]!=intervention[2]),None)
                outcome = classify(later[4],cid) if later else "unobserved"
                if later and outcome in ("pass","fail"):
                    if any(set(r[4].get("prompts",[])).intersection(later[4].get("prompts",[]))
                           for r in rows if r[0]<later[0] and r[4]):
                        outcome = "repeat"
                group["after_reteach"].append(outcome)
            for window in followup.WINDOWS:
                slot = slots.get((cid,window))
                if not slot or not slot.get("opens"):
                    continue
                key = state["reserves"][slot["id"]]["sheet"]
                candidate = next((r for r in rows if r[2]==key),None)
                outcome = {"未到期":"upcoming","已过窗":"expired","已跳过":"skipped"}.get(slot["status"],"unobserved")
                if candidate and outcome!="skipped":
                    stamp = datetime.fromisoformat(candidate[0])
                    outcome = (classify(candidate[4],cid) if datetime.fromisoformat(slot["opens"])<=stamp
                               <=datetime.fromisoformat(slot["closes"]) else "outside_window")
                group[window].append(outcome)
    return dict(windows_hours=followup.WINDOWS, groups=[
        dict(task=task,level=level,**{name:counts(group[name]) for name in
             ("first_transfer","after_reteach","day1","day7")}) for (task,level),group in data.items()])
