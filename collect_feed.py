"""Build the public feed separately from daily recaps. No API keys required."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.parse import urlparse

KST = timezone(timedelta(hours=9))
CHANNEL = 'UCPZIPuQPrfrUG9Xe_okEmQA'
CALENDAR = 'https://plave.global/schedule'
MEMBERS = {'예준':'💙', '노아':'💜', '밤비':'💗🩷', '은호':'❤', '하민':'🖤'}
KINDS = {'LIVE':'라이브', 'CONTENT':'공식 콘텐츠', 'MEDIA':'외부 출연'}


def members(text):
    return [name for name, hearts in MEMBERS.items()
            if name in text or any(h in text for h in hearts)]


def read(path, default=None):
    return Path(path).read_text(encoding='utf8') if Path(path).exists() else default


def youtube(xml):
    for entry in ET.fromstring(xml).findall('{*}entry'):
        vid = entry.findtext('{*}videoId', '')
        if entry.findtext('{*}channelId') != CHANNEL or not re.fullmatch(r'[\w-]{11}', vid):
            continue
        title = entry.findtext('{*}title')
        link = entry.find('{*}link').get('href')
        dt = datetime.fromisoformat(entry.findtext('{*}published')).astimezone(KST)
        kind = ('숏폼' if '/shorts/' in link or '#shorts' in title.lower() else
                '라이브' if re.search(r'live full ver', title, re.I) else '공식 콘텐츠')
        yield vid, dict(title=title, kind=kind, date=str(dt.date()), time=dt.strftime('%H:%M'))


def video_row(vid, data):
    title = data['title']
    names = members(title)
    if vid == 'w-NFZ3Mu7rE':
        names = ['하민']
    if not names and ('[KEEP IT MANIC]' in title or '6세대 MC 선발전 후보' in title):
        names = list(MEMBERS)
    short = data['kind'] == '숏폼'
    return dict(data, id='yt-'+vid, members=names, source='YouTube',
                title=re.split(r'\s*[\|｜]?\s*#(?:PLAVE|플레이브)\b',title,flags=re.I)[0].removeprefix('(SUB) '),
                url='https://www.youtube.com/'+('shorts/' if short else 'watch?v=')+vid)


def add_calendar(rows, events):
    for e in events:
        day, title, url = e['date'], e['title'], e['url']
        kind = KINDS.get(e['type'], '공지')
        match = re.search(r'(?:youtu\.be/|youtube\.com/(?:watch\?v=|live/|shorts/))([\w-]{11})',url)
        key = 'yt-'+match[1] if match else 'cal-'+day+'-'+e['time']+'-'+title
        if title.startswith('WEVERSE LIVE'):
            base = 'we-'+day+'-'.join(members(title))
            key = base if base not in rows else base+'-'+e['time']
        if key in rows and rows[key]['source']=='YouTube':
            continue
        if title.startswith('PLAVE LIVE'):
            replay = next((r for r in rows.values() if r['source']=='YouTube' and
                           r['kind']=='라이브' and r['date']==day), None)
            if replay:
                replay.update(time=e['time'], members=members(title) or replay['members'])
                continue
        if not url.startswith('https://'):
            url = CALENDAR
        rows[key] = dict(id=key, date=day, time=e['time'], title=title, kind=kind,
                         members=members(title), url=url,
                         source='Weverse' if urlparse(url).hostname=='weverse.io' else '공식 일정')


def same_share(a, b):
    def clean(title):
        return re.sub(r'\s+|PLAVE x RIIZE|[.⋯…]+$', '', title.strip()).casefold()
    x,y = sorted((clean(a), clean(b)), key=len)
    return x == y or (len(x)>=14 and y.startswith(x))


def community(rows, data):
    day = data['date']
    for p in data.get('instiz',{}).get('posts',[]):
        title = p['title']
        if not re.search(r'^OnAir\d{6}.*(?:위버|놔버라)',title) or not members(title):
            continue
        names = members(title)
        current = [r for r in rows.values() if r['date']==day and r['kind']=='라이브'
                   and r['members']==names and 'WEVERSE' in r['title']]
        if current:
            for r in current:
                r['discussion'] = p['link']
        else:
            key = 'we-'+day+'-'.join(names)
            rows[key] = dict(id=key, date=day, title='WEVERSE LIVE', members=names,
                             source='인스티즈', url=p['link'], kind='라이브')
    sources = {'theqoo':'더쿠', 'newduck':'뉴덕', 'instiz':'인스티즈', 'dcinside':'디시'}
    posts = ((src, post) for src in sources for post in data.get(src, {}).get('posts', []))
    for src, p in posts:
        title = ' '.join(p['title'].replace(chr(8206),'').split())
        title = title.removeprefix('미디어').removeprefix('정보/소식').removeprefix('📺 ').strip()
        if title.startswith(('[📸]', '📸')) or 'Official Photo' in title:
            kind = '사진'
        elif title.startswith(('[공지]', '[📢]', '[안내]', 'ASTERUM 433-10 ')) and '후기' not in title:
            kind = '공지'
        elif re.match(r'^\[?(?:위버스|공트|인스타|인스스|멤버 트위터)\]?\s*[:|💙💜💗🩷❤🖤]', title):
            kind = '멤버 소식'
        elif re.search(r'공식\s*(?:인스타|트위터|X\b)|공스타|공인별|믐무툰|아스테룸.{0,10}인스타|plave_official|mmmm_official_mmmm|asterum(?:433_10|_official)',title,re.I) and not re.search(r'[?？]|후기|팬아트|팬메이드',title):
            kind = '소식'
        elif title.startswith(('[MMA','[4K Drone','[이벤트]')) and '플레이브' in title:
            kind = '외부 출연'
        else:
            continue
        key = src+'-'+re.sub(r'[?&]page=\d+', '', p['link']).split('/')[-1]
        if src == 'newduck':
            key = 'nd-'+key.split('-',1)[1]
        if any(r['date']==day and r['kind']==kind and r['source']!=sources[src]
               and same_share(r['title'],title) for r in rows.values()):
            continue
        rows[key] = dict(id=key,date=day,title=title,kind=kind,members=members(title),
                         source=sources[src],url=p['link'])
    for r in list(rows.values()):
        if r['date']!=day or r['kind']!='라이브':
            continue
        if r.get('note'):
            del r['note']
        for issue in (data.get('summary') or {}).get('issues', []):
            text = issue['title']
            if 'WEVERSE' in r['title']:
                ok = any(n in text for n in r['members']) and re.search('위버|라이브',text)
            else:
                ok = re.search('폭포 라이브|MC 토론',text) or ('라이브' in text and '위버' not in issue['summary'])
            if ok:
                r['note'] = issue['summary']
                break


def retain_calendar(rows, old):
    """Keep absent events on partial reads, but replace changed times for the same title."""
    current = {(r['date'], r['title']) for r in rows.values()
               if r['source'] in ('공식 일정', 'Weverse')}
    for r in old:
        if r['source'] in ('공식 일정', 'Weverse') and (r['date'], r['title']) not in current:
            rows.setdefault(r['id'], r)


def build():
    old = json.loads(read('feed.json','[]'))
    today = datetime.now(KST).date()
    # Keep older releases for date search and local bookmarks. Refresh current calendar.
    events = [] if os.getenv('SCHEDULE_FAILED') == 'true' else json.loads(read('schedule.json','[]'))
    months = {e['date'][:7] for e in events}
    cutoff = str(today-timedelta(days=32))
    rows = {r['id']:r for r in old if r['source']=='YouTube' or
            (r['date'][:7] not in months and r['source'] in ('Weverse','공식 일정')) or
            r['date']<cutoff}
    for notice in json.loads(read(Path(__file__).resolve().with_name('deadlines.json'),'[]')):
        rows[notice['id']] = notice
    failed = False
    try:
        import requests
        response = requests.get('https://www.youtube.com/feeds/videos.xml?channel_id='+CHANNEL,timeout=20)
        response.raise_for_status()
        videos = dict(youtube(response.content))
        if not videos:
            raise ValueError('Empty YouTube feed')
        for vid,data in videos.items():
            rows['yt-'+vid] = video_row(vid,data)
    except Exception as exc:
        failed = True
        print('YouTube feed unavailable:', type(exc).__name__, file=sys.stderr)
    add_calendar(rows,events)
    retain_calendar(rows,old)
    for key, r in list(rows.items()):
        if r['title'].startswith('PLAVE LIVE') and r['source']=='공식 일정' and any(
                v['date']==r['date'] and v['source']=='YouTube' and v['kind']=='라이브'
                for v in rows.values()):
            del rows[key]
    for path in sorted(Path('archive/data').glob('????-??-??.json')):
        if cutoff <= path.stem < str(today):
            community(rows,json.loads(read(path)))
    for item in old:
        if item.get('discussion') and item['source'] in ('Instagram','X'):
            rows.setdefault(item['id'], item.copy())
    from social_links import enrich
    enrich(rows, old, today)
    result = sorted(rows.values(),key=lambda r:(r['date'],r.get('time',''),r['id']),reverse=True)
    Path('feed.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(len(result),'entries')
    return int(failed)


if __name__=='__main__':
    from site_paths import use_site
    use_site()
    sys.exit(build())
