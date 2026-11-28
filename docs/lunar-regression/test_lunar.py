"""Regression and independent reference checks; requires PHP CLI, not WordPress."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import unittest
from datetime import datetime

ROOT=Path(__file__).resolve().parents[2]
PHP=os.environ.get('PHP_BIN') or shutil.which('php') or r'C:\Program Files (x86)\Local\resources\extraResources\lightning-services\php-8.2.23+0\bin\win64\php.exe'

def calculate(requests):
    result=subprocess.run([PHP,str(Path(__file__).with_name('calculator.php'))],input=json.dumps(requests),text=True,capture_output=True,check=True)
    return json.loads(result.stdout)

class LunarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.reference=json.loads((Path(__file__).with_name('reference.json')).read_text())

    def test_illumination_against_jpl(self):
        rows=self.reference['phase']
        actual=calculate([{'mode':'phase','at':r['at']} for r in rows])
        errors=[abs(a['illumination']-r['illumination']) for a,r in zip(actual,rows)]
        # Public output rounds to whole percent; includes the 0.5 rounding allowance.
        self.assertLess(max(errors),0.55)

    def test_rise_set_against_jpl(self):
        rows=self.reference['events']
        actual=calculate([dict(mode='rise',**{k:v for k,v in row.items() if k!='events'}) for row in rows])
        for a,row in zip(actual,rows):
            for event in ('rise','set'):
                expected=row['events'][event]
                if expected is None:
                    self.assertEqual(a[event],'No moonrise' if event=='rise' else 'No moonset')
                else:
                    got=datetime.fromisoformat(a[event]);want=datetime.fromisoformat(expected)
                    self.assertEqual(got.date().isoformat(),row['date'])
                    self.assertLess(abs((got-want).total_seconds()),60,(row['date'],row['tz'],event))

    def test_quarter_labels_are_reachable_on_both_sides(self):
        fractions=[0,.02,.1,.219,.22,.24,.25,.279,.28,.46,.47,.5,.529,.53,.71,.72,.749,.75,.779,.78,.96,.97,.999]
        actual=calculate([{'mode':'name','phase':f} for f in fractions])
        expected=['New Moon','New Moon','Waxing Crescent','Waxing Crescent','First Quarter','First Quarter','First Quarter','First Quarter','Waxing Gibbous','Waxing Gibbous','Full Moon','Full Moon','Full Moon','Waning Gibbous','Waning Gibbous','Last Quarter','Last Quarter','Last Quarter','Last Quarter','Waning Crescent','Waning Crescent','New Moon','New Moon']
        self.assertEqual(actual,expected)

    def test_same_instant_is_independent_of_display_timezone(self):
        actual=calculate([{'mode':'phase','at':t} for t in ['2026-11-21T20:00:00+00:00','2026-11-21T14:00:00-06:00','2026-11-22T09:00:00+13:00']])
        self.assertEqual(actual[0],actual[1]);self.assertEqual(actual[1],actual[2])

    def test_phase_changes_during_the_day(self):
        a,b=calculate([{'mode':'phase','at':'2026-11-21T00:00:00-06:00'},{'mode':'phase','at':'2026-11-21T23:00:00-06:00'}])
        self.assertGreater(b['illumination'],a['illumination'])

    def test_reference_time_uses_local_date_and_utc_bucket(self):
        requests=[{'mode':'reference','date':'2026-11-21','tz':'America/Chicago','now':'2026-11-22T02:07:00Z'},
                  {'mode':'reference','date':'2026-11-22','tz':'America/Chicago','now':'2026-11-22T02:07:00Z'},
                  {'mode':'reference','date':'2026-11-22','tz':'Asia/Kathmandu','now':'2026-11-21T18:17:00Z'}]
        self.assertEqual(calculate(requests),['2026-11-21T20:00:00-06:00','2026-11-22T12:00:00-06:00','2026-11-22T00:00:00+05:45'])

    def test_historical_noon_is_stable_and_labels_do_not_leak_through_cache(self):
        a,b=calculate([{'mode':'data','date':'2025-11-21','label':'First site'},{'mode':'data','date':'2025-11-21','label':'Second site'}])
        self.assertEqual(a['location_label'],'First site');self.assertEqual(b['location_label'],'Second site')
        self.assertEqual(a['calculated_at'],'2025-11-21T12:00:00-06:00')
        self.assertEqual(a['calculation_model'],'meeus-local-1')
        self.assertTrue(all(ttl==43200 for ttl in b['_ttls']))
        self.assertIn('Phase and illumination as of',a['credit'])

    def test_current_snapshot_has_short_cache(self):
        from zoneinfo import ZoneInfo
        date=datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
        result=calculate([{'mode':'data','date':date,'label':'Elgin'}])[0]
        self.assertEqual(datetime.fromisoformat(result['calculated_at']).date().isoformat(),date)
        self.assertTrue(all(0<ttl<=900 for ttl in result['_ttls']))

    def test_package_headers_and_assets(self):
        plugin=ROOT
        source=(plugin/'celestial-lunar-phase.php').read_text(encoding='utf-8')
        self.assertIn('Version: 2.3.1',source);self.assertIn("const VERSION          = '2.3.1'",source)
        self.assertNotIn('Tested up to:',source);self.assertNotIn('error_log(',source)
        self.assertEqual(len(list((plugin/'assets/images/phases').glob('*.jpg'))),8)
        self.assertTrue((plugin/'includes/LICENSE-MIT-meeus.txt').exists())

if __name__=='__main__':unittest.main()
