# jar-dep-check

Ant ビルドの Java プロジェクト配下にある JAR を収集し、アプリの `.java` の **import** および `.xml` 内の **FQCN 風参照**（Spring Batch / Seam の `class="..."` など）から直接使われているかを判定する CLI です。Maven 移行時に、依存として追加すべき JAR の洗い出しに使います。

ソース検索には [ripgrep](https://github.com/BurntSushi/ripgrep) (`rg`) を使います。

## Requirements

- Python 3.11+
- `rg` (ripgrep) が PATH 上にあること

## Install

### Virtual environment (`.venv`)

プロジェクト専用の Python 環境です。依存をシステム全体と分け、VS Code のデバッグもこの環境を使います。

```bash
# 作成（Python 3.11+。デバッグ安定のため 3.12 推奨）
python -m venv .venv

# 有効化
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (cmd):
.\.venv\Scripts\activate.bat
# macOS / Linux:
source .venv/bin/activate

# このプロジェクトを editable インストール
pip install -e ".[dev]"
```

`.venv` は Git 管理対象外です。クローン後は上記で作り直してください。

Cursor / VS Code では [`.vscode/settings.json`](.vscode/settings.json) が  
`${workspaceFolder}/.venv/Scripts/python.exe` を指すので、ステータスバーのインタープリタが `.venv` になっていることを確認してから F5 デバッグしてください。

**補足:** 実行自体は Python 3.11+ で可ですが、現時点では **Python 3.14 と debugpy の相性が悪い**ことがあります。デバッグ用途では 3.12 の `.venv` を推奨します。

仮想環境を使わない場合:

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
| `--src <dir>` | `.java` / `.xml` 検索のルート（省略時は project root） |
| `--format text\|json\|tsv-file\|tsv-jar` | 出力形式（デフォルト: `text`）。`tsv-file`=ヒットファイルごと1行、`tsv-jar`=JARごと1行 |
| `--max-files N` | JAR あたりのヒットファイル上限。`0`=全件（デフォルト）、正の数で件数制限 |
| `--jar <path>` | 調査対象 JAR を指定（繰り返し可）。ファイル名のみ（例: `acme.jar`）なら同名をすべて対象。ディレクトリ付きパスはカレントディレクトリ基準 |

### Example

```bash
jar-dep-check ./my-ant-app
jar-dep-check ./my-ant-app --src ./my-ant-app/src --format json
jar-dep-check ./my-ant-app --format tsv-file > by-file.tsv
jar-dep-check ./my-ant-app --format tsv-jar > by-jar.tsv
jar-dep-check ./my-ant-app --format tsv-file --max-files 3
jar-dep-check ./my-ant-app --jar ./my-ant-app/lib/acme.jar --format tsv-jar
jar-dep-check ./my-ant-app --jar lib/a.jar --jar lib/b.jar
jar-dep-check ./my-ant-app --jar acme.jar
```

TSV 列:

| Column | Example |
|--------|---------|
| `jar_file` | `acme-client.jar` |
| `jar_dir` | `lib/` |
| `status` | `used` / `unused` / `error` |
| `matched_classes` | `com.acme.Client,com.acme.util.*`（カンマ区切り） |
| `files` | `tsv-file` 時は1パス。`tsv-jar` 時はカンマ区切り |
| `error` | （エラー時のみ） |

### Try with the sample project

```bash
python examples/generate_sample_project.py   # if JARs are missing
jar-dep-check examples/sample-ant-project
```

See [`examples/sample-ant-project/`](examples/sample-ant-project/) for expected USED / UNUSED / excluded JARs.

## GAV command (`jar-dep-gav`)

JAR 内の `META-INF/maven/**/pom.properties` から Maven 座標（GAV）を読み取り、あわせて **JAR ファイル全体の SHA-1**（小文字 hex）を出力します（オフライン）。依存チェックとは別コマンドです。`rg` は不要です。

SHA-1 は Maven Central の checksum 検索（例: `central.sonatype.com/solrsearch/select?q=1:"<sha1>"`）に使えます。

```bash
jar-dep-gav <project-root>
jar-dep-gav <project-root> --format tsv
jar-dep-gav <project-root> --format json --jar acme.jar
```

| Option | Description |
|--------|-------------|
| `--config <path>` | 除外設定（省略時は `<project-root>/.jar-dep-ignore`） |
| `--format text\|json\|tsv` | 出力形式（デフォルト: `text`） |
| `--jar <path>` | 対象 JAR 指定（`jar-dep-check` と同じ規則） |

TSV 列: `jar_file`, `jar_dir`, `sha1`, `groupId`, `artifactId`, `version`, `error`  
（1 JAR に複数の `pom.properties` がある場合は GAV ごと 1 行。`sha1` は同じ値が繰り返されます）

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
2. 各 JAR 内の `.class` からトップレベルクラス（FQCN）を抽出
3. `rg` で `.java` の `import` 行と、`.xml` 内の FQCN 風文字列を収集
4. **クラス単位**で突合し、USED / UNUSED を報告（`import pkg.*` のみそのパッケージに属するクラスがあればヒット）

## Limitations

- リフレクションや `Class.forName`、`.properties` などは検出しません
- XML はパーサではなく文字列スキャンです（URL は除外、誤検知・漏れの余地あり）
- GAV（`jar-dep-gav`）は JAR 埋め込みの `pom.properties` のみ（Maven Central 検索・ファイル名推測なし）
- 同一クラスを複数 JAR が持つ場合、いずれも USED になり得ます
- `import pkg.*` はパッケージ内のいずれかのクラスがあれば USED（クラスまでは特定しない）
- 推移依存が実行時に必要かどうかまでは判定しません
- 依存チェックには `rg` が必須です（`jar-dep-gav` は不要）

## Build Windows exe

[PyInstaller](https://pyinstaller.org/) で単一 exe を作れます（Python 不要で実行可能）。

```bash
pip install -e ".[build-exe]"
python scripts/build_exe.py
# -> dist/jar-dep-check.exe
```

```bash
dist\jar-dep-check.exe examples\sample-ant-project --format tsv-jar
```

**注意:** exe 化しても **`rg` (ripgrep) は別途 PATH に必要** です（検索自体は外部の `rg` を呼びます）。

## Development

```bash
# .venv を有効化したうえで
pip install -e ".[dev]"
pytest
```

デバッグ構成は [`.vscode/launch.json`](.vscode/launch.json) にあります（サンプルプロジェクト向け）。
