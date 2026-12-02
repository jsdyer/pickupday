"""Validate Halifax area boundaries, reviewed calendar file and public test points."""

from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DAYS = {"MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY"}


def read(url):
    with urlopen(
        Request(url, headers={"User-Agent": "CoolCode Halifax collection-area source check"}), timeout=60
    ) as response:
        return response.read()


def query(layer, values):
    returned = json.loads(read(layer + "/query?" + urlencode(values)))
    if "error" in returned or returned.get("exceededTransferLimit"):
        raise ValueError("Incomplete HRM service layer")
    return returned


def pack(features, ids):
    result = []
    seen = set()
    for f in features:
        p = f["properties"]
        shape = f["geometry"]
        oid = p["OBJECTID"]
        day = p["COLLECT"]
        area = p["COLL_SCHED"]
        if (
            oid in seen
            or day not in DAYS | {"NO COLLECT"}
            or (day in DAYS and area not in ("Area I", "Area II"))
        ):
            raise ValueError("Review HRM day, schedule or area key")
        if shape["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError("Unrecognised service polygon")
        polygons = [shape["coordinates"]] if shape["type"] == "Polygon" else shape["coordinates"]
        for rings in polygons:
            if not rings or any(
                len(ring) < 4
                or ring[0] != ring[-1]
                or any(not (-67 < x < -59 and 43 < y < 47) for x, y in ring)
                for ring in rings
            ):
                raise ValueError("Review HRM geometry")
        result.append(
            {
                "id": oid,
                "day": day,
                "area": area,
                "service": p["COLL_AREA"],
                "recycling": p["RECYCLEFRQ"],
                "polygons": polygons,
            }
        )
        seen.add(oid)
    if not seen or seen != set(ids):
        raise ValueError("Returned polygon IDs differ from the complete service layer")
    return sorted(result, key=lambda r: r["id"])


def main():
    cfg = json.loads((ROOT / "halifax-calendar.json").read_text())
    layer = cfg["layer"]
    if sha256(read(cfg["calendar"])).hexdigest() != cfg["calendar_sha256"]:
        raise ValueError(
            "Recheck the calendar legend, dates and holiday exceptions against the revised HRM PDF"
        )
    ids = query(layer, {"where": "1=1", "returnIdsOnly": "true", "f": "json"})["objectIds"]
    data = query(
        layer,
        {
            "where": "1=1",
            "outFields": "OBJECTID,COLLECT,COLL_AREA,RECYCLEFRQ,COLL_SCHED",
            "outSR": 4326,
            "returnGeometry": "true",
            "geometryPrecision": 6,
            "f": "geojson",
        },
    )
    zones = pack(data["features"], ids)
    for point in cfg["checked_points"]:
        response = query(
            layer,
            {
                "geometry": f'{point["lon"]},{point["lat"]}',
                "geometryType": "esriGeometryPoint",
                "inSR": 4326,
                "spatialRel": "esriSpatialRelIntersects",
                "outFields": "COLLECT,COLL_SCHED",
                "returnGeometry": "false",
                "f": "json",
            },
        )
        if [
            (r["attributes"]["COLLECT"], r["attributes"]["COLL_SCHED"]) for r in response["features"]
        ] != [(point["weekday"], point["schedule"])]:
            raise ValueError("Recheck calendar and boundary example: " + point["name"])
    status = {
        "checked_at": datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z"),
        "zone_count": len(zones),
        "scheduled_zones": sum(r["day"] in DAYS for r in zones),
        "calendar_start": cfg["first"],
        "calendar_end": cfg["last"],
        "layer": layer,
        "calendar": cfg["calendar"],
    }
    raw = json.dumps(
        {"zones": zones, "calendar": cfg, "status": status}, ensure_ascii=False, separators=(",", ":")
    ).encode()
    path = ROOT / "snapshots/halifax.json.gz"
    temp = path.with_suffix(".tmp")
    temp.write_bytes(gzip.compress(raw, mtime=0))
    temp.replace(path)
    print(
        f"Verified {len(zones)} polygons, four municipal point queries and the reviewed calendar",
        flush=True,
    )


if __name__ == "__main__":
    main()
