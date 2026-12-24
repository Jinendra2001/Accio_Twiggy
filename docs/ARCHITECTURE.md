# Architecture review

The [root architecture document](../ARCHITECTURE.md) holds the submission diagram and data model. Review changes against three invariants.

- Both clients reach the same authorization and commerce checks.
- Catalog text cannot authorize an action.
- Concurrent approvals for one cart version can create at most one order.
