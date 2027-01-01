from datetime import date, datetime
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import scraper_instiz
import scraper_dcinside
import scraper_theqoo
from scoring import unique_posts
from collect_feed import retain_calendar
from social_links import enrich
from codex_summary import recovery


class ReleaseTests(unittest.TestCase):
    def test_stop_before_older_boundary_is_incomplete(self):
        for source in (scraper_instiz, scraper_theqoo, scraper_dcinside):
            with self.subTest(source=source.__name__), patch.object(source, 'fetch_page', return_value=''), patch.object(source, 'parse_posts') as parser:
                for older in (False, True):
                    parser.return_value = ([{}], older, 1, 1) if source == scraper_instiz else ([{}], older, 1)
                    result = source.collect_posts('2026-12-31', max_pages=1)
                    self.assertEqual(result[2], older)

    def test_repeated_instiz_page_is_incomplete(self):
        with patch.object(scraper_instiz, 'fetch_page', return_value=''), patch.object(scraper_instiz, 'parse_posts', side_effect=[([{}],False,1,1),([],False,0,1)]), patch('time.sleep'):
            self.assertFalse(scraper_instiz.collect_posts('2026-12-31', max_pages=3)[2])

    def test_retry_preserves_distinct_articles(self):
        old = [{'link': 'https://example.org/view?id=1&page=2', 'reply_count': 1},
               {'link': 'https://example.org/view?id=2'}]
        retry = [{'link': 'https://example.org/view?page=3&id=1', 'reply_count': 2}]
        self.assertEqual(unique_posts(old+retry), [retry[0],old[1]])

    def test_calendar_partial_read_and_time_change(self):
        event = dict(date='2027-01-01', title='Live', source='공식 일정')
        old = [dict(event,id='a',time='05:00'),dict(event,id='b',date='2027-01-02')]
        rows = {'c':dict(event,id='c',time='20:00')}
        retain_calendar(rows,old)
        self.assertEqual(set(rows),{'b','c'})

    def test_older_unchecked_social_candidate_gets_a_turn(self):
        rows = {str(i):dict(id=str(i), source='더쿠', url='https://theqoo.net/plave/'+str(i),
                            date='2027-01-01',kind='사진') for i in range(13)}
        with patch('requests.get') as get, patch('time.sleep'):
            get.return_value.status_code = 200
            get.return_value.content = b'<html></html>'
            enrich(rows,[],date(2027,1,2))
            self.assertEqual(get.call_count,12)
            enrich(rows,list(rows.values()),date(2027,1,2))
            self.assertEqual(get.call_args_list[12].args[0],rows['12']['url'])

    def test_historical_audit_separate_from_daily_retries(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            path=root/'archive/data/2026-08-14.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'summary':{'issues':[{}]}}),encoding='utf8')
            now=datetime(2027,1,1)
            self.assertEqual(recovery(root,now),[])
            self.assertEqual(len(recovery(root,now,start='2026-08-01')[0]['missing']),4)
