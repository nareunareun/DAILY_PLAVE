import json
from pathlib import Path
import unittest

from collect_feed import add_calendar, community, members, youtube, CHANNEL


class ContentTest(unittest.TestCase):
    def test_rss_timezone_and_channel(self):
        xml = f"""<feed><entry><channelId>{CHANNEL}</channelId>
            <videoId>abcdefghijk</videoId><title>노아 💜</title>
            <link href="https://www.youtube.com/shorts/abcdefghijk"/>
            <published>2026-12-19T15:13:01Z</published></entry>
            <entry><channelId>other</channelId></entry></feed>"""
        item, = dict(youtube(xml)).values()
        self.assertEqual(item['date'], '2026-12-20')
        self.assertEqual(item['kind'], '숏폼')
        self.assertEqual(members(item['title']), ['노아'])

    def test_two_streams_not_collapsed_and_feedback_merged(self):
        day = '2026-12-11'
        rows = {}
        add_calendar(rows, [dict(title='WEVERSE LIVE ❤️🖤', date=day, type='LIVE',
                                 url='https://weverse.io/plave/live/'+str(i),time=t)
                            for i,t in enumerate(['17:17','17:33'])])
        post = dict(title='OnAir261211 위버스라이브 은호❤️하민🖤',link='https://www.instiz.net/1')
        community(rows,dict(date=day, instiz=dict(posts=[post])))
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r['discussion']==post['link'] for r in rows.values()))

    def test_photo_dedup(self):
        rows = {}
        community(rows,dict(date='2026-12-19',
                            theqoo=dict(posts=[dict(title='[📸]  🖤',link='https://theqoo.net/plave/1')]),
                            instiz=dict(posts=[dict(title='미디어[📸] 🖤',link='https://www.instiz.net/2')])))
        self.assertEqual(len(rows),1)

    def test_public_file(self):
        rows=json.loads(Path('feed.json').read_text(encoding='utf8'))
        self.assertTrue(rows)
        self.assertEqual(len(rows),len({r['id'] for r in rows}))
        for row in rows:
            self.assertTrue(row['url'].startswith('https://'))
            self.assertTrue(row['title'].strip())
            self.assertRegex(row['date'],r'^\d{4}-\d{2}-\d{2}$')
