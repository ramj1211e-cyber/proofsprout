// Standalone reproduction suite. No submitted strings are evaluated.
const assert = require("node:assert/strict")
const { pathToFileURL, fileURLToPath } = require("node:url")
const path = require("node:path")
const { renderToStaticMarkup } = require("react-dom/server")
const { createElement: h } = require("react")
const { PGlite } = require("@electric-sql/pglite")

async function check() {
  const values = [8, 12, 3]
  assert.deepEqual([...values].sort(), [12, 3, 8])
  assert.deepEqual([...values].sort((a,b) => a-b), [3, 8, 12])
  assert.deepEqual(values, [8, 12, 3])
  console.log("javascript-sort PASS", process.version)
  const file = path.resolve("day #3.txt")
  const url = pathToFileURL(file)
  assert.ok(url.pathname.endsWith("day%20%233.txt"))
  assert.equal(fileURLToPath(url), file)
  console.log("node-file-url PASS", process.version)
  const render = x => renderToStaticMarkup(h("p", null, x))
  const n = 0
  assert.equal(render(n && h("b")), "<p>0</p>")
  assert.equal(render(n > 0 && h("b")), "<p></p>")
  assert.equal(render(1 > 0 && h("b")), "<p><b></b></p>")
  console.log("react-zero PASS", require("react").version)
  const db = new PGlite()
  try {
    const { rows } = await db.query("SELECT NULL::int = NULL::int AS ordinary, NULL::int IS NOT DISTINCT FROM NULL::int AS same, 2 IS NOT DISTINCT FROM NULL::int AS mixed, current_setting('server_version') AS version")
    assert.equal(rows[0].ordinary, null)
    assert.equal(rows[0].same, true)
    assert.equal(rows[0].mixed, false)
    console.log("postgres-null PASS", rows[0].version)
  } finally { await db.close() }
}
check().catch(error => { console.error(error); process.exitCode = 1 })
