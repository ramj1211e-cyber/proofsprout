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

Local checks passed for matrix independence, Git index behavior, FastAPI route order, JavaScript sorting, Node.js URL conversion, React server rendering, PostgreSQL null semantics via PGlite, TypeScript narrowing and Linux CRLF handling under WSL2. PostgreSQL here was the embedded WASM build, not a networked server. The XML syntax check passed with Python's XML parser. It is not an Android build. Android and Docker remain unverified until the documented native checks run. See [Android resources](https://developer.android.com/guide/topics/resources/string-resource) and [Docker context exclusions](https://docs.docker.com/build/concepts/context/).

Review these fixed scripts before running them locally. Never evaluate arbitrary record fields or user-submitted commands on a server.

