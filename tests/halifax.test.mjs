import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import zlib from "node:zlib";
import { locate, nextCollection } from "../web/halifax/model.mjs";
const d = JSON.parse(
  zlib.gunzipSync(
    fs.readFileSync(new URL("../snapshots/halifax.json.gz", import.meta.url)),
  ),
);
test("four GIS point checks, edge ambiguity and outside coverage", () => {
  for (const p of d.calendar.checked_points) {
    const r = locate(d.zones, p.lat, p.lon);
    assert.equal(r.boundary, false);
    assert.equal(r.matches.length, 1);
    assert.equal(r.matches[0].day, p.weekday);
    assert.equal(r.matches[0].area, p.schedule);
  }
  const edge = locate(d.zones, 44.6504615, -63.5812225);
  assert.ok(edge.boundary);
  assert.deepEqual(edge.matches.map((z) => z.day).sort(), [
    "MONDAY",
    "TUESDAY",
  ]);
  assert.equal(locate(d.zones, 0, 0).matches.length, 0);
});
test("dated ordinary and holiday windows end without extrapolating", () => {
  const friday = locate(d.zones, 44.682488, -63.581118).matches[0];
  for (const input of ["2026-12-25", "2026-12-26"])
    assert.deepEqual(nextCollection(friday, input, d.calendar), {
      regular: "2026-12-25",
      actual: "2026-12-26",
      material: "Organics (green cart)",
    });
  assert.equal(
    nextCollection(friday, "2027-01-02", d.calendar).actual,
    "2027-01-02",
  );
  assert.equal(nextCollection(friday, "2027-01-03", d.calendar), null);
  assert.equal(
    nextCollection(
      locate(d.zones, 44.6486, -63.575).matches[0],
      "2026-12-14",
      d.calendar,
    ).material,
    "Organics (green cart)",
  );
});
