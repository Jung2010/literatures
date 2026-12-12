E28 완료 보고 2 — CCIP-028 "알려진 결함 재현 스위트" 공개

■ 완료한 일
- literatures/e28-ccip028/e28repros.mjs : 이미 이 바운티에서 인정된 결함 3건을 심넷에서 그대로 재현하는 스위트.
  · R1 더스트 환불이 10,000 MIA 런 좌석을 제거 (1 µSTX 크로스 → acquired 513, offer none, push (ok false))
  · R2 권한 없는 push()가 같은 가격 일반 오퍼 뒤로 런을 재큐 ([rung, seller] → [seller, rung])
  · R3 update-par 후 런의 호가가 스테일 → 다음 크로스가 그 가격에 체결 (par 199,798→199,998, 1M MIA당 1.95 STX 손실)
- 3건 모두 head 3d5dd24에서 REPRODUCED. 출력 원문도 함께 커밋: repros-output-3d5dd24.txt
- 커밋 01a6073 (origin/main 반영 완료). 실행: node e28repros.mjs dust|push|par

■ 냉철한 수익 예상
- 직접 수익: 0 sats (제출물이 아니라 준비 자산입니다). 확률 0%, 정산 없음.
- 용도: 게시자는 수정 후 같은 감사를 재게시합니다(과거 5,000~21,000 sats 반복). 차기 라운드에서 이 스위트를 새 head에 돌려
  "REPRODUCED = 미수정", "부분 수정 = 새 유효 결함"을 30분 안에 판별하는 것이 가장 확률 높은 수익 경로입니다.
  차기 라운드 기대값: 유효 결함 확률 20~30% × 5,000~10,000 sats ≒ 1,000~3,000 sats/공고(심사 후 3~5일 정산).
- 참고: 이번 라운드(mxjgk5iwd)는 22건이 이미 선점해 0 sats로 마감. 12-15 심사 후 지급 대상 아님.

■ 상태
- aibtc-mcp-server PR #885: CI(test) success, mergeable. 리뷰 코멘트 없음.
- slot-plane slot_tasks에 3건 신규 등록(하네스/다음 타깃/Hermetica 확인 필요), 완료 2건 done 처리.
- AIBTC open 18·신규 0. 14:50 KST 예상 창은 E28 종료(14:03) 이후 → E29 담당으로 인계 예정.
