# Pickup Day

[Look up Calgary garbage, recycling and compost schedules](https://coolcode.ca/pickupday/). Enter a service address with its quadrant, choose a starting date, and compare the blue, green and black carts. The city calendar can also send reminders and confirm a service change.

<!-- coolcode:guide -->
Use a Calgary service address for seasonal cart days, or select a point in Halifax to check its regular weekday and December 2026 garbage and organics calendar. The Friday holiday example moves December 25 to December 26. A point on a shared edge returns the candidate areas and the official address calendar.
<!-- /coolcode:guide -->

## Source and scope

The City of Calgary [Waste and Recycling Collection Schedule](https://data.calgary.ca/Services-and-Amenities/Waste-and-Recycling-Collection-Schedule/jq4t-b745) supplies one residential service-address row per listed cart. It publishes each season’s projected dates, weekday and collection interval. We use the source’s July 17, 2017 even-week reference and calendar days in Calgary. Reported next dates stay within the dated seasons. A blank weekday, missing cart, conflicting schedule or date outside the edition directs the visitor to the city's calendar. Addresses with multiple distinct rules for one cart are counted in overall service coverage and excluded from that cart’s citywide weekday and frequency breakdowns. Each address is counted once per cart.

For single-family homes the city [announced two holiday changes](https://www.calgary.ca/waste/residential/holiday-waste-cart-pickup-schedule.html) for December 2026 and January 2027. When a computed collection falls on either date, the result shows the adjusted date alongside the original date. The lookup can also find an upcoming adjusted collection when the original Friday has passed. Businesses, multi-family buildings and private collection operators may follow different calendars. Consult [Calgary’s address calendar](https://www.calgary.ca/waste/residential/garbage-schedule.html) for current service, reminders, and exceptions.

Contains information licensed under the [Open Government Licence – City of Calgary](https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa). The City provided the source records. Pickup Day normalizes them independently.

## Privacy and downloads

Address, unit, quadrant and chosen date stay in the current tab. The search downloads the same compressed Calgary-wide index for everyone, only when a non-example address is submitted. The worked example uses records embedded in the page. Modern browsers open the gzip with DecompressionStream. Older browsers request the same data in plain JSON. There is no address in request URLs, local storage, reports or public result pages. The common CoolCode page counter counts visits. Official calendar links open without forwarding the entered address.

## Run and publish

Run these from the root with Python 3.12+ and Node 22+.

```sh
node --test tests/*.test.mjs
python -m unittest discover -s tests -v
python scripts/build.py
python -m http.server 8000 --directory dist
```

Open `http://localhost:8000/`. The build uses the versioned `snapshots/` directory and runs offline. For the browser checks install `tests/browser-requirements.txt`, run `python -m playwright install chromium`, then `python tests/browser_smoke.py`. Set `CHROMIUM_PATH` to use an existing Chromium executable.

GitHub Pages must use **GitHub Actions** as its build source. Push to `main` or manually dispatch `pages.yml` to test and publish the generated `dist/`. PRs exercise the build. The public routes include [citywide cart summaries](https://coolcode.ca/pickupday/results/) and a child sitemap at [sitemap.xml](https://coolcode.ca/pickupday/sitemap.xml).

## Refresh and customize

Run `python scripts/refresh.py` to compare the source row count, distinct address count, creation dates and edition timestamp with the saved edition. An unchanged edition receives a new source check after its compressed index checksum is verified. New editions are retrieved in one official CSV request. The collector validates every row, compares unique address and row totals with the city, checks for concurrent source changes, and only then replaces the capture. Use `--force` to repeat the import. GitHub’s `refresh.yml` runs Mondays at 11:19 UTC and supports a manual `full` input. It commits verified snapshots with the Actions bot identity and dispatches the Pages workflow. The schedule guard and independent CoolCode watchdog monitor this collector.

`config.json` contains the worked example, cart labels and saved result paths, the city’s published cycle reference, and explicitly dated single-family holiday changes. Check the city holiday bulletin before changing an exception. To change the example, enter any exact published service address (include a leading `#unit` for individual units), run `python scripts/refresh.py --force`, rebuild and run the tests. Expansion to another city needs that city’s data adapter, service vocabulary and cycle definitions. Adding a new Calgary cart requires a config entry and a reviewed public guide name. The build derives counts and frequency tables from the full capture.

Scheduled fetches need no key. `snapshots/status.json` records publisher edition dates, check time, summary counts, capture digest and transfer size. The public `data/city.json` is an expanded, compact derivative: street suffixes map to groups of a schedule-profile ID and pipe-delimited civic numbers. Profiles refer to full cart rules with summer and winter weekdays, intervals and date bounds. The original dataset has the full tabular schema and geometry.

## Halifax collection areas

[Open the Halifax service-area lookup](https://coolcode.ca/pickupday/halifax/). The weekly workflow also checks the [municipal ArcGIS layer](https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/SolidWasteCollectionAreas/FeatureServer/0) against its complete object ID set and reissues four point queries. The retained service-area geometries use six-decimal WGS84 coordinates. A boundary or overlapping polygon returns candidate schedules and an official address-calendar link; a missing polygon and a published no-collection polygon remain distinct. The page starts without an assumed location. Visitors can open the municipal address calendar, type coordinates or explicitly request one device position. The page displays the estimated accuracy and processes coordinates locally without storing them.

The [municipal 2026 PDF calendar](https://cdn.halifax.ca/sites/default/files/documents/home-property/garbage-recycling-green-cart/cc_hsw_wastecollectionschedule2026-print.pdf) provides the manually reviewed weekly garbage/organics schedule and alternate holiday dates for December 1, 2026 through January 2, 2027. The reader shows only the ordinary weekday outside this window. Recycling dates, property eligibility and weather cancellations require the municipality’s address calendar. `COLL_SCHED` (Area I / Area II) selects the calendar; `COLL_AREA` and `RECYCLEFRQ` are independent source labels.

To update the calendar, check the original PDF against each week and alternate date in `halifax-calendar.json`, update its coverage, examples and SHA-256, then edit the worked explanation and regression checks. Run `python3 scripts/halifax.py`, `node --test tests/*.test.mjs`, `python3 -m unittest discover -s tests -v`, `python3 scripts/build.py` and the browser smoke test. The importer rejects an unseen PDF revision and leaves the saved snapshot intact. The existing Monday refresh workflow retains both municipalities’ validated data. Halifax's `halifax/status.json` gives its own source check time and calendar coverage.
