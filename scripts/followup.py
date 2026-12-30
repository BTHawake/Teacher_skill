"""Private, prechecked follow-ups. No background jobs, model calls or network access."""
from __future__ import annotations
from datetime import datetime, timedelta
import re

if __package__:
    from .state_store import read, dumps, digest, ident, now
else:
    from state_store import read, dumps, digest, ident, now

WINDOWS = {"day1": (18, 36), "day7": (144, 192)}
NAMES = {"day1": "次日复测", "day7": "七日复测"}
COUNT = {"first":1, "variant":1, "practice":2, "reteach":1, "prerequisite":1, "review":1}


def opportunities(state, at=None):
    """Study windows are measured from the first independent pass, not the due date."""
    result = []
    clock = datetime.fromisoformat(at or now())
    for aid, item in state.get("reserves", {}).items():
        window = item.get("window")
        if not window:
            continue
        cid = item["target"]
        record = state["mastery"]["concepts"].get(cid, {})
        origin = record.get("baseline_at") or record.get("first_pass_at")
        row = dict(id=aid, unit=item["unit"], target=cid, window=window, status="未首测通过")
        if origin:
            start, end = [datetime.fromisoformat(origin)+timedelta(hours=h) for h in WINDOWS[window]]
            row.update(opens=start.isoformat(), closes=end.isoformat(),
                       status="未到期" if clock < start else "已过窗" if clock > end else "到期")
        if item.get("skipped"):
            row["status"]="已跳过"
        elif item["sheet"] in state.get("used_sheets", []):
            row["status"]="已评"
        result.append(row)
    return result


def fingerprints(sheet):
    return [digest(re.sub(r"[\d\s]+", "", p["context"] + p["prompt"])) for p in sheet["parts"]]


def reserve(course, state, obj, sheet, page, raw, window, error, delivery):
    """Do not create public files or accept submissions for an unreleased sheet."""
    aid = obj["artifact_id"]
    purpose = obj["purpose"]
    if purpose not in COUNT or obj["count"] != COUNT[purpose] or len(obj["concepts"]) != 1:
        raise ValueError("预留稿须对应一个目标，短练两题，其余任务一题")
    cid = obj["concepts"][0]
    if window and (purpose != "review" or error):
        raise ValueError("到期复测仅限独立 review，不能限定错因")
    if error and purpose not in ("reteach","practice","prerequisite"):
        raise ValueError("错因只用于补讲、短练或先修")
    if error:
        ident(error)
    if sheet["kind"] == "practice" and sheet["mode"] != "learning":
        raise ValueError("补讲和短练使用 learning")
    if cid not in state["requirements"].get(obj["unit_id"], []):
        raise ValueError("请先登记目标")
    pool = state.setdefault("reserves", {})
    info = dict(unit=obj["unit_id"], target=cid, purpose=purpose, error=error,
                window=window, delivery=delivery, sheet=obj["sheet"], source=digest(raw), prompts=fingerprints(sheet))
    prior = pool.get(aid)
    if prior:
        if all(prior[k] == v for k,v in info.items()):
            return {}
        raise ValueError("预留编号冲突，请使用新编号")
    for other, item in pool.items():
        if other.lower() == aid.lower() or item["sheet"] == info["sheet"]:
            raise ValueError("预留稿编号冲突")
        if item["target"] == cid and window and window == item["window"]:
            raise ValueError("同一目标和窗口只允许一份预留题")
        if set(item["prompts"]).intersection(info["prompts"]):
            raise ValueError("预留稿与已有题干重复或只改数字")
    for key, expected in state["sheets"].items():
        prev = read(course.check(course.private/"sheets"/(key+".json")))
        if digest(prev) != expected:
            raise ValueError("原题卡校验失败")
        if set(fingerprints(prev)).intersection(info["prompts"]):
            raise ValueError("预留稿与已发布题干重复或只改数字")
    bundle = dict(artifact=obj, sheet=sheet, page=page, source=raw)
    pool[aid] = dict(info, digest=digest(bundle))
    dest = course.check(course.private/"reserves"/(aid+".json"))
    if dest.exists():
        raise ValueError("已有同名预留文件")
    return {dest:dumps(bundle)}


def release(course, state, files, action):
    """Attach at most one matching artifact to the current course transaction."""
    if action["href"] or len(action["target_concept_ids"]) != 1:
        return
    cid = action["target_concept_ids"][0]
    code = state["mastery"]["concepts"].get(cid, {}).get("error_type")
    pool = state.get("reserves", {})
    for aid, item in sorted(pool.items(), key=lambda pair: not pair[1]["error"]):
        if (item.get("released") or item.get("skipped") or item["target"] != cid
                or item["unit"] != action["unit_id"] or item["purpose"] != action["kind"]
                or item["window"] != action.get("window")
                or (item["error"] and item["error"] != code)):
            continue
        data = read(course.check(course.private/"reserves"/(ident(aid)+".json")))
        if digest(data) != item["digest"]:
            raise ValueError("预留材料已变化，请核对备份")
        obj, sheet = data["artifact"], data["sheet"]
        if any(sheet[k] != state[k] for k in ("workspace_id","course_id")):
            raise ValueError("预留材料课程不匹配")
        key = item["sheet"]
        targets = {course.public/obj["filename"]:data["page"],
                   course.private/"sheets"/(key+".json"):dumps(sheet),
                   course.private/"sources"/(aid+"@1.md"):data["source"]}
        if (aid in state["artifacts"] or key in state["sheets"]
                or any(course.check(p).exists() or p in files for p in targets)):
            raise ValueError("预留材料与现有文件冲突")
        obj.update(grade_context=digest(state["grades"]), generation=len(state["grades"]),
                   prepared=True, window=item["window"], error_filter=item["error"], reserved=True)
        state["sheets"][key] = digest(sheet)
        state["artifacts"][aid] = obj
        files.update(targets)
        item["released"] = now()
        return aid


def brief(state, action, teaching):
    """Return just the evidence needed to author one missing assignment."""
    if action["href"] or action["kind"] == "finish":
        return None
    targets = action["target_concept_ids"]
    records = state["mastery"]["concepts"]
    kind = action["kind"]
    strategy = {
        "reteach":"定位第一处分歧，换一种表示走完正确步骤，换材料试一题。",
        "prerequisite":"把连续出错的操作拆开，只测最早缺失的先修。",
        "practice":"两题分别核对关键依据、结论失效的条件。",
        "missing":"只补缺少的证据，保留已答对部分。",
        "variant":teaching["transfer"], "first":teaching["evidence"],
        "review":"撤去原提示，用未见过的任务检查保持。",
        "lesson":teaching["model"]
    }[kind]
    return dict(action_id=action["action_id"], purpose=kind, task=teaching["task"],
                targets=targets, count=action["expected_count"], strategy=strategy,
                gaps={c:records[c]["last_error"] for c in targets
                      if records.get(c,{}).get("last_result") in ("fail","partial") and records[c].get("last_error")},
                missing=action["missing"])
