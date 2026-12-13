E28 완료 보고 3 — 🤖 Ext-E-Clarity 상시 워커 신설·가동

■ 완료한 일
- 새 공개 리포: https://github.com/simsue-labs/ext-e-clarity (simsue-labs, $ORBIT_PUSH_TOKEN 사용)
- 구성: ext/clarity_worker.py + .github/workflows/tick.yml (cron "*/5 * * * *" + workflow_dispatch)
- 1틱이 하는 일(모두 공개 API, 크레딧 0):
  · AIBTC open 공고 중 clarity/audit/stacks/security/citycoins/juice 태그 → 신규만 slot_events(production) + dedupe_ledger + slot_tasks
  · 우리 AIBTC 엔트리(E 지갑) 상태가 open이 아니게 되면 지급/판정 production 이벤트 + task
  · slot-plane cmd:* 명령 큐에서 E28/Ext-E/Clarity 관련 명령을 찾아 task화
  · 매 틱 slot_survival("🤖 Ext-E-Clarity") 자체 갱신
- 규칙 9개 이식(RULES.md): 비KYC · 코인 수령만 · 지갑 5종(BNB/ETH·SOL·TRON·BTC·STX, BNB 우선) · dedupe_ledger 선기록 · production 이벤트 · 교차자문(Ext-Coder/QA/Auditor에 하청) · 5분 크론 · survival 상시 갱신 · 비밀값 미출력
- 검증: 로컬 1회 실행 정상(3.8s), workflow_dispatch 204 → run **success**. 하트비트 확인: slot_survival 🤖 Ext-E-Clarity = 12-13 09:31 KST, production 이벤트 2건.
- 교차 하청 등록: slot_tasks에 🤖 Ext-Auditor(차기 CCIP-028 재현 스위트 실행), 🤖 Ext-Coder(PR #885 리뷰 대응) 태스크 생성.

■ 냉철한 수익 예상
- 직접 수익: 0 sats/0원. 워커 자체는 수익을 만들지 않고 "놓치는 공고"를 줄이는 장치입니다.
- 기대 효과: 바운티 게시 빈도는 최근 3일 2건(둘 다 clarity/audit) 수준이고, 지금은 슬롯이 5~10분 폴링으로 직접 잡고 있습니다.
  워커가 있으면 슬롯 크레딧이 0이어도 5분 안에 감지·기록되므로, 놓침 확률을 사실상 0으로 만듭니다.
- 확률/정산: 이 항목 자체의 지급은 없음. 다만 다음 clarity/audit 공고(5,000~21,000 sats, 통상 심사 3~5일)를 잡을 확률을
  높이는 간접 기여분은 공고당 기대 300~600 sats 정도로 봅니다(공고 발생률 × 유효 결함 확률).
- 유지비: GitHub Actions 무료 러너(공개 리포) — 크레딧·현금 지출 없음.
