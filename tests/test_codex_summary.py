import json
from datetime import datetime
from pathlib import Path
import tempfile
import unittest
from codex_summary import status, validate_summary, browser_posts, recovery, apply_summary
from scrape_utils import KST, SOURCES

class SummaryScheduleTests(unittest.TestCase):
    def check(self, data, now):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root/'archive/data').mkdir(parents=True)
            for d in data:
                (root/'archive/data'/ (d['date']+'.json')).write_text(json.dumps(d),encoding='utf-8')
            return status(root,now)

    def day(self, day, completed=None):
        d={'date':day, 'summary':{'issues':[{'title':'sample'}]}}
        d.update({k:{'complete':True,'posts':[{}]} for k,*_ in SOURCES})
        if completed: d['summary_meta']={'completed_on_kst':completed}
        return d

    def test_manual_completion_skips_scheduled_run_same_kst_day(self):
        result=self.check([self.day('2026-11-09','2026-11-10')],datetime(2026,11,10,21,tzinfo=KST))
        self.assertEqual(result['reason'],'already_completed_today')

    def test_next_day_selects_new_archive(self):
        result=self.check([self.day('2026-11-09','2026-11-10'),self.day('2026-11-10')],datetime(2026,11,11,21,tzinfo=KST))
        self.assertEqual(result,{'action':'summarize','date':'2026-11-10'})

    def test_no_new_archive_does_not_backfill_old_days(self):
        result=self.check([self.day('2026-11-08'),self.day('2026-11-09','2026-11-10')],datetime(2026,11,11,21,tzinfo=KST))
        self.assertEqual(result['action'],'skip')

    def test_three_complete_sources_are_enough(self):
        d=self.day('2026-11-10'); d['newduck']['complete']=False
        self.assertEqual(self.check([d],datetime(2026,11,11,21,tzinfo=KST))['action'],'summarize')
        d['dcinside']['posts']=[]
        self.assertEqual(self.check([d],datetime(2026,11,11,21,tzinfo=KST))['action'],'skip')

    def test_browser_capture_requires_boundaries_and_deduplicates(self):
        rows = [['2027-01-01', 9, 'new', 0, 1, 0],
                ['2026-12-31', 8, 'target', 4, 5, 6],
                ['2026-12-31', 8, 'target', 4, 5, 6],
                ['2026-12-30', 7, 'old', 0, 1, 0]]
        self.assertEqual(len(browser_posts(rows, '2026-12-31')), 1)
        with self.assertRaises(ValueError):
            browser_posts(rows[:-1], '2026-12-31')

    def test_recovery_excludes_unavailable_sources_until_restored(self):
        d = self.day('2026-12-31','2027-01-01')
        d['dcinside']['complete'] = False
        d['summary_sources'] = ['theqoo','newduck','instiz']
        now = datetime(2027,1,2,tzinfo=KST)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'archive/data/2026-12-31.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(d), encoding='utf-8')
            self.assertEqual(recovery(root, now)[0]['missing'], ['dcinside'])
            summary = dict(overall_mood='sample',issues=[
                dict(rank=i,title='test',summary='sample',keywords=['a'],
                     hot_level='normal',sources=['디시']) for i in range(1,4)])
            with self.assertRaisesRegex(ValueError, 'unavailable'):
                apply_summary(d['date'], summary, root, now)
            d['dcinside']['complete'] = True
            path.write_text(json.dumps(d), encoding='utf-8')
            self.assertEqual(recovery(root, now)[0]['restored'], ['dcinside'])

    def test_invalid_summary_rejected(self):
        with self.assertRaises(ValueError): validate_summary({'issues':[], 'overall_mood':'sample'})
