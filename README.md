# Pickup Day

[Look up Calgary garbage, recycling and compost schedules](https://coolcode.ca/pickupday/). Enter a service address with its quadrant, choose a starting date, and compare the blue, green and black carts. The city calendar can also send reminders and confirm a service change.

<!-- coolcode:guide -->
Try the Woodbine example to see all three carts, or enter your Calgary service address and change the starting date. The city defines the even collection cycle from the week beginning July 17, 2017. Use its address calendar for holiday changes and shared-building service.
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
