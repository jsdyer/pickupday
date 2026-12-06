"""Generate the search and cart summaries entirely from the saved edition."""
from datetime import date
from html import escape
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
import xml.etree.ElementTree as ET

from refresh import DAYS, ROOT
from search_metadata import add_search_metadata

DATASET = 'https://data.calgary.ca/Services-and-Amenities/Waste-and-Recycling-Collection-Schedule/jq4t-b745'
LICENCE = 'https://data.calgary.ca/d/Open-Data-Terms/u45n-7awa'
HOLIDAYS = 'https://www.calgary.ca/waste/residential/holiday-waste-cart-pickup-schedule.html'
CALENDAR = 'https://www.calgary.ca/waste/residential/garbage-schedule.html'
SITE = 'https://coolcode.ca/pickupday/'
NOTE = 'https://coolcode.ca/field-notes/calgary-cardboard-and-battery-recycling/'
SOURCE = f'Contains information licensed under the <a href="{LICENCE}">Open Government Licence – City of Calgary</a>. Source: <a href="{DATASET}">Calgary Waste and Recycling Collection Schedule</a>.'
FREQ = {'EVERY':'Weekly','EVEN':'Every two weeks, even cycle','ODD':'Every two weeks, odd cycle','Unspecified':'Not supplied'}


def mapping(carts,prefix):
    return '<nav class="guide-links" aria-label="Citywide cart summaries">'+''.join(
        f'<a href="{prefix}{escape(item["path"])}/">{escape(key)} cart · {escape(item["name"].lower())}</a>' for key,item in carts.items())+'</nav>'


def summary_text(status):
    s=status['source']
    return f'The {s["source_end"]} city edition contains schedules for {status["address_count"]:,} distinct service addresses. Compare the regular weekdays and collection frequencies for each cart.'


def write_page(stage,tool,path,title,description,body,root_prefix):
    at=stage/path
    at.mkdir(parents=True,exist_ok=True)
    page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)} · Pickup Day</title><meta name="description" content="{escape(description)}"><link rel="stylesheet" href="{root_prefix}style.css"></head>
