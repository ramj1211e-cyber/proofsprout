// Orthographic projection of a twisted torus. Draw back segments first.
function weave() {
  const mesh = [],
    points = [];
  const { sin, cos, PI } = Math;
  function project(u, v) {
    const R = 150 + 24 * cos(3 * u),
      r = 65 + 21 * sin(2 * u);
    const x = (R + r * cos(v)) * cos(u),
      y = (R + r * cos(v)) * sin(u);
    const z = r * sin(v) + 60 * sin(2 * u + 0.6);
    return [270 + x, 255 + y * 0.76 + z * 0.65, z * 0.76 - y * 0.65];
  }
  for (let i = 0; i < 42; i++) {
    let path = "",
      z = 0;
    for (let j = 0; j <= 216; j++) {
      const u = (j * PI) / 108,
        [x, y, d] = project(u, (i * PI) / 21 + u * 2);
      path += (path ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
      z += d;
      if (j % 12 === 0 && j) {
        mesh.push([z / 12, path]);
        if ((i * 37 + j) % 79 === 0) points.push([x, y, d]);
        path = "M" + x.toFixed(1) + " " + y.toFixed(1);
        z = 0;
      }
    }
  }
  return `<svg class="art" viewBox="0 0 540 510" aria-hidden="true">
  <defs><pattern id="grid" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="9" cy="9" r=".85" fill="currentColor" opacity=".23"/></pattern></defs>
  <rect width="540" height="510" fill="url(#grid)"/>
  <g transform="rotate(-27 270 255)" fill="none">
  ${mesh
    .sort((a, b) => a[0] - b[0])
    .map(
      ([d, p]) =>
        `<path stroke="${d > 45 ? "var(--ink)" : "var(--art)"}" stroke-width="1.25" opacity="${Math.max(0.18, 0.67 + d / 420).toFixed(2)}" d="${p}"/>`,
    )
    .join("")}
  ${points.map(([x, y, d]) => `<circle cx="${x}" cy="${y}" r="${d > 0 ? 6 : 4}" stroke="var(--paper)" stroke-width="2" fill="var(--art)"/>`).join("")}</g></svg>`;
}
