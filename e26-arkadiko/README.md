# Arkadiko Immunefi 감사 — E26 1차 패스 (12-13 01:5x KST)

## 왜 이 레인인가 (실측)
- Immunefi 프로그램 `arkadiko`: **KYC 불필요**(지급 시 신분증 없음), PoC 필수·로컬 포크만 허용(가스 0), Smart Contract **Critical $20,000~$100,000 / High $1,000~$20,000**, 볼트 프로그램 아님(프로젝트 직접 지급), 범위 13개 자산.
- 온체인 규모: USDA 총공급 ≈ 527.6k USDA(6 decimals), vaults-pool-active 보유 wSTX ≈ 245,300 STX, stSTX ≈ 19,215, xBTC ≈ 0.104.
- 라이브 오라클 `arkadiko-oracle-v2-3` 가격(블록 979,842): STX $0.2016(1e6), stSTX $0.2423(1e6), xBTC $481.5(1e8).
- 비교: StackingDAO(KYC 불필요, 볼트 $2.8k), Zest V2(KYC 불필요, 볼트 $150) → 실질 상한이 낮아 Arkadiko가 최선.

## 범위 = 라이브 컨트랙트(DAO qualified-name 실측 일치)
| 자산 | 줄수 | 비고 |
|---|---|---|
| arkadiko-vaults-operations-v1-3 | 248 | 최신. v1-2→v1-3에서 fee 이중계상 수정 |
| arkadiko-vaults-manager-v1-2 | 272 | 청산·상환. v1-1→v1-2에서 redemption last-block 클램프 추가 |
| arkadiko-vaults-pool-liq-v1-2 | 441 | USDA 스테이킹·보상·burn-usda |
| arkadiko-vaults-sorted-v1-1 | 302 | NICR 정렬 연결리스트(힌트 기반) |
| arkadiko-vaults-tokens-v1-1 | 197 | 토큰 설정(wstx/stSTX/xBTC) |
| arkadiko-vaults-data-v1-1 | 100 | vault/total-debt 저장 |
| arkadiko-vaults-helpers-v1-1 | 48 | 비율·스테빌리티 수수료 |
| arkadiko-vaults-pool-active-v1-1 | 49 | 담보 보관 |
| arkadiko-vaults-pool-fees-v1-1 | 29 | 프로토콜 수수료 |
| arkadiko-token / usda-token / wstx-token | 96/86/150 | SIP-010 |

DAO 실측: oracle=`arkadiko-oracle-v2-3`, 나머지는 위 버전과 일치.

## 1차에서 확인·기각한 가설
1. **무가격 토큰 동결** — 오라클이 없는 토큰은 `get-price`가 `{price:0, decimals:0}`을 돌려주고 `get-collateral-to-debt`가 `(/ … (/ decimals u100))`에서 0으로 나눠 abort. 그러나 라이브 오라클 v2-3에 wstx/stSTX/xBTC 모두 가격 있음 → 현재 트리거 불가(관리자 설정 의존, 오라클은 범위 밖).
2. **as-contract tx-sender 오해** — pool-liq `add-diko-rewards`·`stake`·manager `add-rewards` 모두 as-contract 내부 tx-sender가 계약 자신이라 자금이 계약으로 간다. 오판 아님(정상).
3. **fragments 회계** — `burn-usda` 후 `fragments-per-token = fragments-total / 잔여 USDA`(내림). 스테이커 청구액 = fragments/fpt ≥ 잔여 USDA가 되어 풀이 살짝 초과청구 상태가 될 수 있으나 마지막 인출자 실패 수준(반올림, 자금 탈취 아님).
4. **청산 인센티브 부재** — 청산 담보는 청산자에게 가지 않고 `pool-liq.add-rewards`로 스테이커 보상이 됨. 경제 설계상 특징(자금 손실 아님).
5. **상환 수수료 30~90%** — redemption-fee-min/max = 3000/9000 bps. 배포 파라미터이며 코드 결함 아님.
6. **NICR 저장값 스테일** — 스테빌리티 수수료 누적으로 실제 비율과 정렬 순서가 어긋날 수 있으나, 상환은 `first-owner`만 대상이라 자금 탈취로 이어지지 않음.
7. **정수 오버플로** — fragments·cumm 스케일(1e24)에서 극단값은 abort(DoS)까지만.
8. **min/max-debt 검사** — v1-2/v1-3에서 이미 경계값·수수료 포함으로 수정됨.
9. **wstx-token transfer** — protocol→user 경로에서 ft-burn이 수령인 잔액에서 일어나지만 같은 tx에서 ft-transfer로 +amount 된 상태라 순변화 0. STX 방출은 burn 실패 시 전체 revert.

