"""The review work list: state, reconciliation with a new audit, decisions, storage format.

`optimize.json` is the only record of a website (R12, R13). It holds only what is not done: a finding that a
complete check no longer reports is removed entirely, no history is kept, and a problem that returns later is a
new finding. A rejected finding (`wont-do`) is kept short, only so that it is recognised and not asked again.
The file carries a checksum and must equal its own rendering, so a hand edit, a truncated write or a merge
accident is detected instead of being trusted or silently overwritten.

Decision status (exactly four): proposed, approved, deferred, wont-do.
"""

import hashlib
import json

import findings as fx
import website_messages
from messages_base import Failure
from site_common import project_layout

STATUSES = ("proposed", "approved", "deferred", "wont-do")
FAMILIES = ("seo", "a11y")
KEPT = (
    "id",
    "key",
    "family",
    "class",
    "criterion",
    "location",
    "detail",
    "title",
    "status",
    "recorded",
)
ACTIVE = ("source_files", "evidence", "proposal", "priority", "approved_basis", "attention")


def iso(now) -> str:
    return now.isoformat(timespec="seconds")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def new_state(site: str) -> dict:
    return project_layout.new_optimize(site)


def section_of(f: dict) -> str:
    return {"wont-do": "rejected", "deferred": "deferred"}.get(f["status"], "open")


# ---------------------------------------------------------------- proposals


def normalize_proposal(raw: dict, fallback: str, kind_default: str) -> dict:
    """Proposal = what exactly would change. `edits` ([{file, find, replace}]) makes it mechanically applicable."""
    raw = raw or {}
    edits = raw.get("edits") or ([raw["edit"]] if raw.get("edit") else [])
    result = {
        "summary": raw.get("summary") or fallback,
        "kind": raw.get("kind")
        or kind_default,  # draft = concrete text, rule = from a rule file, opinion = editorial judgement
        "edits": [{"file": e["file"], "find": e["find"], "replace": e["replace"]} for e in edits],
    }
    # verify (editorial only): {file, present|absent} source-text check
    result.update(
        {
            key: raw[key]
            for key in ("current", "proposed", "source", "limits", "verify")
            if raw.get(key) is not None
        }
    )
    return result


def proposal_hash(p: dict) -> str:
    return sha(canonical({k: p.get(k) for k in ("summary", "current", "proposed", "edits")}))


def basis_hash(f: dict) -> str:
    return sha(proposal_hash(f["proposal"]) + "|" + f["evidence"]["message"])


# ---------------------------------------------------------------- findings


def _next_id(state: dict, family: str) -> str:
    prefix = fx.FAMILY_PREFIX[family]
    n = (
        state["counters"].get(prefix, 0) + 1
    )  # an ID is never used twice, also after its finding was removed
    state["counters"][prefix] = n
    return f"{prefix}-{n:03d}"


def _find(state: dict, key: str):
    return next((f for f in state["findings"] if f["key"] == key), None)


def _by_id(state: dict, ref: str):
    return next((f for f in state["findings"] if ref in (f["id"], f["key"])), None)


def current_text(f: dict):
    """The source text a finding is about: how a suggestion is recognised when it is worded differently."""
    return f["proposal"].get("current") if "proposal" in f else f.get("current")


def editorial_raw(item: dict) -> dict:
    return {
        "family": "editorial",
        "class": fx.EDITORIAL,
        "criterion": item["criterion"],
        "location": item.get("location", fx.GLOBAL),
        "detail": item.get("detail", ""),
        "message": item.get("evidence", item.get("title", "editorial suggestion")),
        "occurrences": 1,
    }


def find_editorial(state: dict, raw: dict, text):
    """The listed suggestion this one is: the same source text at the same place, else the same name. Two different source
    texts without a name of their own are two suggestions (R12)."""
    same_text = next(
        (
            f
            for f in state["findings"]
            if text
            and f["family"] == "editorial"
            and f["location"] == raw["location"]
            and current_text(f) == text
        ),
        None,
    )
    if same_text:
        return same_text
    named = _find(state, fx.identity_key(raw))
    if named and text and not raw["detail"] and current_text(named) not in (None, text):
        return None
    return named


def _generic(criterion: str) -> str:
    return fx.catalog_entry(criterion)[5]


def _priority(raw_class: str, criterion: str) -> dict:
    _, _, _, level, reason, _ = fx.catalog_entry(criterion)
    return {
        "level": level if raw_class != fx.WARNING or level != "high" else "medium",
        "reason": reason,
    }


