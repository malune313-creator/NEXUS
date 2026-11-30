"""Pure deterministic NEXUS project-map, gate, navigation and impact logic."""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime
from typing import Any

LIFECYCLE = ("SYSTEM_MAPPING","RESEARCH","EXPLORATION","EVALUATION","REQUIREMENTS_SPECIFICATION","MODELING","ARCHITECTURE_DESIGN","ENGINEERING","VALIDATION","PROBLEM_DIAGNOSIS_RESOLUTION","INTEGRATION_SYSTEM_TESTING","OPTIMIZATION","COMPLETION_RELEASE","MONITORING_MAINTENANCE")
NODE_STATES = {"PLANNED","READY","ACTIVE","BLOCKED","COMPLETED_UNVERIFIED","VERIFIED","ACCEPTED","DEFERRED","CANCELLED"}

class NEXUSError(ValueError): pass
class ValidationError(NEXUSError): pass
class RevisionConflict(NEXUSError): pass

def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _unique(items: list[dict], key: str, label: str) -> dict[str, dict]:
    result = {}
    for item in items:
        if not isinstance(item, dict) or not _nonempty(item.get(key)):
            raise ValidationError(f"{label} entries require non-empty {key}")
        ident = item[key]
        if ident in result: raise ValidationError(f"duplicate {label} id: {ident}")
        result[ident] = item
    return result

def completion_gate(project: dict[str, Any], node_id: str) -> dict[str, Any]:
    nodes = {n["node_id"]: n for n in project.get("nodes", [])}
    if node_id not in nodes: raise ValidationError(f"unknown node: {node_id}")
    criteria = nodes[node_id].get("acceptance_criteria", [])
    failed = [c.get("criterion_id") for c in criteria if c.get("status") == "FAILED"]
    open_items = [c.get("criterion_id") for c in criteria if c.get("status") != "PASSED"]
    missing = [c.get("criterion_id") for c in criteria if c.get("status") == "PASSED" and not c.get("evidence_refs")]
    eligible = bool(criteria) and not (failed or open_items or missing)
    return {"node_id": node_id, "eligible": eligible, "failed_criteria": failed, "open_or_unverified_criteria": open_items, "missing_evidence": missing, "reason": "ALL_CRITERIA_EVIDENCED" if eligible else "ACCEPTANCE_GATE_FAILED"}

