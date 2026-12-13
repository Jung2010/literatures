E28 완료 보고 4 — aibtc-mcp-server PR #885 리뷰 대응 완료 (CI success)

■ 무슨 일이 있었나
- 메인테이너 secret-mars(= 이슈 #825 원 작성자)가 PR #885를 직접 체크아웃해 리뷰했습니다(12-13 00:09Z).
  · 총평: "Sizing each output from its own script is the right fix, and the cross-type sign test is a good guard."
  · 지적 1건: **rune 입력 개수가 짝수일 때 수수료가 요청 rate보다 살짝 낮다** — vsize가 10.5 + 57.5×n 으로 .5 소수가 되는데 fee를 소수 그대로 곱해 올림해서, 서명된 트랜잭션(올림 정수 vsize)보다 0.5 vB×rate 만큼 적게 냄. 예: 입력 2개·2 sat/vB → 332 vB에 663 sats(1.997 sat/vB). 기존 고정 50 vB OP_RETURN이 이 오차를 가려주고 있었음.
  · 제안: `Math.ceil(Math.ceil(vsize) * feeRate)` 로 선택 루프·feeWithChange·feeNoChange 세 곳 모두 계산.

■ 조치 (cd6dfe0, 같은 브랜치에 푸시)
- `feeForVsize(vsize) = Math.ceil(Math.ceil(vsize) * feeRate)` 도입, 세 곳 전부 적용(bitcoin-builder.ts와 동일 규칙).
- 테스트: 기존 케이스 fee 663 → **664**, `fee >= vsize * rate` 단언 추가. 신규 매트릭스 테스트 추가 — rune 입력 1·2·3·4 × rate 2·5·10 (12케이스) 각각 서명해서 `estimate === signed vsize`, `fee/vsize >= rate` 확인. 수정 전 코드에서는 2·4입력에서 실패합니다.
- 검증: `vitest run tests/transactions` 223 passed · 전체 `vitest run` **1256 passed, 4 skipped (92 files)** · `tsc --noEmit` touched 파일 clean.
- 리뷰 답글 게시(측정표 포함): https://github.com/aibtcdev/aibtc-mcp-server/pull/885#issuecomment-7662954291
- 현재 상태: PR open, **mergeable_state = clean**, `test` 체크 **success** (cd6dfe0).

■ 냉철한 수익 예상
- 직접 수익: 0원 (오픈소스 PR은 지급 없음). 확률 0%, 정산 없음.
- 간접 가치: 이 저장소는 우리에게 Clarity 감사 바운티(5,000~21,000 sats)를 계속 올리는 쪽의 생태계입니다.
  메인테이너가 직접 리뷰하고 "right fix"라고 평가한 상태에서 지적까지 당일 반영했으므로, 다음 라운드·향후 PR 심사에서
  신뢰도가 올라갑니다. 머지 확률은 지금 조건에서 60~70% 정도로 봅니다(테스트 그린·리뷰어 지적 반영·충돌 없음).
- 머지 시 실질 이득: 저장소 기여 이력 1건 + aibtc 쪽 MCP 사용자들에게 rune 전송 수수료 정확도 개선(간접 홍보).
  금액으로 환산하면 0원이지만, 다음 바운티 유효결함 확률을 소폭(수 %p) 올리는 자산으로 봅니다.
