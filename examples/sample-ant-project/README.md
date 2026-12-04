# sample-ant-project

Manual trial fixture for `jar-dep-check`.

Expected roughly:

- **USED**: `lib/acme-client.jar`, `lib/commons-lang3-stub.jar`
  (Java imports), `lib/seam-stub.jar` (XML FQCN in `src/WEB-INF/components.xml`)
- **UNUSED**: `lib/unused-logging.jar`
- **Excluded**: `lib/optional/` (via `.jar-dep-ignore`), `build/` (default)

```bash
jar-dep-check examples/sample-ant-project
jar-dep-gav examples/sample-ant-project --format tsv
```
