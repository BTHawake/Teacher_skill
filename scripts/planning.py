"""Editable course route. The route orders units, the ledger owns earned evidence."""
from __future__ import annotations
from argparse import Namespace

if __package__:
    from . import curriculum, teaching
    from .state_store import ident, now
else:
    import curriculum, teaching
    from state_store import ident, now


def reconcile(state):
    """Rebuild the index in memory, including missing v5.2.0 plan additions."""
    units = curriculum.route_units(state["route"])
    saved = state["requirements"]
    if saved.keys() - units.keys():
        raise ValueError("路线缺少有记录的单元，请先核对备份")
    fixed = state.setdefault("fixed_concepts", {})
    ordered = {}
    owners = set()
    for uid, unit in units.items():
        required = saved.get(uid, unit.get("required_concepts", []))
        if not isinstance(required, list):
            raise ValueError("required_concepts 应为列表")
        for cid in required:
            if ident(cid) in owners:
                raise ValueError("知识点标识需在课程中唯一 " + cid)
            owners.add(cid)
        if uid not in saved:
            fixed[uid] = bool(required)
        ordered[uid] = required.copy()
    state["requirements"] = ordered


def proposal(state, spec, revision):
    """Apply only declared edits. Reject accidental deletion/rebinding of stable IDs."""
    if revision != state["revision"]:
        raise ValueError("计划已被其他操作更新，请重新读取后再提交")
    if not isinstance(spec, dict) or not isinstance(spec.get("units"), list):
        raise ValueError("计划文件必须包含 units 数组")
    rows = spec["units"]
    if "total_units" in spec and (type(spec["total_units"]) is not int or spec["total_units"] != len(rows)):
        raise ValueError("计划数量与单元清单不符")
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
            raise ValueError("每个单元须提供稳定的 id")
        if "unit_id" in row and curriculum.unit_id(row["unit_id"]) != curriculum.unit_id(row["id"]):
            raise ValueError("单元编号不一致")
    requested = curriculum.route_units(dict(units=rows))
    route = state["route"]
    old = curriculum.route_units(route)
    if old.keys() - requested.keys():
        raise ValueError("不能删除已有单元标识")
    changes = []
    result = []
    for uid, patch in zip(requested, rows):
        previous = old.get(uid, {})
        if uid in old and patch.get("required_concepts", state["requirements"][uid]) != state["requirements"][uid]:
            raise ValueError("不能重写既有必修目标，请新增单元承载新目标")
        row = dict(previous, id=uid)
        for key in ("title", "goal", "prerequisites", "subject"):
            if key in patch:
                row[key] = patch[key]
        if "teaching" in patch:
            if not isinstance(patch["teaching"], dict):
                raise ValueError("teaching 应为对象")
            row["teaching"] = {**previous.get("teaching", {}), **patch["teaching"]}
        if uid not in old:
            row["required_concepts"] = patch.get("required_concepts", [])
            row.setdefault("title", uid)
        if any(not isinstance(row.get(k, ""), str) for k in ("title","goal")) or not row["title"].strip():
            raise ValueError("标题须为非空文本，目标须为文本")
        prereq = row.get("prerequisites", [])
        if not isinstance(prereq, list) or not all(isinstance(x,str) for x in prereq):
            raise ValueError("先修要求须为文本列表")
        teaching.brief(state["meta"]["name"], route, row, Namespace())
        if row != dict(previous, id=uid):
            changes.append(uid)
        result.append(row)
    meta = {k:spec[k] for k in ("title","description") if k in spec}
    if not all(isinstance(x,str) for x in meta.values()):
        raise ValueError("计划名称和说明须为文本")
    if not changes and list(old) == list(requested) and all(route.get(k)==v for k,v in meta.items()):
        return False
    reason = spec.get("change_reason", "根据当前学情调整学习路线")
    if not isinstance(reason, str) or not reason.strip() or len(reason)>400:
        raise ValueError("调整原因须为 1–400 字的公开说明")
    route.update(meta, units=result, total_units=len(result))
    reconcile(state)
    stamp = now()
    version = state.get("plan_revision", 1) + 1
    history = state.setdefault("plan_history", [])
    history.append(dict(revision=revision, plan_revision=version, at=stamp,
                        unit_order=list(old), new_order=list(requested),
                        changed_units=changes, reason=reason.strip()))
    state.update(plan_revision=version, plan_history=history[-50:],
                 plan_updated_at=stamp, plan_change_reason=reason.strip())
    return True


def view(state):
    action = curriculum.decision(state)
    done = set(curriculum.completed(state))
    skipped = set(state["skipped"])
    units = []
    for uid, u in curriculum.route_units(state["route"]).items():
        status = ("已完成" if uid in done else "已跳过" if uid in skipped else
                  "进行中" if uid == action["unit_id"] else "待学")
        units.append(dict(id=uid, title=u["title"], goal=curriculum.goal(state, uid, u),
                          status=status, required_concepts=state["requirements"][uid],
                          prerequisites=u.get("prerequisites", []), teaching=u.get("teaching", {})))
    return dict(plan_revision=state.get("plan_revision", 1), revision=state["revision"],
                updated_at=state.get("plan_updated_at", ""), next=action, units=units,
                change_reason=state.get("plan_change_reason","初始学习路线"))
