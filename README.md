# DAILY PLAVE

[오늘의 소식](https://nareunareun.github.io/DAILY_PLAVE/) · [날짜별 보관 자료](https://github.com/nareunareun/DAILY_PLAVE/tree/gh-pages/archive) · [실행 기록](https://github.com/nareunareun/DAILY_PLAVE/actions)

플레이브의 하루를 요약하고 공식 일정과 콘텐츠, 커뮤니티 인기글을 날짜별로 모아 보는 정적 사이트입니다.

## 2.0 저장소 구성

| 브랜치 | 로컬 경로 | 역할 |
|---|---|---|
| main | 프로젝트 루트 | 수집기, 화면 소스, 자동 실행 설정, 테스트 |
| gh-pages | site/ | 공개 페이지, 날짜별 데이터, 피드와 배포된 화면 파일 |

## 로컬에서 확인하기

저장소를 복제한 후 프로젝트 루트에서 실행합니다. Python 3.11을 기준으로 합니다.

~~~sh
git worktree add -b gh-pages site origin/gh-pages
python -m pip install -r requirements-test.txt
python -m unittest discover -s tests
python -m http.server 8000 --bind 127.0.0.1 --directory site
~~~

기존 작업 폴더에서는 두 브랜치를 각각 확인합니다. 변경 사항이 없는 경우에만 아래 순서로 동기화합니다.

~~~sh
git pull --ff-only origin main
git -C site pull --ff-only origin gh-pages
~~~

## 수집과 게시

일일 수집과 콘텐츠 피드는 main의 워크플로에서 실행하고 결과만 gh-pages에 게시합니다. 공식 일정 수집에는 Node.js 22와 Playwright가 필요합니다. 구독 요약 작업은 별도 실행 환경에서 진행합니다.

루트에서 python codex_summary.py status 로 상태를 조회합니다. 게시 전 python archive_health.py candidate --date YYYY-MM-DD 로 해당 날짜를 검증합니다. 게시 후 같은 날짜에 remote 검사를 실행합니다.

화면 소스 변경은 main에 기록합니다. python sync_assets.py 로 공개용 파일만 site에 복사하고 변경 내역을 검토한 후 site에서 별도로 커밋합니다. 캐시 버전을 바꿀 때는 생성기와 기존 HTML의 참조를 함께 확인합니다. 원자료가 없는 초기 HTML은 보존합니다.
