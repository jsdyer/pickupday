import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from build import build
from refresh import pack


class SnapshotTests(unittest.TestCase):
    def test_duplicate_records_conflicting_rules_and_unit_number(self):
        base=dict(address='#2 100 TEST RD NE',community='test',commodity='Blue',summer_start='2026-04-19',
                  summer_end='2026-10-31',winter_start='2026-11-01',winter_end='2027-04-17',
                  collection_day_summer='',clect_int_summer='EVERY',collection_day_winter='Friday',clect_int_winter='EVERY')
        config={'carts':{'Blue':{}},'example_address':base['address']}
        rows=[base,base,dict(base,collection_day_winter='Tuesday'),dict(base,address='88 BEYOND ST NW')]
        index,summary=pack(rows,{'rows':4,'addresses':2},config)
        self.assertIn('TEST RD NE',index['streets'])
        self.assertEqual(summary['carts']['Blue']['addresses'],2)
        self.assertEqual(summary['carts']['Blue']['multiple'],1)
        self.assertEqual(summary['carts']['Blue']['summer']['Unspecified'],1)
        self.assertRaises(ValueError,pack,rows,{'rows':4,'addresses':3},config)

    def test_public_pages_match_capture(self):
        build()
        status=json.loads((ROOT/'dist/data/status.json').read_text())
        manifest=json.loads((ROOT/'tool.json').read_text())
        sitemap={n.text for n in ET.parse(ROOT/'dist/sitemap.xml').iter() if n.tag.endswith('}loc')}
        for item in manifest['use_cases']:
            url='https://coolcode.ca/pickupday/'+item['path']
            self.assertIn(url,sitemap)
            page=(ROOT/'dist'/item['path']/'index.html').read_text()
            self.assertIn(f'rel="canonical" href="{url}"',page)
            self.assertIn('Two sides of a collection boundary' if item['path']=='halifax/' else 'Winter addresses',page)
        self.assertEqual(len(sitemap),len(manifest['use_cases'])+2)
        self.assertIn(f"{status['address_count']:,}",(ROOT/'dist/index.html').read_text())
        self.assertEqual(status['address_count'],status['source']['addresses'])
