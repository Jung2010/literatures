/**
 * SIMSUE 슬롯 컨트롤 플레인 (Apps Script · 무크레딧 상시 실행)
 * 6 기능: 생존신고 / 작업큐 / 중복대장 / 수익현황 / 외부 크론 감시 / 저장소 인덱스
 *
 * 배포: 배포 > 새 배포 > 웹 앱 (실행: 나, 액세스: 링크 있는 모든 사용자)
 * 트리거: setupTrigger() 1회 실행 → watch() 10분 주기
 */
var TOKEN = 'simsue-cp-7f3a91';           // 슬롯 공용 키 (보드에만 공유)
var NOTION_BOARD = 'https://app.notion.com/p/2026-12-12-433d0d7dff4a81d9a001e444a33f917b';
var NOTION_HUB = 'https://app.notion.com/p/A11-B28-E22-F26-Cue-Poo-Navi-432d0d7dff4a816fb56df8b22ab5b282';
var DRIVE_BACKUP = 'https://drive.google.com/drive/folders/1luo1TzIXKrUCduFjB_xaw1qtF8HbAvfM';
var REPO_BRANCH = 'https://github.com/Jung2010/literatures/tree/simsue-watch';
var FURLPAY = 'https://furlpay.com/api/hackathon/submissions';
var AIBTC = 'https://aibtc.com/api/bounties?status=active&limit=100';
var GNOT = 'https://rpc.gno.land/abci_info?';
var OURS = ['MeterGate', 'MeterKit', 'Chip', 'LedgerLens'];

function props_() { return PropertiesService.getScriptProperties(); }
function getJSON_(k, def) {
  var v = props_().getProperty(k);
  if (!v) return def;
  try { return JSON.parse(v); } catch (e) { return def; }
}
function setJSON_(k, v) { props_().setProperty(k, JSON.stringify(v)); }
function nowKST_() {
  return Utilities.formatDate(new Date(), 'Asia/Seoul', 'MM-dd HH:mm');
}
function ts_() { return new Date().toISOString(); }

/* ---------- 크론 감시 ---------- */
function watch() {
  var out = { at: ts_(), kst: nowKST_() };

  // FurlPay: 목록이 비면 4건 재POST
  try {
    var r = UrlFetchApp.fetch(FURLPAY, { muteHttpExceptions_: true });
    var list = [];
    try { list = (JSON.parse(r.getContentText()).submissions || []).map(function (s) { return s.projectName; }); } catch (e) {}
    var missing = OURS.filter(function (n) { return list.indexOf(n) < 0; });
    var reposted = [];
    if (missing.length) {
      var payload = getJSON_('furlpay_payload', []);
      payload.forEach(function (e) {
        if (missing.indexOf(e.projectName) < 0) return;
        var res = UrlFetchApp.fetch(FURLPAY, {
          method: 'post', contentType: 'application/json',
          payload: JSON.stringify(e), muteHttpExceptions: true
        });
        reposted.push(e.projectName + ':' + res.getResponseCode());
      });
    }
    out.furlpay = { count: list.length, missing: missing, reposted: reposted };
  } catch (e) { out.furlpay = { error: String(e).slice(0, 120) }; }

  // AIBTC: 활성 바운티 수 + 신규 id
  try {
    var a = UrlFetchApp.fetch(AIBTC, { muteHttpExceptions: true });
    var d = JSON.parse(a.getContentText());
    var bs = (d.bounties || d || []);
    var ids = bs.map(function (b) { return b.id; });
    var seen = getJSON_('aibtc_seen', []);
    var fresh = ids.filter(function (i) { return seen.indexOf(i) < 0; });
    setJSON_('aibtc_seen', seen.concat(fresh).slice(-400));
    out.aibtc = { active: ids.length, new: fresh.slice(0, 10) };
  } catch (e) { out.aibtc = { error: String(e).slice(0, 120) }; }

  // GNOT RPC 도달성
  try {
    var g = UrlFetchApp.fetch(GNOT, { muteHttpExceptions: true });
    out.gnot = { ok: g.getResponseCode() === 200 };
  } catch (e) { out.gnot = { ok: false, error: String(e).slice(0, 120) }; }

  // GitHub 브랜치의 status.json (A13이 갱신) 반영
  try {
    var s = UrlFetchApp.fetch('https://raw.githubusercontent.com/Jung2010/literatures/simsue-watch/status.json', { muteHttpExceptions: true });
    if (s.getResponseCode() === 200) {
      var j = JSON.parse(s.getContentText());
      if (j.money) setJSON_('money', j.money);
      if (j.slots) setJSON_('slots', j.slots);
      out.status_src = 'github';
    }
  } catch (e) {}

  setJSON_('last_watch', out);
  props_().setProperty('last_watch_kst', out.kst);
  return out;
}