def validate_project_map(project: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(project, dict): raise ValidationError("project map must be an object")
    if project.get("schema_version") != "1.0.0": raise ValidationError("unsupported schema_version")
    if not _nonempty(project.get("project_id")): raise ValidationError("project_id is required")
    rev = project.get("revision")
    if isinstance(rev, bool) or not isinstance(rev, int) or rev < 0: raise ValidationError("revision must be a non-negative integer")
    goal = project.get("goal_contract")
    if not isinstance(goal, dict) or not _nonempty(goal.get("approved_goal")) or not isinstance(goal.get("success_criteria"), list) or not goal["success_criteria"]:
        raise ValidationError("approved goal and success criteria are required")
    pos = project.get("lifecycle_position")
    if not isinstance(pos, dict) or pos.get("stage") not in LIFECYCLE: raise ValidationError("invalid lifecycle stage")
    nodes = _unique(project.get("nodes", []), "node_id", "node")
    edges = _unique(project.get("dependencies", []), "edge_id", "dependency")
    evidence = _unique(project.get("evidence", []), "evidence_id", "evidence")
    _unique(project.get("decisions", []), "decision_id", "decision")
    _unique(project.get("checkpoints", []), "checkpoint_id", "checkpoint")
    for nid, node in nodes.items():
        if node.get("status") not in NODE_STATES: raise ValidationError(f"node {nid} has invalid status")
        parent = node.get("parent_id")
        if parent is not None and parent not in nodes: raise ValidationError(f"unknown parent {parent}")
        criteria = node.get("acceptance_criteria", [])
        if not isinstance(criteria, list): raise ValidationError("acceptance_criteria must be a list")
        criterion_ids = set()
        for c in criteria:
            if not isinstance(c, dict) or not _nonempty(c.get("criterion_id")): raise ValidationError(f"malformed criterion on {nid}")
            if c["criterion_id"] in criterion_ids: raise ValidationError(f"duplicate criterion on {nid}")
            criterion_ids.add(c["criterion_id"])
            if c.get("status") not in {"OPEN","PASSED","FAILED","NOT_VERIFIED"}: raise ValidationError("invalid criterion status")
            refs = c.get("evidence_refs", [])
            if not isinstance(refs, list) or any(r not in evidence for r in refs): raise ValidationError("unresolved criterion evidence")
            if c["status"] == "PASSED" and not refs: raise ValidationError("passed criterion requires evidence")
        if node["status"] in {"VERIFIED","ACCEPTED"} and not completion_gate(project, nid)["eligible"]:
            raise ValidationError(f"node {nid} claims completion without passing gate")
    # Parent relationships form a tree/forest and must never contain ancestry cycles.
    for start in nodes:
        seen = set()
        current = start
        while current is not None:
            if current in seen:
                raise ValidationError("project tree parent cycle detected")
            seen.add(current)
            current = nodes[current].get("parent_id")
    change_log = project.get("change_log", [])
    if not isinstance(change_log, list):
        raise ValidationError("change_log must be a list")
    event_ids = [entry.get("event_id") for entry in change_log if isinstance(entry, dict)]
    if len(event_ids) != len(change_log) or any(not _nonempty(x) for x in event_ids) or len(event_ids) != len(set(event_ids)):
        raise ValidationError("change_log requires unique, non-empty event IDs")
    graph = {nid: [] for nid in nodes}
    for eid, edge in edges.items():
        a,b = edge.get("from_node"),edge.get("to_node")
        if a not in nodes or b not in nodes or a == b: raise ValidationError(f"invalid endpoints on {eid}")
        if edge.get("type") not in {"BLOCKS","REQUIRES","CONSUMES","PRODUCES","VALIDATES","INTERFACES_WITH","SUPERSEDES","IMPACTS"}: raise ValidationError(f"invalid edge type on {eid}")
        if edge["type"] in {"BLOCKS","REQUIRES"}: graph[a].append(b)
    visiting, visited = set(), set()
    def visit(n):
        if n in visiting: raise ValidationError("dependency cycle detected")
        if n in visited: return
        visiting.add(n)
        for d in graph[n]: visit(d)
        visiting.remove(n); visited.add(n)
    for nid in graph: visit(nid)
    return project

def _blockers(project, node_id):
    nodes = {n["node_id"]: n for n in project.get("nodes", [])}
    return sorted(e["to_node"] for e in project.get("dependencies", []) if e.get("from_node")==node_id and e.get("type") in {"BLOCKS","REQUIRES"} and nodes[e["to_node"]]["status"] not in {"VERIFIED","ACCEPTED"})

def next_action(project: dict[str, Any]) -> dict[str, Any]:
    validate_project_map(project)
    actionable = [
        node for node in project["nodes"]
        if node["status"] in {"PLANNED", "READY", "ACTIVE"}
        or (node["status"] == "COMPLETED_UNVERIFIED"
            and any(check["status"] == "FAILED" for check in node.get("acceptance_criteria", [])))
    ]
    assessed = [(node, _blockers(project, node["node_id"])) for node in actionable]
    candidates = [node for node, blockers in assessed if not blockers]
    if not candidates:
        blocked = [{"node_id": node["node_id"], "blockers": blockers} for node, blockers in assessed]
        return {"status":"NO_JUSTIFIED_ACTION","action":None,"rationale":"No eligible node; inspect blockers or owner decisions.","blocked_nodes":blocked}
    candidates.sort(key=lambda n:(n.get("priority",100),n.get("created_order",0),n["node_id"]))
    n=candidates[0]
    return {"status":"RECOMMENDATION","action":{"node_id":n["node_id"],"title":n.get("title",n["node_id"]),"expected_output":n.get("expected_output"),"acceptance_criteria":[c["criterion_id"] for c in n.get("acceptance_criteria",[])]},"rationale":"Lowest numeric priority among nodes with verified or accepted prerequisites.","requires_human_dispatch":True}

def analyze_change_impact(project: dict[str, Any], changed_node_ids: list[str], *, changed_interface_ids: list[str] | None = None) -> dict[str, Any]:
    """Build a deterministic impact/test plan; never execute or mutate anything."""
    validate_project_map(project)
    if not isinstance(changed_node_ids, list) or any(not _nonempty(x) for x in changed_node_ids):
        raise ValidationError("changed_node_ids must be a list of non-empty node IDs")
    if len(changed_node_ids) != len(set(changed_node_ids)):
        raise ValidationError("changed_node_ids must not contain duplicates")
    changed_interface_ids = [] if changed_interface_ids is None else changed_interface_ids
    if not isinstance(changed_interface_ids, list) or any(not _nonempty(x) for x in changed_interface_ids):
        raise ValidationError("changed_interface_ids must be a list of non-empty interface IDs")
    if len(changed_interface_ids) != len(set(changed_interface_ids)):
        raise ValidationError("changed_interface_ids must not contain duplicates")
    node_map = {n["node_id"]: n for n in project["nodes"]}
    unknown = sorted(set(changed_node_ids) - set(node_map))
    if unknown: raise ValidationError(f"unknown changed node ids: {unknown}")
    contracts, tests = project.get("interface_contracts", []), project.get("test_catalog", [])
    if not isinstance(contracts, list) or not isinstance(tests, list):
        raise ValidationError("interface_contracts and test_catalog must be lists")
    contract_map = _unique(contracts, "interface_id", "interface contract") if contracts else {}
    unknown = sorted(set(changed_interface_ids) - set(contract_map))
    if unknown: raise ValidationError(f"unknown changed interface ids: {unknown}")
    for iid, c in contract_map.items():
        consumers = c.get("consumer_node_ids", [])
        if c.get("provider_node_id") not in node_map or not isinstance(consumers, list) or any(x not in node_map for x in consumers):
            raise ValidationError(f"invalid provider/consumer references in interface contract {iid}")
        if len(consumers) != len(set(consumers)): raise ValidationError(f"duplicate consumer in interface contract {iid}")
        if c.get("status", "ACTIVE") not in {"ACTIVE", "DEPRECATED"}: raise ValidationError(f"invalid interface status: {iid}")
        if not _nonempty(c.get("contract_version", "unspecified")): raise ValidationError(f"invalid contract version: {iid}")
    test_map = _unique(tests, "test_id", "test catalog") if tests else {}
    for tid, t in test_map.items():
        cn, ci = t.get("covers_node_ids", []), t.get("covers_interface_ids", [])
        if t.get("owner_node_id") not in node_map or not isinstance(cn, list) or any(x not in node_map for x in cn):
            raise ValidationError(f"invalid node references in test catalog entry {tid}")
        if not isinstance(ci, list) or any(x not in contract_map for x in ci):
            raise ValidationError(f"invalid interface references in test catalog entry {tid}")
        if t.get("status", "ACTIVE") not in {"ACTIVE", "DISABLED"}: raise ValidationError(f"invalid test status: {tid}")
    # In project maps, dependant -> prerequisite; impact travels prerequisite -> dependant.
    adj = {n: set() for n in node_map}
    for e in project["dependencies"]:
        if e["type"] in {"BLOCKS", "REQUIRES", "CONSUMES", "VALIDATES"}: adj[e["to_node"]].add(e["from_node"])
        elif e["type"] == "INTERFACES_WITH":
            adj[e["to_node"]].add(e["from_node"]); adj[e["from_node"]].add(e["to_node"])
    for iid in changed_interface_ids:
        c = contract_map[iid]
        if c.get("status", "ACTIVE") == "ACTIVE":
            adj[c["provider_node_id"]].update(c.get("consumer_node_ids", []))
    changed = set(changed_node_ids)
    interface_providers = {
        contract_map[iid]["provider_node_id"]
        for iid in changed_interface_ids
        if contract_map[iid].get("status", "ACTIVE") == "ACTIVE"
    }
    seeds = changed | interface_providers
    affected = set(seeds)
    direct, queue = set(), sorted(seeds)
    while queue:
        current = queue.pop(0)
        for downstream in sorted(adj[current]):
            if current in seeds: direct.add(downstream)
            if downstream not in affected:
                affected.add(downstream); queue.append(downstream)
    active_tests = [t for t in test_map.values() if t.get("status", "ACTIVE") == "ACTIVE"]
    selected = []
    for t in active_tests:
        if ((set(t.get("covers_node_ids", [])) | {t["owner_node_id"]}) & affected
                or set(t.get("covers_interface_ids", [])) & set(changed_interface_ids)):
            selected.append(t["test_id"])
    selected_set, node_coverage, interface_coverage = set(selected), set(), set()
    for t in active_tests:
        if t["test_id"] in selected_set:
            node_coverage.update(t.get("covers_node_ids", [])); node_coverage.add(t["owner_node_id"])
            interface_coverage.update(t.get("covers_interface_ids", []))
    gaps = [{"scope_type":"NODE","scope_id":n} for n in sorted(affected-node_coverage)]
    gaps += [{"scope_type":"INTERFACE","scope_id":i} for i in sorted(set(changed_interface_ids)-interface_coverage)]
    stale = []
    for e in project["evidence"]:
        subjects, interfaces = e.get("subject_node_ids", []), e.get("interface_refs", [])
        if not isinstance(subjects, list) or any(x not in node_map for x in subjects):
            raise ValidationError(f"invalid subject_node_ids in evidence {e['evidence_id']}")
        if not isinstance(interfaces, list) or any(x not in contract_map for x in interfaces):
            raise ValidationError(f"invalid interface_refs in evidence {e['evidence_id']}")
        if set(subjects)&affected or set(interfaces)&set(changed_interface_ids): stale.append(e["evidence_id"])
    impacted = sorted(affected-changed)
    return {
        "changed_nodes":sorted(changed), "changed_interfaces":sorted(changed_interface_ids),
        "direct_impacts":sorted(direct-changed), "transitive_impacts":impacted,
        "affected_nodes":sorted(affected), "selected_regression_tests":sorted(selected),
        "coverage_gaps":gaps, "stale_evidence_candidates":sorted(stale),
        "regression_obligations":[{"node_id":n,"required_checks":["revalidate_acceptance_criteria","review_interface_contracts","review_evidence_freshness"]} for n in impacted],
        "execution_permitted":False, "unresolved":[]
    }

def apply_event(project: dict[str, Any], event: dict[str, Any], *, expected_revision: int) -> dict[str, Any]:
    validate_project_map(project)
    if project["revision"] != expected_revision: raise RevisionConflict(f"expected revision {expected_revision}, found {project['revision']}")
    if not isinstance(event,dict) or not all(_nonempty(event.get(k)) for k in ("event_id","type","actor","reason","timestamp")): raise ValidationError("event identity, actor, reason and timestamp required")
    try: parsed=datetime.fromisoformat(event["timestamp"].replace("Z","+00:00"))
    except ValueError as exc: raise ValidationError("invalid timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None: raise ValidationError("timestamp must include timezone")
    if any(item.get("event_id") == event["event_id"] for item in project.get("change_log", [])):
        raise ValidationError("duplicate event_id; event replay is not idempotently accepted")
    payload=event.get("payload",{})
    if not isinstance(payload,dict): raise ValidationError("payload must be an object")
    result=deepcopy(project)
    if event["type"]=="NODE_STATUS_CHANGED":
        nodes={n["node_id"]:n for n in result["nodes"]}; nid=payload.get("node_id"); status=payload.get("status")
        if nid not in nodes or status not in NODE_STATES: raise ValidationError("unknown node or invalid status")
        if status in {"VERIFIED","ACCEPTED"} and not completion_gate(result,nid)["eligible"]: raise ValidationError("completion gate failed")
        if status=="ACCEPTED" and not _nonempty(payload.get("decision_id")): raise ValidationError("acceptance requires decision reference")
        if status=="ACCEPTED" and payload["decision_id"] not in {d["decision_id"] for d in result["decisions"]}: raise ValidationError("acceptance decision does not exist")
        nodes[nid]["status"]=status
    elif event["type"] == "NODE_VERIFICATION_RECORDED":
        node_id = payload.get("node_id")
        node = next((item for item in result["nodes"] if item["node_id"] == node_id), None)
        if node is None or node["status"] not in {"PLANNED", "READY", "ACTIVE", "COMPLETED_UNVERIFIED"}:
            raise ValidationError("node is unavailable for verification")
        if _blockers(result, node_id):
            raise ValidationError("node prerequisites must be verified before recording verification")
        criteria = node.get("acceptance_criteria", [])
        observations = payload.get("criteria")
        if not isinstance(observations, list):
            raise ValidationError("verification criteria must be a list")
        reviewed = _unique(observations, "criterion_id", "verification criterion")
        if not criteria or set(reviewed) != {item["criterion_id"] for item in criteria}:
            raise ValidationError("verification must cover every node criterion")
        evidence = {
            item["evidence_id"] for item in result["evidence"]
            if isinstance(item.get("subject_node_ids"), list) and node_id in item["subject_node_ids"]
        }
        for criterion in criteria:
            observation = reviewed[criterion["criterion_id"]]
            status, refs = observation.get("status"), observation.get("evidence_refs")
            if status not in ("PASSED", "FAILED"):
                raise ValidationError("criterion result must be PASSED or FAILED")
            if (not isinstance(refs, list) or not refs
                    or any(not _nonempty(ref) or ref not in evidence for ref in refs)):
                raise ValidationError("criterion result requires registered evidence linked to the node")
            criterion.update(status=status, evidence_refs=list(refs))
        node["status"] = (
            "VERIFIED" if completion_gate(result, node_id)["eligible"] else "COMPLETED_UNVERIFIED"
        )
    elif event["type"]=="LIFECYCLE_STAGE_CHANGED":
        stage=payload.get("stage")
        if stage not in LIFECYCLE: raise ValidationError("unknown lifecycle stage")
        old,new=LIFECYCLE.index(result["lifecycle_position"]["stage"]),LIFECYCLE.index(stage)
        if new>old+1: raise ValidationError("lifecycle stages cannot be skipped")
        result["lifecycle_position"]["stage"]=stage
    elif event["type"]=="DECISION_RECORDED":
        d=payload.get("decision")
        if not isinstance(d,dict) or not _nonempty(d.get("decision_id")): raise ValidationError("decision_id required")
        result["decisions"].append(d)
    elif event["type"]=="EVIDENCE_REGISTERED":
        e=payload.get("evidence")
        if not isinstance(e,dict) or not _nonempty(e.get("evidence_id")) or not _nonempty(e.get("source")): raise ValidationError("evidence id and source required")
        result["evidence"].append(e)
    elif event["type"]=="NODE_CREATED":
        node=payload.get("node")
        if not isinstance(node,dict) or not _nonempty(node.get("node_id")) or node.get("status") not in NODE_STATES:
            raise ValidationError("new node requires a unique ID and valid status")
        if node.get("parent_id") is not None and node.get("parent_id") not in {n["node_id"] for n in result["nodes"]}:
            raise ValidationError("new node parent does not exist")
        if node.get("node_type","TASK") not in {"PROJECT","WORKSTREAM","BRANCH","SUB_BRANCH","COMPONENT","WORK_PACKAGE","TASK","DELIVERABLE","MILESTONE","ISSUE","TEST"}:
            raise ValidationError("invalid node_type")
        result["nodes"].append(deepcopy(node))
    elif event["type"]=="NODE_PARENT_CHANGED":
        nodes={n["node_id"]:n for n in result["nodes"]}
        nid=payload.get("node_id"); parent=payload.get("parent_id")
        if nid not in nodes: raise ValidationError("unknown node")
        if parent is not None and parent not in nodes: raise ValidationError("unknown parent")
        if parent==nid: raise ValidationError("node cannot parent itself")
        nodes[nid]["parent_id"]=parent
    elif event["type"]=="NODE_ORDER_CHANGED":
        nodes={n["node_id"]:n for n in result["nodes"]}
        nid=payload.get("node_id"); order=payload.get("sort_order")
        if nid not in nodes: raise ValidationError("unknown node")
        if isinstance(order,bool) or not isinstance(order,int): raise ValidationError("sort_order must be an integer")
        nodes[nid]["sort_order"]=order
    else: raise ValidationError(f"unsupported event type: {event['type']}")
    result["revision"]+=1
    result["change_log"].append({"event_id":event["event_id"],"type":event["type"],"actor":event["actor"],"timestamp":event["timestamp"],"reason":event["reason"],"payload":deepcopy(payload),"revision":result["revision"]})
    validate_project_map(result)
    return result
