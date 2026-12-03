# jar-dep-check

Ant ビルドの Java プロジェクト配下にある JAR を収集し、アプリの `.java` ソースから **直接 import されているか** を判定する CLI です。Maven 移行時に、依存として追加すべき JAR の洗い出しに使います。

ソース検索には [ripgrep](https://github.com/BurntSushi/ripgrep) (`rg`) を使います。

## Requirements

- Python 3.11+
- `rg` (ripgrep) が PATH 上にあること

## Install

```bash
pip install -e ".[dev]"
```

## Usage

```bash
jar-dep-check <project-root>
# or
python -m jar_dep_check <project-root>
```

### Options

| Option | Description |
|--------|-------------|
| `--config <path>` | 除外設定ファイル（省略時は `<project-root>/.jar-dep-ignore`） |
| `--src <dir>` | import 検索のルート（省略時は project root） |
| `--format text\|json` | 出力形式（デフォルト: `text`） |

### Example

```bash
jar-dep-check ./my-ant-app
jar-dep-check ./my-ant-app --src ./my-ant-app/src --format json
```

### Try with the sample project

```bash
python examples/generate_sample_project.py   # if JARs are missing
jar-dep-check examples/sample-ant-project
```

See [`examples/sample-ant-project/`](examples/sample-ant-project/) for expected USED / UNUSED / excluded JARs.

## Exclude config (`.jar-dep-ignore`)

gitignore と同じ構文（`pathspec` の gitwildmatch）です。

```gitignore
# 追加で除外したいパス
lib/optional/
**/generated/
third-party/huge.jar
```

デフォルトでも次を除外します（設定ファイルが無くても適用）:

- `.git/`
- `build/`, `dist/`, `out/`, `bin/`, `target/`

## How it works

1. プロジェクト配下の `*.jar` を再帰収集（除外ルール適用）
2. 各 JAR 内の `.class` からパッケージ名を抽出
3. `rg` で `.java` の `import` 行を一度に収集
4. パッケージをセグメント境界で突合し、USED / UNUSED を報告

## Limitations

- リフレクションや `Class.forName`、文字列でのクラス名参照は検出しません（import ベース）
- 同一パッケージを複数 JAR が持つ場合、いずれも USED になり得ます
- 推移依存が実行時に必要かどうかまでは判定しません
- `rg` が必須です

## Development

```bash
pip install -e ".[dev]"
pytest
```
