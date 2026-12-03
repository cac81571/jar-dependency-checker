# sample-ant-project

Manual trial fixture for `jar-dep-check`.

Expected roughly:

- **USED**: `lib/acme-client.jar`, `lib/commons-lang3-stub.jar`
- **UNUSED**: `lib/unused-logging.jar`
- **Excluded**: `lib/optional/` (via `.jar-dep-ignore`), `build/` (default)

```bash
jar-dep-check examples/sample-ant-project
```
