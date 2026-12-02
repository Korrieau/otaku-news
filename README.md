# 오타쿠news

서브컬쳐(게임·애니·버튜버·행사) 소식을 자동으로 모아 한국어로 요약해 주는 아이폰용 앱(PWA).

- 앱 주소: https://korrieau.github.io/otaku-news/
- 자동 수집: 매일 08·11·14·17·20·23시 (한국 시간)
- 출처 목록: `collector/sources.py`

## 처음 한 번 설정

1. **저장소를 공개로 전환**: Settings → General → 맨 아래 Danger Zone → Change visibility → Public
   (무료 GitHub Pages는 공개 저장소에서만 동작합니다. API 키 같은 비밀값은 공개되지 않습니다.)
2. **Pages 켜기**: Settings → Pages → Source를 **GitHub Actions**로 선택
3. (선택) **Claude API 키**: 넣지 않으면 무료 기계번역 + 규칙 분류로 동작합니다.
   넣으면 Claude Haiku가 선별·번역·요약합니다. Settings → Secrets → Actions → `ANTHROPIC_API_KEY`
4. **첫 수집 실행**: Actions 탭 → collect → Run workflow
5. **아이폰 설치**: 사파리로 앱 주소 열기 → 공유 버튼 → 홈 화면에 추가
6. **GitHub 토큰 만들기**(지금 수집 버튼·알림 설정용):
   GitHub → Settings → Developer settings → Fine-grained tokens → Generate new token
   - Repository access: Only select repositories → otaku-news
   - Permissions → Actions: Read and write
   - 만든 토큰을 앱 설정 → GitHub 토큰 칸에 붙여넣기
7. **알림 연결**: 앱 설정 → 알림 연결 순서대로 (알림 키는 `VAPID_PRIVATE_KEY` 이름으로 등록)

## 구조

| 경로 | 역할 |
|---|---|
| `collector/collect.py` | 뉴스 수집 → Claude Haiku로 선별·번역·요약 → `docs/data/feed.json` 작성 → 알림 발송 |
| `collector/sources.py` | 출처 목록 (매체 RSS, 파미통, TapTap 순위, 유튜브 공식 채널) |
| `docs/` | 앱 화면 (GitHub Pages로 배포) |
| `.github/workflows/collect.yml` | 정기 수집 + 배포 |
| `.github/workflows/settings.yml` | 앱에서 보낸 알림 설정 저장 |
