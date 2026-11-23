# SyncPipe

SyncPipe is a lightweight command-line tool that syncs database schemas between Postgres instances.

## Why We Built This

Migrating Postgres schemas across multiple regional instances shouldn't require complex ORM migrations. We needed a predictable, single-binary CLI that inspects table constraints and outputs deterministic SQL diffs.

## Installation

```bash
cargo install syncpipe
```

## Quick Start

Run a dry-run schema diff against your staging replica:

```bash
syncpipe diff --source postgres://user@db1/prod --target postgres://user@db2/staging
```

All operations run within isolated read transactions. No schema mutations occur without explicit confirmation.
