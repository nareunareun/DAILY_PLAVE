import json
from datetime import datetime, timezone, timedelta
from html import escape

KST = timezone(timedelta(hours=9))

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def source_chips(sources):
    cls_map = {
        "디시":    "chip-dc",
        "더쿠":    "chip-theqoo",
        "뉴덕":    "chip-newduck",
        "인스티즈": "chip-instiz",
    }
    label_map = {
        "인스티즈": "인티",
    }
    chips = []
    for s in sources:
        cls   = cls_map.get(s, "chip-dc")
        label = escape(label_map.get(s, s))
        chips.append(f'<span class="source-chip {cls}">{label}</span>')
    return "".join(chips)

def render_post_table(posts, top=15):
    rows = ""
    for i, p in enumerate(posts[:top], 1):
        # 제목에 <, &, " 등이 흔해(커뮤니티 글) 이스케이프 없이는 마크업이 깨진다.
        link  = escape(p.get("link", "#"), quote=True)
        title = escape(p["title"])
        view  = f"{p['view_count']:,}"
        reply = str(p["reply_count"])
        rows += f"""
        <tr>
          <td class="rank">{i}</td>
          <td class="post-title"><a class="post-link" href="{link}" target="_blank" rel="noopener">{title}</a></td>
          <td class="stat">{view}</td>
          <td class="stat">{reply}</td>
        </tr>"""
    return rows

def generate_html(posts_data, summary, archive_dates=None, is_archive_page=False):
    now_kst = datetime.now(KST)
    date_raw = posts_data.get("date", now_kst.strftime("%Y-%m-%d"))
    try:
        date = datetime.strptime(date_raw, "%Y-%m-%d").strftime("%Y년 %m월 %d일")
    except ValueError:
        date = date_raw

    dc_info      = posts_data.get("dcinside", {})
    theqoo_info  = posts_data.get("theqoo",   {})
    newduck_info = posts_data.get("newduck",  {})
    instiz_info  = posts_data.get("instiz",   {})

    dc_total      = dc_info.get("total", 0)
    theqoo_total  = theqoo_info.get("total", 0)
    newduck_total = newduck_info.get("total", 0)
    instiz_total  = instiz_info.get("total", 0)

    dc_posts      = dc_info.get("posts", [])
    theqoo_posts  = theqoo_info.get("posts", [])
    newduck_posts = newduck_info.get("posts", [])
    instiz_posts  = instiz_info.get("posts", [])

    # 요약은 LLM 출력이라 키 누락·특수문자 가능성이 있어 방어적으로 다룬다.
    issues      = summary.get("issues") or []
    overall_mood = escape(summary.get("overall_mood", ""))

    issue_cards = ""
    for issue in issues:
        keywords_data = escape(",".join(issue.get("keywords", [])), quote=True)
        chips = source_chips(issue.get("sources", []))
        issue_cards += f"""
        <div class="issue-card" data-keywords="{keywords_data}">
          <div class="source-chips">{chips}</div>
          <h3 class="issue-title">{escape(issue.get('title', ''))}</h3>
          <p class="issue-summary">{escape(issue.get('summary', ''))}</p>
        </div>"""

    # 요약이 비었을 때(예: API 크레딧 소진으로 요약 생략) 빈 그리드 대신 안내를 보여준다.
    if not issue_cards:
        issue_cards = """
        <div class="issue-card">
          <p class="issue-summary">오늘은 AI 이슈 요약을 생성하지 못했습니다. 아래 커뮤니티별 인기글을 확인해 주세요.</p>
        </div>"""

    dc_rows      = render_post_table(dc_posts)
    theqoo_rows  = render_post_table(theqoo_posts)
    newduck_rows = render_post_table(newduck_posts)
    instiz_rows  = render_post_table(instiz_posts)

    archive_nav = ""
    if is_archive_page or archive_dates:
        if is_archive_page:
            today_val = "../index.html"
            date_prefix = ""
            today_selected = ""
        else:
            today_val = ""
            date_prefix = "archive/"
            today_selected = " selected"

        today_opt = f'      <option value="{today_val}"{today_selected}>LATEST</option>'
        date_opts = ""
        for d in (archive_dates or []):
            sel = " selected" if (is_archive_page and d == date_raw) else ""
            date_opts += f'\n      <option value="{date_prefix}{d}.html"{sel}>{d}</option>'

        archive_nav = f'''
  <div class="archive-nav">
    <select id="archive-sel">
{today_opt}{date_opts}
    </select>
  </div>'''

    # index는 루트, 아카이브는 하위폴더라 CSS 경로 접두사가 다르다.
    root = "../" if is_archive_page else ""
    html = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>DAILY PLAVE</title>
  <link rel="stylesheet" href="{root}daily.css?v=20270102-v201">
  <script defer src="{root}archive/dates.js"></script>
  <script defer src="{root}highlights.js"></script>
  <script defer src="{root}daily.js?v=20270102-v201"></script>
