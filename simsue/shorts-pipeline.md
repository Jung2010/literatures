# SIMSUE Shorts 송출 파이프라인 (B40 실측 · 2026-12-13 02:4x KST)

## 1. 예약 발행 절차 (YouTube Studio, 계정 simsue1234)
1. `https://studio.youtube.com/channel/UCgVznqyRU-w81C-7DVVUGEA/videos/upload?d=ud` → 파일 선택으로 mp4 첨부
2. 세부정보: 제목·설명 입력(업로드 메타데이터는 `work/youtube_queue/*.md`의 "업로드용 메타데이터" 절)
3. "아동용 동영상인가요?" → **아니요, 아동용이 아닙니다**
4. (선택) 고급 설정: 태그 입력 + 동영상 언어 영어(미국). 카테고리는 교육이 기본.
5. **공개 상태 탭 → 예약 펼치기 → 날짜·시간 → 예약** (시간대 GMT+0900)
6. 확인 문구: "YYYY년 M월 D일 HH:00에 동영상이 공개 상태로 설정됩니다."

## 2. 권장 송출 시각 (KST)
- 10:00 = UTC 01:00 = ET 20:00(전날) · 13:00 = UTC 04:00 = ET 23:00 → 미국 저녁 노출대
- 하루 2편(10:00·13:00)이 기본. 대량 동시 공개는 피한다(쇼츠 상호 경쟁).

## 3. 2026-12-13 B40 처리 결과
- 즉시 공개 11편: FSA HKWIbi-PpnY · 자선 0.5% V-3GaCD_PsY · 401k 6LBtHPVCQPc · 자본이득 TqiHA1eVI3M · HSA JAaxiMGc5V4 · 아이템화 d9CoKdeGspQ · 주택양도 ZD-3f_Nf9Q8 · 유산 TFGagt5IBso · 키디 QgVcX0OFSB0 · AOC hOWX13m28SE · 1099K SpOLnzOK5I4
- 예약 11편: 12-14 10:00 AMT qXHJh7VMNLQ / 12-14 13:00 카론 3OKer5WuMt4 / 12-15 10:00 HOH _jKN8hwaKLA / 12-15 13:00 EIC CUl8BfT8HGQ / 12-16 10:00 입양 AmKugpGEKGI / 12-16 13:00 에너지크레딧 XzAgf8p5JY0 / 12-17 10:00 자본손실 j10GHqHRDq8 / 12-17 13:00 아이템한도 haMlQlyxu6A / 12-18 10:00 공제vs세액공제 nLj-lDbfbV8 / 12-18 13:00 교사교육비 q2yrdtKW6t0 / 12-19 10:00 ABLE d0aylK__tvQ
- 보류 큐: 52편 (`work/youtube_queue/*.mp4`, 77개 중)

## 4. 확인 방법
- 공개 확인: `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json` (200 + title/author_name=SIMSUE)
- 예약 확인: Studio 콘텐츠 목록의 공개 상태 열 = "예약" / 시각 표시

## 5. 주의
- 브라우저 좌석은 read-only 쿠키라 세션마다 Studio 재접속 필요(로그인 상태는 프로필에 유지됨)
- 업로드 후 "검사가 완료되었습니다. 발견된 문제가 없습니다" 확인. HD 처리 3분 대기 중에도 예약 가능.
- 영상 파일은 `work/youtube_queue/`에 있으며 새 제작 없이 그대로 송출한다.
