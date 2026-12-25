# CSV import guide

CSV imports are organization-scoped and stored under `CSV_UPLOAD_DIR/<organization_id>/<integration_id>.csv`.

## Controls

- Maximum upload size: 1 MB
- Null bytes rejected
- Encoding detection among UTF-8 with BOM, UTF-8, and Latin-1
- Header validation
- Column mapping through the shared mapping engine
- Type conversion using allowlisted transforms
- Row-level validation
- Duplicate source identifier detection in previews
- Unexpected column reporting

## Atomicity

CSV imports support **partial success**. Valid rows can be previewed or synchronized while invalid rows are reported. Imports are not all-or-nothing. Synchronization stops before advancing a checkpoint when a page contains invalid records.

## Incremental imports

CSV reads page by row offset. Re-uploading a file replaces the stored object for that integration instance. Previously normalized records remain until a later synchronization updates them by source identifier.