</head>
<body>
<div id="sky" aria-hidden="true"></div>
<main id="daily-source">
<div class="hero">
  <h1>DAILY PLAVE</h1>
  <div class="hero-badge">{date} · 디시인사이드 {dc_total}개 · 더쿠 {theqoo_total}개 · 뉴덕 {newduck_total}개 · 인스티즈 {instiz_total}개</div>
  <div class="mood-bar">
    <strong>DAILY RECAP · </strong>{overall_mood}
  </div>
{archive_nav}
</div>

<div class="container">

  <div class="section-title">이슈 요약</div>
  <div class="issues-grid">
    {issue_cards}
  </div>

  <div class="section-title">커뮤니티별 인기글 TOP 15</div>
  <div class="tables-grid">

    <div class="table-block">
      <div class="table-header dc">💙 디시인사이드</div>
      <table class="posts-table">
        <thead><tr>
          <th class="rank">#</th><th>제목</th><th class="stat">조회</th><th class="stat">댓글</th>
        </tr></thead>
        <tbody>{dc_rows}</tbody>
      </table>
    </div>

    <div class="table-block">
      <div class="table-header theqoo">💜 더쿠</div>
      <table class="posts-table">
        <thead><tr>
          <th class="rank">#</th><th>제목</th><th class="stat">조회</th><th class="stat">댓글</th>
        </tr></thead>
        <tbody>{theqoo_rows}</tbody>
      </table>
    </div>

    <div class="table-block">
      <div class="table-header newduck">🩷 뉴덕</div>
      <table class="posts-table">
        <thead><tr>
          <th class="rank">#</th><th>제목</th><th class="stat">조회</th><th class="stat">댓글</th>
        </tr></thead>
        <tbody>{newduck_rows}</tbody>
      </table>
    </div>

    <div class="table-block">
      <div class="table-header instiz">❤️ 인스티즈</div>
      <table class="posts-table">
        <thead><tr>
          <th class="rank">#</th><th>제목</th><th class="stat">조회</th><th class="stat">댓글</th>
        </tr></thead>
        <tbody>{instiz_rows}</tbody>
      </table>
    </div>

  </div>
</div>

</main>
<dialog id="pop"></dialog>
</body>
</html>"""

    return html

def save_html(html, path="index.html"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"HTML 페이지를 {path}에 저장했습니다.")

def save_dates_js(dates, path="archive/dates.js"):
    """전체 아카이브 날짜 목록. 모든 페이지의 드롭다운이 이 파일로 최신화된다."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("window.ARCHIVE_DATES = " + json.dumps(sorted(dates, reverse=True)) + ";\n")
    print(f"아카이브 날짜 목록을 {path}에 저장했습니다.")

if __name__ == "__main__":
    from site_paths import use_site
    use_site()
    import glob, os
    posts_data = load_json("posts.json")
    summary    = load_json("summary.json")
    archive_files = sorted(glob.glob("archive/????-??-??.html"), reverse=True)
    archive_dates = [os.path.basename(f)[:-5] for f in archive_files]
    html = generate_html(posts_data, summary, archive_dates=archive_dates)
    save_html(html)
    print("완료! index.html을 브라우저로 열어보세요.")