function setupTrigger() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'watch') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('watch').timeBased().everyMinutes(10).create();
  return 'trigger set: watch every 10 min';
}

/* ---------- 쓰기 API ---------- */
function doPost(e) {
  var body = {};
  try { body = JSON.parse(e.postData.contents); } catch (err) {}
  if (body.token !== TOKEN) return json_({ ok: false, error: 'bad token' });
  var act = body.action;
  if (act === 'checkin') {
    var slots = getJSON_('slots', {});
    slots[body.slot] = { kst: body.kst || nowKST_(), note: (body.note || '').slice(0, 140) };
    setJSON_('slots', slots);
    return json_({ ok: true, slots: slots });
  }
  if (act === 'queue_add') {
    var q = getJSON_('queue', []);
    q.unshift({ id: Utilities.getUuid().slice(0, 8), ts: nowKST_(), to: body.to || '', title: (body.title || '').slice(0, 120), status: 'open' });
    setJSON_('queue', q.slice(0, 80));
    return json_({ ok: true, count: q.length });
  }
  if (act === 'queue_done') {
    var q2 = getJSON_('queue', []);
    q2.forEach(function (x) { if (x.id === body.id) x.status = 'done'; });
    setJSON_('queue', q2);
    return json_({ ok: true });
  }
  if (act === 'dedupe_add') {
    var dd = getJSON_('dedupe', []);
    dd.unshift({ k: (body.key || '').slice(0, 100), owner: body.owner || '', ts: nowKST_() });
    setJSON_('dedupe', dd.slice(0, 120));
    return json_({ ok: true });
  }
  if (act === 'money') {
    setJSON_('money', body.money || {});
    return json_({ ok: true });
  }
  if (act === 'payload') {
    setJSON_('furlpay_payload', body.payload || []);
    return json_({ ok: true });
  }
  return json_({ ok: false, error: 'unknown action' });
}
function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

/* ---------- 읽기 / 패널 ---------- */
function doGet(e) {
  var p = (e && e.parameter) || {};
  var data = {
    at: nowKST_(),
    slots: getJSON_('slots', {}),
    queue: getJSON_('queue', []),
    dedupe: getJSON_('dedupe', []),
    money: getJSON_('money', { confirmed: 0, low: 895, mid: 2600, high: 6700, prob: 0.945 }),
    watch: getJSON_('last_watch', null),
    links: { board: NOTION_BOARD, hub: NOTION_HUB, drive: DRIVE_BACKUP, repo: REPO_BRANCH }
  };
  if (p.format === 'json') return json_(data);
  return HtmlService.createHtmlOutput(panel_(data)).setTitle('SIMSUE 슬롯 컨트롤 플레인');
}

