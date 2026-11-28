# CIE — Change Impact Engine

CIE turns an explicit change set into a deterministic impact and validation plan. It never modifies the map, mutates evidence, executes tests, dispatches work or authorizes releases.

## API
The legacy call `analyze_change_impact(project, changed_node_ids)` remains supported. Optional interface analysis: `analyze_change_impact(project, changed_node_ids, changed_interface_ids=["orders.v1"])`.

## Optional registries
- `interface_contracts`: unique `interface_id`, `provider_node_id`, `consumer_node_ids`, optional non-empty `contract_version`, and `status` ACTIVE/DEPRECATED (default ACTIVE).
- `test_catalog`: unique `test_id`, `owner_node_id`, optional `covers_node_ids`, `covers_interface_ids`, and `status` ACTIVE/DISABLED (default ACTIVE).
- Evidence may declare `subject_node_ids` and `interface_refs`.

All declared references are validated; malformed or dangling references fail closed.

## Propagation and test planning
Dependency impacts flow from prerequisites to dependants using the existing map direction. Changed ACTIVE interface contracts propagate from provider to declared consumers; DEPRECATED contracts do not. Active tests are selected when their owner/coverage intersects affected nodes or their interface coverage intersects changed interfaces. Disabled tests are excluded. CIE reports uncovered affected nodes and changed interfaces.

Evidence explicitly tied to an affected node or changed interface is reported as a stale candidate for human review. No evidence is automatically invalidated.

## Output and safety
The result includes direct/transitive impacts, affected nodes, selected tests, coverage gaps, stale evidence candidates and regression obligations. `execution_permitted` is always false. Test selection is not test execution.

## Limitations
No automatic source diff or symbol-level analysis; no test-runner adapter, sandbox, execution, result ingestion or attestation; no automatic evidence mutation; no authorization or external action capability.
