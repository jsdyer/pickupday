const weekdays = [
  "SUNDAY",
  "MONDAY",
  "TUESDAY",
  "WEDNESDAY",
  "THURSDAY",
  "FRIDAY",
  "SATURDAY",
];
const dayLength = 86400000;
function inRing(lon, lat, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [x, y] = ring[j],
      [u, v] = ring[i],
      dx = u - x,
      dy = v - y;
    const length = dx * dx + dy * dy;
    if (length > 0) {
      const t = Math.max(
        0,
        Math.min(1, ((lon - x) * dx + (lat - y) * dy) / length),
      );
      if (Math.hypot(lon - x - t * dx, lat - y - t * dy) < 1e-7)
        return "boundary";
    }
    if (y > lat !== v > lat && lon < x + (dx * (lat - y)) / dy)
      inside = !inside;
  }
  return inside ? "inside" : "outside";
}
function inPolygon(lon, lat, rings) {
  const positions = rings.map((ring) => inRing(lon, lat, ring));
  if (positions.includes("boundary")) return "boundary";
  return positions[0] === "inside" && !positions.slice(1).includes("inside")
    ? "inside"
    : "outside";
}
export function locate(zones, lat, lon) {
  const matches = [];
  let onEdge = false;
  for (const zone of zones) {
    const hits = zone.polygons.map((rings) => inPolygon(lon, lat, rings));
    if (hits.includes("boundary")) onEdge = true;
    if (hits.includes("boundary") || hits.includes("inside"))
      matches.push(zone);
  }
  return { matches, boundary: onEdge || matches.length > 1 };
}
export function nextCollection(zone, start, cfg) {
  if (start < cfg.first || start > cfg.last || !zone.area) return null;
  // Include the previous regular day in case it moved into the visitor's date interval.
  for (let n = -1; n <= 8; n++) {
    const t = Date.parse(start + "T12:00:00Z") + n * dayLength,
      when = new Date(t),
      dow = when.getUTCDay();
    if (weekdays[dow] !== zone.day) continue;
    const regular = when.toISOString().slice(0, 10),
      actual = cfg.holiday_moves[regular] || regular;
    if (actual < start || actual < cfg.first || actual > cfg.last) continue;
    const monday = new Date(t - ((dow + 6) % 7) * dayLength)
      .toISOString()
      .slice(0, 10);
    const organicsArea = cfg.organics_area_by_monday[monday];
    if (!organicsArea) continue;
    return {
      regular,
      actual,
      material:
        zone.area === organicsArea ? "Organics (green cart)" : "Garbage",
    };
  }
  return null;
}