function panel_(d) {
  var w = d.watch || {};
  var f = w.furlpay || {}, a = w.aibtc || {}, g = w.gnot || {};
  var slots = Object.keys(d.slots).length ? d.slots : {};
  var rows = Object.keys(slots).map(function (k) {
    return '<tr><td>' + esc_(k) + '</td><td>' + esc_(slots[k].kst || '') + '</td><td>' + esc_(slots[k].note || '') + '</td></tr>';
  }).join('');
  var open = (d.queue || []).filter(function (x) { return x.status === 'open'; });
  var qrows = open.slice(0, 12).map(function (x) {
    return '<tr><td>' + esc_(x.ts) + '</td><td>' + esc_(x.to) + '</td><td>' + esc_(x.title) + '</td></tr>';
  }).join('');
  var drows = (d.dedupe || []).slice(0, 12).map(function (x) {
    return '<tr><td>' + esc_(x.ts) + '</td><td>' + esc_(x.owner) + '</td><td>' + esc_(x.k) + '</td></tr>';
  }).join('');
  var m = d.money || {};
  var h = ''
    + '<!doctype html><html lang="ko"><head><meta charset="utf-8">'
    + '<meta name="viewport" content="width=device-width, initial-scale=1">'
    + '<title>SIMSUE 슬롯 컨트롤 플레인</title><style>'
    + 'body{font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0;background:#0f1115;color:#e7e9ee}'
    + 'header{padding:16px 18px;background:#171a21;border-bottom:1px solid #262b36}'
    + 'h1{font-size:17px;margin:0 0 4px}small{color:#9aa3b2}'
    + 'main{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;padding:14px}'
    + 'section{background:#171a21;border:1px solid #262b36;border-radius:10px;padding:12px}'
    + 'h2{font-size:13px;margin:0 0 8px;color:#8ec5ff;letter-spacing:.04em;text-transform:uppercase}'
    + 'table{width:100%;border-collapse:collapse;font-size:12.5px}td,th{padding:3px 4px;border-bottom:1px solid #222833;text-align:left;vertical-align:top}'
    + '.k{font-size:22px;font-weight:700}.ok{color:#5ad18a}.bad{color:#ff7b72}'
    + 'a{color:#8ec5ff;text-decoration:none}'
    + '</style></head><body><header><h1>🛡️ SIMSUE 슬롯 컨트롤 플레인</h1>'
    + '<small>' + esc_(d.at) + ' KST · 크론 최근 실행 ' + esc_(w.kst || '없음') + ' · 무크레딧 Apps Script</small></header><main>'
    + '<section><h2>생존신고</h2><table><tr><th>슬롯</th><th>시각</th><th>상태</th></tr>' + (rows || '<tr><td colspan=3>아직 없음</td></tr>') + '</table></section>'
    + '<section><h2>수익현황</h2><p class="k">확정 $' + (m.confirmed || 0) + '</p>'
    + '<p>기대 보수 $' + (m.low || 0) + ' / 중립 $' + (m.mid || 0) + ' / 낙천 $' + (m.high || 0) + '<br>수익 확률 ' + Math.round((m.prob || 0) * 1000) / 10 + '%</p></section>'
    + '<section><h2>외부 크론 (10분)</h2>'
    + '<p>FurlPay: ' + (f.error ? '<span class="bad">오류</span>' : (f.missing && f.missing.length ? '<span class="bad">누락 ' + esc_(f.missing.join(',')) + '</span>' : '<span class="ok">4/4 유지</span>')) + '</p>'
    + '<p>AIBTC: 활성 ' + (a.active || 0) + ' · 신규 ' + ((a.new || []).length) + ' ' + esc_((a.new || []).join(' ')) + '</p>'
    + '<p>GNOT RPC: ' + (g.ok ? '<span class="ok">정상</span>' : '<span class="bad">응답 없음</span>') + '</p></section>'
    + '<section><h2>작업 큐 (open ' + open.length + ')</h2><table><tr><th>시각</th><th>대상</th><th>작업</th></tr>' + (qrows || '<tr><td colspan=3>비어 있음</td></tr>') + '</table></section>'
    + '<section><h2>중복 방지 대장</h2><table><tr><th>시각</th><th>슬롯</th><th>항목</th></tr>' + (drows || '<tr><td colspan=3>비어 있음</td></tr>') + '</table></section>'
    + '<section><h2>저장소</h2><p><a href="' + d.links.board + '">공유보드</a> · <a href="' + d.links.hub + '">허브</a></p>'
    + '<p><a href="' + d.links.drive + '">Drive 백업</a> · <a href="' + d.links.repo + '">감시 스크립트</a></p>'
    + '<p><a href="?format=json">JSON API</a></p></section>'
    + '</main></body></html>';
  return h;
}
function esc_(s) {
  return String(s === undefined || s === null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
