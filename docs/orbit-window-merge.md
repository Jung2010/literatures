# Full Orbit 창구(12-15 01:00 KST) 병합 리허설 — B42, 12-13 03:5x KST 실측

검증 대상: `simsue-labs/orbit-meter` · main `346bfe7`(12-12 13:26Z) · `window/w5-onchain-quote` `bb22e98`.

## 결론 (지금 열어도 되는가)
- **그냥 `git merge window/w5-onchain-quote`는 더 이상 깨끗하지 않다.** `data/network.json`과 `docs/network.html`에서 충돌한다. main의 6시간 크론(`.github/workflows/network.yml`)이 같은 생성물을 계속 갱신하기 때문이며, 이 충돌은 창구 당일에도 재발한다.
- **해결: `git merge -X ours window/w5-onchain-quote`** → 충돌 0. 생성물 2개는 main(최신) 것을 남기고, 코드·테스트·문서는 창구 브랜치 것으로 병합된다.
- 병합 트리에서 `npm ci && npm test` = **141/141 pass** (main 단독 85/85). 12-11 리허설의 141/141과 일치.

## 창구 당일 절차 (확정)
```
git checkout main && git pull --rebase
git merge -X ours window/w5-onchain-quote
npm ci && npm test          # 141/141 기대
git push
# 그 뒤 DoraHacks Submit Build (PITCH.md·데모 링크 확인)
```

## 하지 말 것
- 창구 직전에 `npm run network`를 손으로 돌리지 말 것. 기본이 1페이지 스캔이라 트래커를 **0건으로 덮어쓴다**(실측: merchants 3, records 0, quotes 2). 갱신은 6시간 크론에 맡긴다.
- 창구 브랜치를 rebase해서 밀지 말 것 — 생성물 충돌이 다시 생기고 main이 계속 움직인다.

## 남는 위험 / 제안 (미적용)
- main의 `data/network.json`은 현재 `records: 0`(빈 트래커), 창구 브랜치 스냅샷은 12-10 기준 `records: 10` + `quotes: 2`. `-X ours`를 쓰면 심사 페이지가 빈 트래커로 보인다.
- 실적을 보이려면 `-X theirs`로 10건을 살릴 수 있으나 다음 6시간 크론이 다시 덮어쓴다.
- 근본 대책은 `scripts/index-network.js`의 스캔 범위(start-ledger/페이지 수)를 넓히고 워크플로에 그 값을 넘기는 것. 창구 전 코드 변경은 위험하므로 **제안만** 남긴다.
