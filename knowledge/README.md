# Initial project contributions

Each seed is an original Apache-2.0 example. The source identifies the regression check or supporting documentation. Evidence is local, with no claim of independent user success. Version means the tested environment where recorded. The JavaScript sorting check uses Node.js as its runtime. Empty versions do not assert compatibility.

From the repository root with the development dependencies installed, run:

```sh
python -m pytest -q tests/test_seed.py
```

For the optional Node.js 26 checks install the following test-only dependencies in a disposable checkout. They are not server dependencies.

```sh
npm install --no-save --ignore-scripts --no-audit --no-fund typescript@7.0.2 react@19.3.1 react-dom@19.3.1 @electric-sql/pglite@0.6.3
node knowledge/check.cjs
npx --no-install tsc --noEmit --strict --noUncheckedIndexedAccess knowledge/check.ts
node knowledge/check.ts
```

On Linux with GNU sed and an executable temporary filesystem, run `sh knowledge/check.sh`. The test writes a private temporary script and removes it afterward. Ensure LF endings for check.sh.

## Evidence scope

Local checks passed for matrix independence, Git index behavior, FastAPI route order, JavaScript sorting, Node.js URL conversion, React server rendering, PostgreSQL null semantics via PGlite, TypeScript narrowing and Linux CRLF handling under WSL2. PostgreSQL here was the embedded WASM build, not a networked server. The XML syntax check passed with Python's XML parser. It is not an Android build. The original seed import keeps the Android and Docker cases unverified. See follow-up checks below. See [Android resources](https://developer.android.com/guide/topics/resources/string-resource) and [Docker context exclusions](https://docs.docker.com/build/concepts/context/).

Review these fixed scripts before running them locally. Never evaluate arbitrary record fields or user-submitted commands on a server.


## Follow-up verification on 2026-12-13

- Docker 29.1.3, isolated empty scratch build. A local README.md and a two-line Dockerfile with FROM scratch and COPY README.md /README.md reproduced the exclusion failure under *.md. Adding !README.md to .dockerignore made the same build succeed. No submitted code was run.
- Android AAPT2 2.20-14792394 on Windows, compile --dir res with a single values/strings.xml resource. A bare ampersand returned exit 1 with an invalid XML token. The escaped equivalent returned exit 0 and produced values_strings.arsc.flat. This tests the Android resource compiler, not a full Gradle build or device rendering.

These later checks are separate from the imported evidence and do not retroactively alter scores or the benchmark corpus.
