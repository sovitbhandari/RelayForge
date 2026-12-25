# Data mapping guide

Mappings are declarative JSON documents. They cannot execute code.

## Shape

```json
{
  "source_id_field": "id",
  "required": ["ticket_id", "subject"],
  "fields": {
    "id": "ticket_id",
    "subject": "subject",
    "delay_hours": { "target": "delay_hours", "transform": "integer" }
  }
}
```

Allowed transforms: `string`, `integer`, `number`, `boolean`, `datetime`.

Each normalized record preserves:

- source system
- source identifier
- original payload provenance
- transformation errors

## Examples

See:

- `customers/saas-support/mappings/northstar-tickets.json`
- `customers/saas-support/mappings/northstar-customers.json`
- `customers/saas-support/mappings/technical-incidents.json`
- `customers/logistics/mappings/shipments.json`

The shipment mapping is prepared for a later logistics implementation. Phase 3 does not add the Meridian workflow.