def _new_finding(state, raw, now, proposal_raw, root, site_path) -> dict:
    return {
        "id": _next_id(state, raw["family"]),
        "key": fx.identity_key(raw),
        "family": raw["family"],
        "class": raw["class"],
        "criterion": raw["criterion"],
        "location": raw["location"],
        "detail": raw.get("detail", ""),
        "title": fx.catalog_entry(raw["criterion"])[0],
        "status": "proposed",
        "recorded": iso(now),
        "source_files": fx.source_files(root, site_path, raw["location"]) if root else [],
        "evidence": {"message": raw["message"], "occurrences": raw.get("occurrences", 1)},
        "proposal": normalize_proposal(
            proposal_raw,
            _generic(raw["criterion"]),
            "draft" if (proposal_raw or {}).get("proposed") else "rule",
        ),
        "priority": _priority(raw["class"], raw["criterion"]),
        "approved_basis": None,
        "attention": None,
    }


def _reject(f: dict):
    """Keep only what recognises a rejected finding; its proposal and evidence are dropped."""
    text = current_text(f)
    for key in ACTIVE:
        f.pop(key, None)
    if text is not None:
        f["current"] = text


def _reopen(f: dict):
    f.pop("current", None)
    f.update(
        source_files=[],
        evidence={"message": f["title"], "occurrences": 1},
        proposal=normalize_proposal(None, _generic(f["criterion"]), "rule"),
        priority=_priority(f["class"], f["criterion"]),
        approved_basis=None,
        attention=None,
    )


def _void_if_changed(f, changes):
    if f["status"] == "approved" and f["approved_basis"] != basis_hash(f):
        f["status"] = "proposed"
        f["approved_basis"] = None
        f["attention"] = (
            "approval void: the proposal or the starting point changed since it was approved; decide again"
        )
        changes["approval_void"].append(f["id"])


def set_proposal(f, proposal_raw, changes):
    """Replace the stored proposal when a new one differs. A rejected finding never gets one."""
    if proposal_raw is None or f["status"] == "wont-do":
        return
    new = normalize_proposal(
        proposal_raw,
        f["proposal"]["summary"],
        "draft" if proposal_raw.get("proposed") else f["proposal"]["kind"],
    )
    if proposal_hash(new) != proposal_hash(f["proposal"]):
        f["proposal"] = new
        changes["proposal_changed"].append(f["id"])


def propose(state: dict, proposals: dict) -> dict:
    """Store proposals for existing findings (key = finding ID or identity key). Approved ones whose proposal changes become void."""
    changes = {"proposal_changed": [], "approval_void": [], "ignored": []}
    for ref in proposals:
        if _by_id(state, ref) is None:
            raise Failure("PROPOSAL_NO_FINDING", value=ref)
    for ref, raw in proposals.items():
        f = _by_id(state, ref)
        if f["status"] == "wont-do":
            changes["ignored"].append(f["id"])
            continue
        set_proposal(f, raw, changes)
        _void_if_changed(f, changes)
    return changes


def _touch(f, raw, proposal_raw, changes, root, site_path):
    old_msg = f["evidence"]["message"]
    f["class"] = raw["class"]
    f["evidence"] = {"message": raw["message"], "occurrences": raw.get("occurrences", 1)}
    if root and not f["source_files"]:
        f["source_files"] = fx.source_files(root, site_path, f["location"])
    set_proposal(f, proposal_raw, changes)
    if old_msg != raw["message"]:
        changes["evidence_changed"].append(f["id"])


