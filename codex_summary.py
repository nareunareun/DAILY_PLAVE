"""Validate and publish a subscription-authored summary without model API calls."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from scrape_utils import KST, SOURCES
from generate_html import generate_html
from scoring import rank_posts


def ready_sources(data):
    return {k for k, *_ in SOURCES if data.get(k, {}).get('complete') and data[k].get('posts')}


def browser_posts(rows, day):
    """Public gallery rows [date, number, title, replies, views, recommendations].

    Include a dated row on each side of the requested day. Ignore notices
    before export. Never import arbitrary URLs from a browser capture.
    """
    if (not rows or not rows[0][0] > day > rows[-1][0]
            or any(a[0] < b[0] for a,b in zip(rows, rows[1:]))):
        raise ValueError('Missing date boundaries')
    posts = {}
    for date, number, title, replies, views, recs in rows:
        if datetime.strptime(date, '%Y-%m-%d').date().isoformat() != date:
            raise ValueError('Invalid date')
        if date != day:
            continue
        if (not isinstance(title, str) or not title.strip() or not number
                or any(type(n) is not int or n < 0 for n in (number, replies, views, recs))):
            raise ValueError('Invalid gallery row')
        posts.setdefault(number, dict(title=title.strip(), reply_count=replies,
            view_count=views, recommend_count=recs,
            link=f'https://gall.dcinside.com/mgallery/board/view/?id=plave&no={number}'))
    if not posts:
        raise ValueError('No gallery posts for requested date')
    return rank_posts(list(posts.values()), 'dcinside')


def recovery(root=Path('.'), now=None, start="2026-12-30"):
    """Only track missing sources for the approved recovery period."""
    today = (now or datetime.now(KST)).date().isoformat()
    result = []
    for path in sorted((root / 'archive/data').glob('????-??-??.json'), reverse=True):
        if not start <= path.stem < today:
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        ready = ready_sources(data)
        missing = [k for k, *_ in SOURCES if k not in ready]
        restored = sorted(ready - set(data.get('summary_sources', []))) if data.get('summary_meta') else []
        if missing or restored or not data.get('summary', {}).get('issues'):
            result.append(dict(date=path.stem, missing=missing, restored=restored))
    return result


def validate_summary(summary):
    issues = summary.get('issues')
    if not isinstance(issues, list) or not 3 <= len(issues) <= 6:
        raise ValueError('Expected 3 to 6 issues')
    if not isinstance(summary.get('overall_mood'), str) or not summary['overall_mood'].strip():
        raise ValueError('Missing overall_mood')
    labels = {s[2] for s in SOURCES}
    for rank, issue in enumerate(issues, 1):
        if issue.get('rank') != rank:
            raise ValueError('Issue ranks must be sequential')
        for key in ('title', 'summary'):
            if not isinstance(issue.get(key), str) or not issue[key].strip():
                raise ValueError('Missing ' + key)
        if issue.get('hot_level') not in ('hot', 'warm', 'normal'):
            raise ValueError('Invalid hot_level')
        if not isinstance(issue.get('keywords'), list) or not issue['keywords'] or not all(isinstance(x,str) and x for x in issue['keywords']):
            raise ValueError('Invalid keywords')
        if not isinstance(issue.get('sources'), list) or not issue['sources'] or not set(issue['sources']) <= labels:
            raise ValueError('Invalid sources')


def status(root=Path('.'), now=None):
    now = now or datetime.now(KST)
    today = now.date().isoformat()
    candidates = []
    for path in sorted((root / 'archive/data').glob('????-??-??.json'), reverse=True):
        data = json.loads(path.read_text(encoding='utf-8'))
        meta = data.get('summary_meta', {})
        if meta.get('completed_on_kst') == today and data.get('summary', {}).get('issues'):
            return {'action': 'skip', 'reason': 'already_completed_today', 'date': data['date']}
        if data['date'] < today:
            candidates.append(data)
    if candidates:
        latest = candidates[0]
        if not latest.get('summary_meta') and len(ready_sources(latest)) >= 3:
            return {'action': 'summarize', 'date': latest['date']}
    return {'action': 'skip', 'reason': 'no_complete_unprocessed_archive'}


def apply_summary(day, summary, root=Path('.'), now=None, dc_rows=None):
    validate_summary(summary)
    now = now or datetime.now(KST)
    path = root / 'archive/data' / (day + '.json')
    data = json.loads(path.read_text(encoding='utf-8'))
    if data['date'] != day:
        raise ValueError('Archive date mismatch')
    if day >= now.date().isoformat():
        raise ValueError('Only past dates may be summarized')
    if dc_rows is not None:
        if 'dcinside' in ready_sources(data):
            raise ValueError('Gallery already complete')
        posts = browser_posts(dc_rows, day)
        data['dcinside'] = dict(posts=posts, total=len(posts), complete=True)
        data['dcinside']['recovered_at'] = now.isoformat()
    ready = ready_sources(data)
    labels = {label for k, _, label, _ in SOURCES if k in ready}
    if len(ready) < 3 or any(set(issue['sources']) - labels for issue in summary['issues']):
        raise ValueError('Insufficient or unavailable summary sources')
    data['summary'] = summary
    data['summary_sources'] = sorted(ready)
    data['summary_meta'] = {'provider': 'codex_subscription', 'completed_on_kst': now.date().isoformat(),
                            'generated_at': now.isoformat(), 'basis': 'post_titles_and_engagement'}
    dates = sorted((p.stem for p in (root / 'archive').glob('????-??-??.html')), reverse=True)
    archive_html = generate_html(data, summary, archive_dates=dates, is_archive_page=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8', newline='')
    (root / 'archive' / (day + '.html')).write_text(archive_html, encoding='utf-8', newline='')
    if day == dates[0]:
        (root / 'index.html').write_text(generate_html(data, summary, archive_dates=dates[1:]), encoding='utf-8', newline='')
    from archive_health import LocalSnapshot, validate_snapshot
    validate_snapshot(LocalSnapshot(root), day)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('status', 'apply', 'recovery', 'history'))
    parser.add_argument('--dc-file', type=Path, help='Public gallery JSON rows including adjacent dates')
    parser.add_argument('--date')
    parser.add_argument('--summary-file')
    args = parser.parse_args()
    if args.action == 'history':
        print(json.dumps(recovery(start='0001-01-01'), ensure_ascii=False))
    elif args.action == 'recovery':
        print(json.dumps(recovery(), ensure_ascii=False))
    elif args.action == 'status':
        print(json.dumps(status(), ensure_ascii=False))
    else:
        if not args.date or not args.summary_file:
            parser.error('apply requires --date and --summary-file')
        rows = json.loads(args.dc_file.read_text(encoding='utf-8-sig')) if args.dc_file else None
        apply_summary(args.date, json.loads(Path(args.summary_file).read_text(encoding='utf-8-sig')), dc_rows=rows)
        print('Summary and pages validated:', args.date)

if __name__ == '__main__':
    from site_paths import use_site
    use_site()
    main()
