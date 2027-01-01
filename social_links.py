"""Resolve unambiguous public embeds. Never request SNS pages or follow redirects."""
import re
import time
from datetime import timedelta
from urllib.parse import urlsplit

# Scope extraction to the author's post, excluding comments, headers and related posts.
BODIES = {
    'theqoo.net': '.xe_content',
    'newduck.net': '.xe_content, .rhymix_content',
    'www.instiz.net': '#memo_content, .memo_content',
    'gall.dcinside.com': '.write_div',
}
IG = ('plave_official', 'asterum433_10', 'asterum_official', 'mmmm_official_mmmm')
X = ('plave_official', 'withmbc', 'mbckpop', 'kbsworldtv', 'sbsnow', 'mnetmcountdown')


def original(html, host):
    from bs4 import BeautifulSoup
    body = BeautifulSoup(html, 'html.parser').select_one(BODIES[host])
    if not body:
        return None
    found = set()
    for tag in body.select('a[href], [data-instgrm-permalink], iframe[src]'):
        raw = tag.get('data-instgrm-permalink') or tag.get('href') or tag.get('src')
        u = urlsplit(raw)
        if u.scheme != 'https':
            continue
        if u.hostname in ('twitter.com', 'www.twitter.com', 'x.com', 'www.x.com'):
            m = re.fullmatch(r'/(\w+)/status/(\d{10,22})/?(?:photo/\d+)?', u.path)
            if m and m[1].lower() in X:
                found.add(('X', f'https://x.com/{m[1]}/status/{m[2]}'))
        if u.hostname in ('instagram.com', 'www.instagram.com'):
            m = re.fullmatch(r'/(?:([\w.]+)/)?(p|reel)/([\w-]{5,30})(?:/embed(?:/captioned)?)?/?', u.path)
            if not m:
                continue
            # Short permalinks alone do not prove account ownership.
            owner = m[1] or tag.get('data-instgrm-captioned-by','')
            if not owner:
                embed = tag.find_parent('blockquote') or tag
                names = re.findall(r'@([\w.]+)',embed.get_text(' ', strip=True))
                owner = names[0] if len(set(names)) == 1 else ''
            if owner.lower() in IG:
                found.add(('Instagram', f'https://www.instagram.com/{m[2]}/{m[3]}/'))
    return next(iter(found)) if len(found) == 1 else None


def enrich(rows, old, today):
    import requests
    previous = {r['id']:r for r in old if r.get('discussion') and r['source'] in ('Instagram','X')}
    cutoff = str(today - timedelta(days=3))
    checked = {r['id']:r['checked'] for r in old if r.get('checked')}
    attempts = 0
    blocked = set()
    seen = set()
    queue = sorted(rows.items(), key=lambda item:item[1]['date'], reverse=True)
    queue.sort(key=lambda item:checked.get(item[0], ''))
    for key, row in queue:
        if key in checked and row['date'] >= cutoff:
            row['checked'] = checked[key]
        old_row = previous.get(key)
        if old_row and old_row['discussion'] == row['url']:
            row.update(source=old_row['source'], url=old_row['url'], discussion=row['url'])
        elif row['source'] not in ('X','Instagram') and cutoff <= row['date'] < str(today) and attempts < 12:
            u = urlsplit(row['url'])
            if (u.scheme != 'https' or u.netloc not in BODIES or u.netloc in blocked
                    or row['kind'] not in ('사진','공지','멤버 소식','소식','외부 출연')):
                continue
            attempts += 1
            row['checked'] = str(today)
            try:
                if attempts > 1:
                    time.sleep(1)
                response = requests.get(row['url'], timeout=6, allow_redirects=False)
                if response.status_code != 200:
                    blocked.add(u.netloc)
                    continue
                result = original(response.content, u.netloc)
                if result:
                    row.pop('checked',None)
                    row.update(source=result[0], url=result[1], discussion=row['url'])
            except (requests.RequestException, ValueError):
                blocked.add(u.netloc)
        if row['source'] in ('X','Instagram'):
            identity = (row['date'], row['url'].split('/status/')[-1])
            if identity in seen:
                del rows[key]
            seen.add(identity)
    print(f'Community link checks: {attempts}, unavailable sites: {len(blocked)}')
