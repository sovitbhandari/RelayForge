# PostgreSQL integration guide

The PostgreSQL connector reads approved external customer databases. It is not a console for RelayForge's internal application database.

## Security boundary

| Database | Purpose | Role |
| --- | --- | --- |
| `relayforge` | Platform identity, workflows, integrations, audit | `relayforge_app` / `relayforge_migrator` |
| `customer_ops` | Synthetic external customer source used by local demos | `customer_reader` (SELECT only) |

The connector:

- requires host and database
- validates the destination host with the same private-network policy used by HTTP connectors, plus the development allowlist
- uses read-only credentials by default
- sets `default_transaction_read_only`
- executes only allowlisted `SELECT` statements
- rejects writes, DDL, stacked statements, and unlisted query names

Users, workflows, and agents cannot submit arbitrary SQL.

## Local fixture

`make bootstrap-db` creates `customer_ops.shipments` with synthetic `SH-100` and `SH-101` rows. This dataset exists to demonstrate mapping and synchronization. It is not a logistics workflow implementation.
