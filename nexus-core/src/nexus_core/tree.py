"""Deterministic Project Tree Engine over the canonical Project Intelligence Map."""
from __future__ import annotations
from collections import Counter
from typing import Any
from .engine import ValidationError, apply_event, validate_project_map

def _sort_key(node: dict[str, Any]) -> tuple[int, str, str]:
    order = node.get("sort_order", node.get("created_order", 0))
    if isinstance(order, bool) or not isinstance(order, int):
        raise ValidationError(f"node {node['node_id']} sort order must be an integer")
    return order, str(node.get("title", "")).casefold(), node["node_id"]

def _index(project):
    validate_project_map(project)
    return {n["node_id"]: n for n in project["nodes"]}

def build_project_tree(project: dict[str, Any]) -> dict[str, Any]:
    """Return a deterministic forest; dependency edges remain a separate graph."""
    nodes = _index(project)
    children = {None: []}
    for node in nodes.values():
        children.setdefault(node["node_id"], [])
        children.setdefault(node.get("parent_id"), []).append(node)
    for siblings in children.values():
        siblings.sort(key=_sort_key)
    def materialize(node):
        return {"node_id": node["node_id"], "title": node.get("title", node["node_id"]),
                "node_type": node.get("node_type", "TASK"), "status": node["status"],
                "parent_id": node.get("parent_id"),
                "sort_order": node.get("sort_order", node.get("created_order", 0)),
                "children": [materialize(child) for child in children[node["node_id"]]]}
    roots = [materialize(n) for n in children[None]]
    return {"project_id": project["project_id"], "revision": project["revision"],
            "roots": roots, "summary": summarize_project_tree(project)}

def flatten_project_tree(project: dict[str, Any]) -> list[dict[str, Any]]:
    tree = build_project_tree(project); rows = []
    def walk(items, depth, ancestors):
        for item in items:
            path = ancestors + [item["node_id"]]
            rows.append({"node_id": item["node_id"], "parent_id": item["parent_id"],
                         "depth": depth, "path": path, "title": item["title"],
                         "node_type": item["node_type"], "status": item["status"],
                         "sort_order": item["sort_order"]})
            walk(item["children"], depth + 1, path)
    walk(tree["roots"], 0, [])
    return rows

def get_node_path(project: dict[str, Any], node_id: str) -> list[str]:
    nodes = _index(project)
    if node_id not in nodes: raise ValidationError(f"unknown node: {node_id}")
    path=[]; current=node_id
    while current is not None:
        path.append(current); current=nodes[current].get("parent_id")
    return list(reversed(path))

def get_descendants(project: dict[str, Any], node_id: str, *, include_self: bool=False) -> list[str]:
    nodes=_index(project)
    if node_id not in nodes: raise ValidationError(f"unknown node: {node_id}")
    children={key:[] for key in nodes}
    for ident,node in nodes.items():
        if node.get("parent_id") is not None: children[node["parent_id"]].append(ident)
    for values in children.values(): values.sort(key=lambda ident:_sort_key(nodes[ident]))
    result=[node_id] if include_self else []
    def visit(parent):
        for child in children[parent]: result.append(child); visit(child)
    visit(node_id)
    return result

def get_siblings(project: dict[str, Any], node_id: str) -> list[str]:
    nodes=_index(project)
    if node_id not in nodes: raise ValidationError(f"unknown node: {node_id}")
    parent=nodes[node_id].get("parent_id")
    return [n["node_id"] for n in sorted((n for n in nodes.values() if n.get("parent_id")==parent),key=_sort_key)]

def summarize_project_tree(project: dict[str, Any]) -> dict[str, Any]:
    nodes=_index(project); child_counts={ident:0 for ident in nodes}; roots=0; depths=[]
    for node in nodes.values():
        parent=node.get("parent_id")
        if parent is None: roots+=1
        else: child_counts[parent]+=1
        depths.append(len(get_node_path(project,node["node_id"]))-1)
    states=Counter(n["status"] for n in nodes.values())
    types=Counter(n.get("node_type","TASK") for n in nodes.values())
    return {"node_count":len(nodes),"root_count":roots,
            "leaf_count":sum(v==0 for v in child_counts.values()),
            "max_depth":max(depths,default=-1),
            "status_counts":dict(sorted(states.items())),
            "type_counts":dict(sorted(types.items()))}

def _event(project,event,expected_revision):
    if isinstance(expected_revision,bool) or not isinstance(expected_revision,int):
        raise ValidationError("expected_revision must be an integer")
    return apply_event(project,event,expected_revision=expected_revision)

def create_node(project,node,*,expected_revision,event_id,actor,reason,timestamp):
    """Create a node through the audited, revision-checked event path."""
    if not isinstance(node,dict): raise ValidationError("node must be an object")
    from copy import deepcopy
    return _event(project,{"event_id":event_id,"type":"NODE_CREATED","actor":actor,
        "reason":reason,"timestamp":timestamp,"payload":{"node":deepcopy(node)}},expected_revision)

def move_node(project,node_id,new_parent_id,*,expected_revision,event_id,actor,reason,timestamp):
    """Move a node; final map validation rejects unknown parents and ancestry cycles."""
    return _event(project,{"event_id":event_id,"type":"NODE_PARENT_CHANGED","actor":actor,
        "reason":reason,"timestamp":timestamp,
        "payload":{"node_id":node_id,"parent_id":new_parent_id}},expected_revision)

def reorder_node(project,node_id,sort_order,*,expected_revision,event_id,actor,reason,timestamp):
    """Set sibling presentation order without changing node identity."""
    return _event(project,{"event_id":event_id,"type":"NODE_ORDER_CHANGED","actor":actor,
        "reason":reason,"timestamp":timestamp,
        "payload":{"node_id":node_id,"sort_order":sort_order}},expected_revision)