<body><header class="top"><a href="https://coolcode.ca/">CoolCode.ca</a><a href="{root_prefix}">Pickup Day</a></header><main><div class="intro"><h1>{escape(title)}</h1></div>{body}</main><footer><p>{SOURCE}</p></footer></body></html>'''
    page=page.replace('</head>',f'<link rel="canonical" href="{SITE}{path}"></head>')
    page=page.replace('</head>',f'<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}"><meta property="og:url" content="{SITE}{path}"></head>')
    (at/'index.html').write_text(page)


def breakdown(stats,metric,keys,names):
    body=[]
    for key in keys:
        summer=stats['summer'+metric].get(key,0)
        winter=stats['winter'+metric].get(key,0)
        if summer or winter:
            body.append(f'<tr><th scope="row">{escape(names.get(key,key))}</th><td>{summer:,}</td><td>{winter:,}</td></tr>')
    return '<table><thead><tr><th scope="col">'+('Frequency' if metric else 'Weekday')+'</th><th scope="col">Summer addresses</th><th scope="col">Winter addresses</th></tr></thead><tbody>'+''.join(body)+'</tbody></table>'


def add_tool_navigation(site):
    """Include the shared finder on standalone pages that lack the hub header."""
    script = '<script defer src="/assets/tool-finder.js" referrerpolicy="no-referrer"></script>'
    shared = ("/assets/tool-metrics.js", "/assets/tool-layout.js", "/assets/page-views.js",
              "/assets/tool-finder.js", "data-no-coolcode-layout")
    for path in site.rglob("*.html"):
        html = path.read_text(encoding="utf-8")
        if any(marker in html for marker in shared):
            continue
        if re.search(r"""http-equiv\s*=\s*["']?refresh""", html, re.I):
            continue
        updated = re.sub(r"</head\s*>", script + "\n</head>", html, count=1, flags=re.I)
        if updated != html:
            path.write_text(updated, encoding="utf-8")


def build(root=ROOT):
    config=json.loads((root/'config.json').read_text())
    tool=json.loads((root/'tool.json').read_text())
    status=json.loads((root/'snapshots/status.json').read_text())
    index=(root/'snapshots/city.json.gz').read_bytes()
    if hashlib.sha256(index).hexdigest()!=status['file_sha256'] or status['address_count']!=status['source']['addresses']:
        raise ValueError('Published index and metadata disagree')
    destination=root/'dist'
    carts=config['carts']
    prefix='city-'+status['file_sha256'][:12]
    with tempfile.TemporaryDirectory(dir=root) as working:
        stage=Path(working)/'site'
        shutil.copytree(root/'web',stage)
        d=stage/'data';d.mkdir()
        (d/(prefix+'.json.gz')).write_bytes(index)
        (d/'city.json').write_bytes(gzip.decompress(index))
        shutil.copyfile(root/'snapshots/status.json',d/'status.json')
        settings={'carts':carts,'holidays':config['holiday_changes'],'index':prefix+'.json.gz','anchor':config['even_week_monday'],
                  'example':config['example_address'],'sampleRules':status['examples'][config['example_address']]}
        status_date=status['source']['source_end']
        section=(stage/'index.html').read_text()
        replacements={
            '{{DESCRIPTION}}':escape(tool['description']),'{{TOOL_ID}}':escape(tool['id']),'{{TITLE}}':escape(tool['title']),
            '{{SOURCE_URL}}':escape(tool['source']),'{{VISIT_COUNTER}}':'<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>',
            '{{COMMITMENTS}}':'<p data-coolcode-commitments><small>No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></small></p>',
            '{{ISSUE_LINK}}':'<a href="https://coolcode.ca/report/?tool=pickupday" referrerpolicy="no-referrer">Report an issue</a>',
            '<!-- coverage -->':summary_text(status),'<!-- cart-links -->':mapping(carts,'./results/'),
            '<!-- attribution -->':SOURCE+' Checked '+escape(status['checked_at'][:10])+'.',
            '<!-- settings -->':json.dumps(settings,ensure_ascii=True).replace('<','\\u003c'),
            '<!-- file-size -->':f"{status['compressed_bytes']/1024**2:.1f} MB compressed"
        }
        for old,new in replacements.items():
            if old not in section:raise ValueError(f'Missing {old}')
            section=section.replace(old,new)
        dataset={'@type':'Dataset','@id':SITE+'#city-dataset','name':'Calgary residential waste and recycling collection schedules',
                 'description':summary_text(status),'license':LICENCE,'creator':{'@type':'Organization','name':'The City of Calgary'},
                 'isBasedOn':DATASET,'dateModified':status_date,'url':SITE+'#sources'}
        (stage/'index.html').write_text(add_search_metadata(section,tool,category='UtilitiesApplication',datasets=[dataset]))
        halifax = json.loads(gzip.decompress((root/'snapshots/halifax.json.gz').read_bytes()))
        h = halifax['status']
        if len(halifax['zones']) != h['zone_count'] or halifax['calendar']['last'] != h['calendar_end']:
            raise ValueError('Halifax published area count or calendar coverage mismatch')
        dest = stage/'halifax'
        (dest/'areas.json').write_text(json.dumps(halifax,ensure_ascii=False,separators=(',',':')))
        (dest/'status.json').write_text(json.dumps(h,indent=2)+'\n')
        page=dest/'index.html';page.write_text(page.read_text().replace('<!-- hrm counts -->',f"HRM supplies {h['zone_count']} polygons. {h['scheduled_zones']} have a weekday and {h['zone_count']-h['scheduled_zones']} are marked no collection. Sources checked {h['checked_at'][:10]} UTC."))
        paths=['','results/','halifax/']
        write_page(stage,tool,'results/','Calgary cart collection schedules by colour',summary_text(status),
                   f'<p>{summary_text(status)}</p>{mapping(carts,"./")}<p><a href="../">Look up a Calgary address</a></p>','../')
        periods=' '.join(f'Summer {escape(ss)} to {escape(se)}. Winter {escape(ws)} to {escape(we)}.' for ss,se,ws,we in status['date_ranges'])
        for colour,item in carts.items():
            counts=status['carts'][colour]
            name=escape(item['name'].lower())
            title=f'Calgary {colour.lower()} cart {name} collection days'
            path='results/'+item['path']+'/'
            paths.append(path)
            winter=counts['winter_intervals']
            interval=', '.join(f'{value:,} {FREQ[k].lower()}' for k,value in sorted(winter.items()))
            description=f"The city lists {counts['addresses']:,} Calgary service addresses for {colour.lower()} carts. Compare summer and winter collection by weekday and frequency."
            body=f'''<p>{description} The source records were created through {escape(status_date)}.</p>
<p><a href="../../">Look up your cart days by service address</a></p><h2>Frequency by season</h2><p>Winter address counts: {interval}.</p>
{breakdown(counts,'_intervals',FREQ,FREQ)}<section><h2>Regular collection weekdays</h2>{breakdown(counts,'',DAYS+['Unspecified'],{})}</section>
<section><h2>What the counts include</h2><p>{periods} Each service address with one published schedule for this colour contributes once to each column.
{counts['multiple']:,} addresses have conflicting schedules for this cart and are excluded from the breakdowns. “Not supplied” means the city left that value blank.</p>
<p>Even and odd cycles use the city’s reference week of July 17, 2017. Two addresses on the same street can have different regular collection weeks. See the <a href="{HOLIDAYS}">city holiday schedule</a> for date changes and <a href="{CALENDAR}">Calgary’s address calendar</a> for reminders.</p></section>
<section><h2>Related lookups</h2>{mapping(carts,'../')}<p><a href="{NOTE}">Where Calgary cardboard and batteries go</a> · <a href="https://coolcode.ca/depotfinder/">Find a drop-off depot by material</a></p></section>'''
            write_page(stage,tool,path,title,description,body,'../../')
        ET.register_namespace('','http://www.sitemaps.org/schemas/sitemap/0.9')
        xml=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
        for path in paths:ET.SubElement(ET.SubElement(xml,'url'),'loc').text=SITE+path
        ET.ElementTree(xml).write(stage/'sitemap.xml',encoding='utf-8',xml_declaration=True)
        add_tool_navigation(stage)
        (stage/'.nojekyll').touch()
        if destination.exists():shutil.rmtree(destination)
        stage.rename(destination)
    print(f"Built {len(paths)} searchable pages and {status['address_count']:,} local address lookups.")


if __name__=='__main__': build()