def reconcile(
    state: dict,
    run: dict,
    *,
    now,
    proposals=None,
    editorial=None,
    applied=(),
    root=None,
    site_path="",
    verify_fn=None,
):
    """Merge one audit run into the state; returns (changes, done findings). Pure apart from `verify_fn`.

    run["families"][fam] = {"complete": bool, "reason": str, "raw": [...], "exit": int|None}
    Absence of a finding counts as done only for a family whose check ran completely in this run.
    """
    proposals = proposals or {}
    changes = {
        k: []
        for k in (
            "new",
            "unchanged",
            "rejected",
            "resolved",
            "proposal_changed",
            "evidence_changed",
            "approval_void",
            "recheck_failed",
            "recheck_incomplete",
            "kept",
        )
    }
    done, seen = [], set()

    def finish(f):
        state["findings"].remove(f)
        done.append(f)
        changes["resolved"].append(f["id"])

    for fam in FAMILIES:
        info = run["families"].get(fam)
        if not info or not info["complete"]:
            continue
        for raw in info["raw"]:
            key = fx.identity_key(raw)
            seen.add(key)
            existing = _find(state, key)
            proposal_raw = proposals.get(existing["id"] if existing else "") or proposals.get(key)
            if existing is None:
                f = _new_finding(state, raw, now, proposal_raw, root, site_path)
                state["findings"].append(f)
                changes["new"].append(f["id"])
                continue
            if existing["status"] == "wont-do":
                changes["rejected"].append(existing["id"])
                continue
            _touch(existing, raw, proposal_raw, changes, root, site_path)
            if existing["id"] in applied:
                # the change just made is the reason the evidence differs: not a void approval; the approved scope stays
                existing["approved_basis"] = basis_hash(existing)
                existing["attention"] = (
                    "applied, but the recheck still reports it; approval kept; fix within the approved scope or revise the proposal"
                )
                changes["recheck_failed"].append(existing["id"])
            else:
                if existing["status"] != "proposed":
                    existing["attention"] = None
                _void_if_changed(existing, changes)
                changes["unchanged"].append(existing["id"])
    # absence in a complete family
    for f in list(state["findings"]):
        if f["family"] not in FAMILIES or f["key"] in seen:
            continue
        info = run["families"].get(f["family"])
        if info and info["complete"]:
            finish(f)
        elif f["id"] in applied:
            reason = (info or {}).get("reason") or "check not run"
            f["attention"] = (
                f"applied, recheck of {f['family']} incomplete ({reason}); finding stays open, approval kept; "
                "next step: fix the prerequisite and run the audit again"
            )
            changes["recheck_incomplete"].append(f["id"])
        else:
            changes["kept"].append(f["id"])
    # editorial suggestions: never closed by absence
    for item in editorial or []:
        raw = editorial_raw(item)
        proposal_raw = item.get("proposal")
        text = (proposal_raw or {}).get("current")
        existing = find_editorial(state, raw, text)
        if existing is None and _find(
            state, fx.identity_key(raw)
        ):  # the name is taken by another text: an own one
            raw["detail"] = sha(text)[:12]
        if existing is None:
            f = _new_finding(state, raw, now, proposal_raw, root, site_path)
            f["title"] = item.get("title", f["title"])
            f["priority"] = {
                "level": item.get("priority", {}).get("level", "low"),
                "reason": item.get("priority", {}).get("reason", "editorial"),
            }
            state["findings"].append(f)
            changes["new"].append(f["id"])
        elif existing["status"] == "wont-do":
            changes["rejected"].append(existing["id"])
        else:
            _touch(existing, raw, proposal_raw, changes, root, site_path)
            _void_if_changed(existing, changes)
    if verify_fn:
        trusted = run.get("status") not in ("incomplete", "readonly-violated")
        for f in list(state["findings"]):
            v = f.get("proposal", {}).get("verify")
            # without a named property, the approved change review just made is what ends a suggestion
            implemented = f["id"] in applied and f["status"] == "approved"
            if f["family"] != "editorial" or not (v or implemented):
                continue
            if not trusted:
                # a failed build, missing prerequisite or violated guard proves nothing: stay open and approved
                if f["id"] in applied:
                    f["attention"] = (
                        f"applied, but the recheck is not valid (run status {run.get('status')}); finding stays open, "
                        "approval kept; next step: fix the build or the missing prerequisite and run the audit again"
                    )
                    changes["recheck_incomplete"].append(f["id"])
                else:
                    changes["kept"].append(f["id"])
                continue
            if verify_fn(v)[0] if v else implemented:
                finish(f)
    for f in state["findings"]:
        if f["family"] == "browser" and f["id"] in applied:
            f["attention"] = "applied; check the page in the browser again; approval kept"
    state["last_run"] = {
        "at": iso(now),
        "status": run.get("status"),
        "families": {
            fam: {
                "complete": bool(run["families"].get(fam, {}).get("complete")),
                "exit": run["families"].get(fam, {}).get("exit"),
            }
            for fam in FAMILIES
        },
    }
    return changes, done


# ---------------------------------------------------------------- browser checks


def reconcile_browser(state: dict, result: dict, *, now, root=None, site_path=""):
    """Merge what the browser showed; returns (changes, done). Only a check of a page that was really done can end a finding."""
    changes = {
        k: []
        for k in (
            "new",
            "unchanged",
            "rejected",
            "resolved",
            "approval_void",
            "proposal_changed",
            "evidence_changed",
            "kept",
        )
    }
    done, seen = [], set()
    for raw in result["raw"]:
        key = fx.identity_key(raw)
        seen.add(key)
        existing = _find(state, key)
        if existing is None:
            f = _new_finding(state, raw, now, None, root, site_path)
            state["findings"].append(f)
            changes["new"].append(f["id"])
        elif existing["status"] == "wont-do":
            changes["rejected"].append(existing["id"])
        else:
            _touch(existing, raw, None, changes, root, site_path)
            _void_if_changed(existing, changes)
            changes["unchanged"].append(existing["id"])
    for f in list(state["findings"]):
        if f["family"] != "browser" or f["key"] in seen:
            continue
        check = f["criterion"].split(".")[1]
        blind = check == "contrast" and any(
            u[: len(f["location"]) + 161] == f"{f['location']} {f['detail']}"
            for u in result["unmeasured"]
        )
        if (check, f["location"]) in result[
            "covered"
        ] and not blind:  # a text that could not be measured proves nothing
            state["findings"].remove(f)
            done.append(f)
            changes["resolved"].append(f["id"])
        else:
            changes["kept"].append(f["id"])
    return changes, done