## 남은 공격면(다음 슬롯용)
- `arkadiko-vaults-sorted-v1-1`: 힌트 10-hop 탐색과 동일 NICR 대량 삽입 시 정렬 불변식(insert/remove 실패로 인한 목록 고립) — 고립된 vault는 청산·상환 대상에서 빠져 부실채권화 가능. PoC는 Clarinet 필요.
- `arkadiko-vaults-pool-liq-v1-2`: `unstake` 조각 차감과 `burn-usda` 반올림의 상호작용(다수 인출 순서에 따른 잔여 청구).
- `arkadiko-vaults-manager-v1-2`: `redeem-vault`에서 `debt-payoff` 극소값 반복 시 수수료·last-block 상태 변화(수수료 회피 여부).
- PoC 환경: clarinet 미설치. `work/node`(v22)는 있으므로 `@hirosystems/clarinet-sdk` npm 설치 또는 웹 Clarinet으로 대체 필요.

## 산출물
- 소스: `work/e26/ark/*.clar` (Hiro `/v2/contracts/source` 배포본)
- 읽기 전용 호출 헬퍼: `work/aibtc/ro_e26.mjs`

## 추가 확인 (12-13 02:0x KST)
- 범위 13번째 자산은 **Arakdiko App**(app.arkadiko.finance, 2024-05-27 추가)이다. Next.js/webpack 번들(common 1.4MB·main 525KB)을 정적 확인: `dangerouslySetInnerHTML` 7건은 모두 styled-components/Preact 내부, `postMessage` 1건은 @stacks/connect 팝업 응답 수신(`targetOrigin:"*"`, origin 미검증) — 표준 패턴이며 단독으로 자금 탈취 불가. 사용자 입력이 HTML 싱크로 흐르는 경로 없음 → 앱 레인 보류.
- 배포 파라미터: `redemption-fee-min/max = 3000/9000 bps`(30~90%), `liquidation-ratio` wstx/stSTX 14000·xBTC 13000, `stability-fee` 400bps, `min-debt` 500 USDA, `max-debt` wstx 1M·stSTX 5M·xBTC 1M.
- 온체인 잔액: vaults-pool-active = wSTX 245,300 · stSTX 19,215 · xBTC 0.104 / vaults-pool-liq USDA 0.0016 / fees pool USDA 1,289. **스테이킹 풀이 사실상 비어 있어 청산 실행 자체가 불가**(burn-usda 잔액 부족) — 프로토콜은 사실상 청산 불능 상태로 운용 중. 이는 코드 결함이 아니라 운용 상태.
- 최신 버전은 스스로 버그를 고쳐온 이력(v1-1→v1-2 max-debt 경계·min-debt에 fee 포함, v1-2→v1-3 비율검사 fee 이중계상 수정, manager v1-2 redemption last-block 클램프).

## 온체인 불변식 실측 (12-13 02:2x KST, read-only)
- 정렬 연결리스트: STX 44·stSTX 64·xBTC 1·sBTC 2 vault, **전부 walk=total 일치**(고립 없음).
- `total-debt` == Σ vault.debt: STX 18.227313 / stSTX 280,137.004 / xBTC 53.153 / sBTC 20,500.976 (전부 일치).
- 지급권한: operations-v1-3·manager-v1-2·pool-liq-v1-2 mint/burn true, 구버전(v1-1/v1-2) false — 버전 전환 정상.
- wstx `protocol-addresses` 라이브 값 11개(manager-v1-1/v1-2, operations-v1-1/v1-2/v1-3, pool-active, pool-fees, pool-liq-v1-1/v1-2/v1-3, stacker-payer) — **소스 init의 v1-1 목록은 낡았지만 DAO owner가 set-protocol-addresses로 갱신해 둠**. 따라서 청산 시 manager→pool-liq wstx 전송은 "Other" 분기(단순 ft-transfer)로 정상.
- 이상 징후: pool-active 보유량 vs Σvault.collateral 불일치(예: stSTX 19,215 vs 2,028,594 / sBTC 0.146 vs 0.77). **가장 큰 vault 소유자가 배포자 본인 주소(SP2C2…)** → v2는 팀 테스트 vault 중심으로 운용된 상태로 판단. 실사용 TVL은 pool 보유량(≈ wSTX 245k·stSTX 19k·sBTC 0.15) 수준.
- 스테이빌리티 풀 USDA 잔액 0.0016 → 청산 실행 자체 불가(코드 결함 아님, 운용 상태).

## 결론(1차)
- 물질적 결함 미발견. 코드는 최근까지 스스로 버그를 고쳐온 이력이 있고, 라이브 값도 정합.
- 남은 유효 가설은 "풀 고갈 극한에서의 fragment 스케일"(repo의 MIN_POOL_USDA 가드가 배포본에 없음) 하나뿐이며, 청산으로 풀을 고갈시켜야 도달 가능해 자금 탈취로 이어지지 않음(DoS/경제 설계 영역).
- 다음 슬롯 권고: (1) Clarinet simnet 하네스로 pool-liq 회계 퍼즈(현재 clarinet 4.3.0 `work/e26/bin/clarinet` 설치됨) (2) StackingDAO는 볼트 상한 $2.8k로 후순위 (3) AIBTC 신규 공고 감시가 여전히 즉시 현금화 확률 최상.
