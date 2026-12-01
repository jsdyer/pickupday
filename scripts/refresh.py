"""Capture a consistent City of Calgary edition and assemble a compact citywide index."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
FIELDS = 'address,community,commodity,collection_day_summer,clect_int_summer,collection_day_winter,clect_int_winter,summer_start,summer_end,winter_start,winter_end'.split(',')
RULE_FIELDS = [key for key in FIELDS if key not in ('address', 'community')]
DAYS = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
SEASON_FIELDS = ('summer_start', 'summer_end', 'winter_start', 'winter_end')


def get(url):
    return urlopen(Request(url, headers={'User-Agent': 'Pickup Day open data collector', 'Accept-Encoding': 'gzip'}), timeout=240)


def json_get(url):
    with get(url) as response:
        raw = response.read()
    return json.loads(gzip.decompress(raw) if raw.startswith(b'\x1f\x8b') else raw)


def edition(source):
    meta = json_get(f'https://data.calgary.ca/api/views/{source}')
    query = urlencode({'$select': 'count(*) as rows,count(distinct address) as addresses,min(create_dt_utc) as oldest,max(create_dt_utc) as newest'})
    result = json_get(f'https://data.calgary.ca/resource/{source}.json?{query}')[0]
    stamp = datetime.fromtimestamp(meta['rowsUpdatedAt'],timezone.utc).isoformat()
    return {'edition': stamp, 'rows': int(result['rows']), 'addresses': int(result['addresses']),
            'source_start': result['oldest'][:10], 'source_end': result['newest'][:10]}


def pack(rows, expected, config):
    by_address = defaultdict(set)
    rule_ids = {}
    row_count = 0
    for row in rows:
        row_count += 1
        address = ' '.join(row['address'].upper().split())
        if not address or ' ' not in address:
            raise ValueError(f'Invalid service address on line {row_count}')
        if row['commodity'] not in config['carts']:
            raise ValueError(f"Review new cart type {row['commodity']!r}")
        for season in ('summer', 'winter'):
            if row[f'collection_day_{season}'] not in [*DAYS, ''] or row[f'clect_int_{season}'] not in ('EVERY','EVEN','ODD',''):
                raise ValueError(f'Unrecognised schedule on line {row_count}')
            start, end = (date.fromisoformat(row[f'{season}_{bound}'][:10]) for bound in ('start', 'end'))
            if end < start:
                raise ValueError('Reversed season dates')
        rule = tuple(row[k][:10] if k in SEASON_FIELDS else row[k] for k in RULE_FIELDS)
        by_address[address].add(rule_ids.setdefault(rule, len(rule_ids)))
    if row_count != expected['rows'] or len(by_address) != expected['addresses'] or not by_address:
        raise ValueError('Downloaded record or address count differs from publisher total')
    rules = sorted(rule_ids)
    remap = {old: rules.index(rule) for rule, old in rule_ids.items()}
    profiles = sorted({tuple(sorted(remap[r] for r in ids)) for ids in by_address.values()})
    profile_ids = {p:i for i,p in enumerate(profiles)}
    streets = defaultdict(lambda: defaultdict(list))
    summary = {cart:{'addresses': 0, 'multiple': 0, 'summer': Counter(), 'winter': Counter(),
                      'summer_intervals': Counter(), 'winter_intervals': Counter()} for cart in config['carts']}
    examples = {}
    for address, ids in sorted(by_address.items()):
        profile = tuple(sorted(remap[r] for r in ids))
        profile_id = profile_ids[profile]
        parts = address.split()
        split = 2 if parts[0].startswith('#') and len(parts) > 2 else 1
        number, street = ' '.join(parts[:split]), ' '.join(parts[split:])
        streets[street][profile_id].append(number)
        if address == config['example_address']:
            examples[address] = [rules[r] for r in profile]
        carts = defaultdict(list)
        for r in profile:
            carts[rules[r][0]].append(rules[r])
        for cart, matching in carts.items():
            stats = summary[cart]
            stats['addresses'] += 1
            if len(matching) > 1:
                stats['multiple'] += 1
                continue
            _, day_s, int_s, day_w, int_w, *_ = matching[0]
            for label, val in [('summer',day_s),('winter',day_w),('summer_intervals',int_s),('winter_intervals',int_w)]:
                stats[label][val or 'Unspecified'] += 1
    # Split civic numbers from their street once; the single download keeps every search local.
    index = {s:[[p,'|'.join(numbers)] for p,numbers in sorted(groups.items())] for s,groups in streets.items()}
    if any('|' in a for a in by_address):
        raise ValueError('Unexpected delimiter in city addresses')
    if not examples:
        raise ValueError('Configured example was not found in the new edition')
    return {'profiles':profiles, 'rules':rules, 'streets':index}, {'carts':summary, 'examples':examples,
            'date_ranges': sorted({tuple(r[5:]) for r in rules}), 'address_count':len(by_address), 'street_count':len(index)}


def refresh(root=ROOT, cached=None, force=False):
    config = json.loads((root/'config.json').read_text())
    folder = root/'snapshots'
    folder.mkdir(exist_ok=True)
    source = config['dataset']
    before = edition(source)
    status_file = folder/'status.json'
    previous = json.loads(status_file.read_text()) if status_file.exists() else {}
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    if before == previous.get('source') and not cached and not force:
        if hashlib.sha256((folder/'city.json.gz').read_bytes()).hexdigest() != previous['file_sha256']:
            raise ValueError('Saved index checksum mismatch')
        previous['checked_at'] = now
        with tempfile.NamedTemporaryFile('w',dir=folder,delete=False) as f:
            json.dump(previous,f,ensure_ascii=False,indent=2)
            f.write('\n')
        Path(f.name).replace(status_file)
        return
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        stage = Path(temporary)
        raw = Path(cached) if cached else stage/'source.csv'
        if cached is None:
            query = urlencode({'$select':','.join(FIELDS),'$limit':before['rows']+1})
            with get(f'https://data.calgary.ca/resource/{source}.csv?{query}') as response, raw.open('wb') as dest:
                shutil.copyfileobj(response, dest)
        with raw.open('rb') as f:
            zipped = f.read(2) == b'\x1f\x8b'
        opener = gzip.open if zipped else open
        with opener(raw,'rt',encoding='utf-8-sig',newline='') as f:
            index, summary = pack(csv.DictReader(f),before,config)
        if edition(source) != before:
            raise ValueError('The published source changed during retrieval. Retry the refresh.')
        encoded = json.dumps(index,separators=(',',':'),ensure_ascii=False).encode()
        compressed = gzip.compress(encoded,compresslevel=9,mtime=0)
        status = dict(source=before, checked_at=now, **summary, compressed_bytes=len(compressed),
                      uncompressed_bytes=len(encoded), file_sha256=hashlib.sha256(compressed).hexdigest())
        (stage/'city.json.gz').write_bytes(compressed)
        (stage/'status.json').write_text(json.dumps(status,indent=2,ensure_ascii=False)+'\n')
        (stage/'city.json.gz').replace(folder/'city.json.gz')
        (stage/'status.json').replace(status_file)
        print(f"Validated {before['rows']:,} rows; {summary['address_count']:,} service addresses; {len(compressed):,} packed bytes.")


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--csv',type=Path,help='Use a previously downloaded official CSV; verify against current city totals and edition.')
    p.add_argument('--force',action='store_true',help='Recapture the full source even when the edition is unchanged.')
    args=p.parse_args()
    refresh(cached=args.csv,force=args.force)