# ---------------------------------------------------------------- decisions


def decide(state: dict, ids, status: str, *, reason=None, change=False) -> list:
    """Record a decision per finding ID. Changing an existing decision requires change=True."""
    if status not in STATUSES:
        raise Failure("DECISION_UNKNOWN_STATUS", value=status)
    messages = []
    by_id = {f["id"]: f for f in state["findings"]}
    for fid in ids:
        f = by_id.get(fid)
        if f is None:
            raise Failure(
                "FINDING_UNKNOWN", value=fid, more="known: " + (", ".join(sorted(by_id)) or "none")
            )
        if status == f["status"]:
            messages.append(f"{fid}: already {status}, nothing changed")
            continue
        if f["status"] != "proposed" and not change:
            raise Failure(
                "DECISION_NEEDS_CHANGE", value=fid, status=website_messages.term(f["status"])
            )
        if f["status"] == "wont-do":
            if (
                status == "approved"
            ):  # its proposal was dropped: there is nothing the person has seen
                raise Failure("DECISION_REOPEN_FIRST", value=fid)
            _reopen(f)
        f["status"] = status
        f.pop("reason", None)
        if reason:
            f["reason"] = reason
        if status == "wont-do":
            _reject(f)
        else:
            f["approved_basis"] = basis_hash(f) if status == "approved" else None
            f["attention"] = None
        messages.append(f"{fid}: {status}")
    return messages


# ---------------------------------------------------------------- views


def view(f: dict) -> dict:
    """One finding as `show` and a run report it to the skill: the stored fields plus the fixed wording of its criterion."""
    result = {
        k: f[k]
        for k in ("id", "title", "class", "criterion", "location", "detail", "status", "recorded")
    }
    if "reason" in f:
        result["reason"] = f["reason"]
    if f["status"] != "wont-do":
        result.update({k: f[k] for k in ACTIVE if k != "approved_basis"})
        if f["family"] != "editorial":
            _, why, rule, _, _, _ = fx.catalog_entry(f["criterion"])
            result.update(why=why, rule=rule)
    return result


# ---------------------------------------------------------------- storage


def render(state: dict) -> str:
    state = dict(state, findings=sorted(state["findings"], key=lambda f: f["id"]))
    return project_layout.render_optimize(state)


def parse(text: str, site: str) -> dict:
    """Read a work list; a coded failure if it is damaged, edited by hand or for another site."""
    path = project_layout.optimize_relative(site)
    try:
        state = json.loads(text)
    except json.JSONDecodeError as error:
        raise Failure("WORKLIST_DAMAGED", path=path, more=f"not valid JSON ({error})") from error
    problems = validate(state, site)
    if problems:
        detail = "; ".join(problems)
        more = {"more": detail} if len(problems) > 1 else {}
        if problems[0].startswith("unsupported version"):
            raise Failure("WORKLIST_VERSION", path=path, detail=detail, **more)
        if problems[0].startswith("belongs to site"):
            raise Failure("WORKLIST_OTHER_SITE", path=path, detail=detail, **more)
        raise Failure("WORKLIST_INVALID", path=path, detail=detail, **more)
    stored = state.pop("checksum", None)
    if stored != project_layout.checksum(state) or render(state) != text:
        raise Failure(
            "WORKLIST_EDITED", path=path, detail="the text differs from its checksum or format"
        )
    return state


def validate(state, site: str) -> list:
    if not isinstance(state, dict) or state.get("format") != project_layout.FORMAT:
        return ["not a website-manager-review work list"]
    if state.get("version") != project_layout.VERSION:
        return [f"unsupported version {state.get('version')}"]
    if state.get("site") != site:
        return [f"belongs to site '{state.get('site')}', not '{site}'"]
    if (
        "claims" in state or "confirmed_claims" in state
    ):  # a content review no longer keeps; never converted
        return [f"unsupported version {state.get('version')} with statements to confirm"]
    if (
        not isinstance(state.get("findings"), list)
        or not isinstance(state.get("counters"), dict)
        or "last_run" not in state
    ):
        return ["the work list lacks required fields"]
    problems, ids, keys = [], set(), set()
    for f in state["findings"]:
        if (
            not isinstance(f, dict)
            or any(k not in f for k in KEPT)
            or (f.get("status") != "wont-do" and any(k not in f for k in ACTIVE))
        ):
            problems.append("a finding lacks required fields")
            continue
        if f["status"] not in STATUSES:
            problems.append(f"{f['id']}: invalid status '{f['status']}'")
        if f["id"] in ids or f["key"] in keys:
            problems.append(f"{f['id']}: duplicate id or identity")
        ids.add(f["id"])
        keys.add(f["key"])
    return problems
