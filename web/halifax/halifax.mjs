import { locate, nextCollection } from "./model.mjs";
const el = (id) => document.getElementById(id);
function append(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value;
  el("result").append(node);
}
async function start() {
  const response = await fetch("./areas.json");
  if (!response.ok) throw Error("Area file unavailable");
  const data = await response.json();
  function draw() {
    const { matches, boundary } = locate(
      data.zones,
      el("lat").valueAsNumber,
      el("lon").valueAsNumber,
    );
    el("result").replaceChildren();
    if (boundary) {
      append("h3", "Boundary or overlapping service areas");
      append(
        "p",
        "The point lies on a mapped edge or in more than one polygon. Check your civic address in the municipal calendar. Candidate areas: " +
          matches
            .map((z) => `${z.day} (${z.area || "no printed schedule"})`)
            .join(", ") +
          ".",
      );
      return;
    }
    if (!matches.length) {
      append("h3", "No published service polygon at this point");
      append("p", "Check the municipal calendar for the civic address.");
      return;
    }
    const zone = matches[0];
    if (zone.day === "NO COLLECT") {
      append("h3", "Municipal layer marks this polygon “NO COLLECT”");
      append(
        "p",
        "Confirm the arrangements for the address with HRM or the property operator.",
      );
      return;
    }
    append(
      "h3",
      zone.day[0] + zone.day.slice(1).toLowerCase() + " · " + zone.area,
    );
    append(
      "p",
      `${zone.service || "Service area unlisted"} · HRM polygon ${zone.id}. Recycling frequency recorded in the polygon: ${zone.recycling || "unspecified"}.`,
    );
    const next = nextCollection(zone, el("from").value, data.calendar);
    if (next) {
      append(
        "p",
        `${next.actual} · ${next.material}.` +
          (next.actual === next.regular
            ? " Regular collection day."
            : ` Holiday change from ${next.regular}.`),
      );
    } else
      append(
        "p",
        `Only the regular weekday is available for this selection. The dated calendar review covers ${data.calendar.first} through ${data.calendar.last}.`,
      );
  }
  function choose(lat, lon, date) {
    el("lat").value = lat;
    el("lon").value = lon;
    el("from").value = date;
    draw();
  }
  const points = data.calendar.checked_points;
  el("ordinary").addEventListener("click", () =>
    choose(points[0].lat, points[0].lon, "2026-12-14"),
  );
  el("holiday").addEventListener("click", () =>
    choose(points[1].lat, points[1].lon, "2026-12-25"),
  );
  el("boundary").addEventListener("click", () =>
    choose(44.6504615, -63.5812225, "2026-12-14"),
  );
  el("area-form").addEventListener("submit", (e) => {
    e.preventDefault();
    draw();
  });
  const today = new Date();
  const atlantic = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Halifax",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(today);
  const get = (type) => atlantic.find((p) => p.type === type).value;
  choose(
    points[0].lat,
    points[0].lon,
    `${get("year")}-${get("month")}-${get("day")}`,
  );
  el("area-controls").disabled = false;
}
start().catch(() => {
  el("result").textContent =
    "The Halifax area file could not be loaded. The worked examples and municipal calendar below remain available.";
});
