/* At Ease Travel: live fares for premium lines (ocean: suite fares; river: lowest cabin fare, with the suite fare alongside).
   Put <div data-ae-suites="explora"></div> on a page (celebrity | celebrityriver | explora | rcyc | fourseasons | scenic | ama | riverside | viking).
   Christmas Market river sailings: xmas-scenic | xmas-celebrityriver | xmas-ama | xmas-riverside | xmas-viking (chips are rivers).
   Optional: data-ae-filter="River Cruising" (Scenic product line), data-ae-show="8",
   data-ae-imgs="url1|url2|url3|url4" (card photos; defaults to the page's .phg photos). */
(function () {
  var FEED = 'https://raw.githubusercontent.com/AtEaseTravel/at-ease-fares/main/fares-';
  var INTAKE = 'https://secure.foratravel.com/intake/at-ease-travel-co-llc/A9cLq7FbVk';
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var BASIS = {
    celebrity: 'per person, two sharing, including taxes and fees',
    explora: 'per guest, two sharing',
    rcyc: 'per person, two sharing, cruise only',
    fourseasons: 'per suite, for two guests',
    scenic: 'per person, two sharing',
    celebrityriver: 'per person, two sharing, including taxes and fees',
    ama: 'per person, two sharing, cruise only',
    riverside: 'per person, two sharing',
    viking: 'per person, two sharing, cruise only'
  };
  var UNIT = { celebrity: 'per person', explora: 'per guest', rcyc: 'per person', fourseasons: 'per suite', scenic: 'per person', celebrityriver: 'per person', ama: 'per person', riverside: 'per person', viking: 'per person' };
  var RIVER = { scenic: 1, celebrityriver: 1, ama: 1, riverside: 1, viking: 1 };
  var ALLSUITE = { scenic: 1, riverside: 1 };
  var LABEL = { celebrity: 'Retreat suite from', explora: 'Suite from', rcyc: 'Suite from', fourseasons: 'Suite from', scenic: 'Suite from', celebrityriver: 'Suite from', ama: 'Suite from', riverside: 'Suite from', viking: 'Suite from' };

  var css = '' +
    '.aesf{--aesf-ink:#111a3a;--aesf-mute:#5b6480;--aesf-line:rgba(17,26,58,.1);--aesf-red:#e1001a;margin-top:1.6rem}' +
    '.aesf-picks{display:grid;grid-template-columns:repeat(var(--aesf-n,4),1fr);gap:1rem;margin:0 0 2.2rem}' +
    '.aesf-pk{position:relative;display:flex;flex-direction:column;justify-content:flex-end;min-height:23rem;border-radius:18px;overflow:hidden;color:#fff!important;text-decoration:none!important;background:#111a3a center/cover no-repeat;box-shadow:0 22px 40px -28px rgba(17,26,58,.8);transition:transform .25s,box-shadow .25s}' +
    '.aesf-pk:hover{transform:translateY(-3px);box-shadow:0 28px 46px -26px rgba(17,26,58,.85)}' +
    '.aesf-pk:before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(10,16,40,.05) 20%,rgba(10,16,40,.55) 52%,rgba(10,16,40,.92))}' +
    '.aesf-pk>*{position:relative}' +
    '.aesf-pk .aesf-t{position:absolute;top:1rem;left:1rem;font-size:.68rem;font-weight:800;letter-spacing:.14em;text-transform:uppercase;padding:.4rem .7rem;border-radius:999px;background:rgba(255,255,255,.92);color:#111a3a}' +
    '.aesf-pk.bb .aesf-t{background:linear-gradient(92deg,#ffd84d,#ff9a3c);color:#111a3a}' +
    '.aesf-pk .aesf-c{padding:1.1rem 1.1rem 1.2rem}' +
    '.aesf-pk .aesf-h{margin:0 0 .35rem;font-size:1.08rem;font-weight:800;line-height:1.25;color:#fff}' +
    '.aesf-pk .aesf-m{font-size:.8rem;opacity:.85;margin:0 0 .7rem;line-height:1.4}' +
    '.aesf-pk .aesf-p{font-size:1.6rem;font-weight:800;line-height:1}' +
    '.aesf-pk .aesf-p small{font-size:.72rem;font-weight:600;opacity:.8;margin-left:.3rem}' +
    '.aesf-pk .aesf-w{font-size:.8rem;line-height:1.4;opacity:.9;margin:.55rem 0 0;max-width:none;width:auto;padding:0}' +
    '.aesf-pk .aesf-g{display:inline-block;margin-top:.8rem;font-size:.8rem;font-weight:800;border-bottom:2px solid #ff6a1a;padding-bottom:.1rem}' +
    '@media (max-width:1000px){.aesf-picks{grid-template-columns:repeat(2,1fr)}}' +
    '@media (max-width:560px){.aesf-picks{grid-template-columns:1fr}.aesf-pk{min-height:19rem}}' +
    '.aesf-bar{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;justify-content:space-between;margin:0 0 1rem}' +
    '.aesf-chips{display:flex;flex-wrap:wrap;gap:.45rem}' +
    '.aesf-chip{font:inherit;font-size:.86rem;font-weight:600;letter-spacing:.01em;padding:.5rem .95rem;border-radius:999px;border:0;cursor:pointer;background:rgba(17,26,58,.06);color:var(--aesf-ink);transition:background .2s,color .2s}' +
    '.aesf-chip:hover{background:rgba(17,26,58,.12)}' +
    '.aesf-chip[aria-pressed="true"]{background:var(--aesf-ink);color:#fff}' +
    '.aesf-sort{font-size:.86rem;color:var(--aesf-mute)}' +
    '.aesf-sort button{font:inherit;font-weight:600;background:none;border:0;padding:.2rem .35rem;color:var(--aesf-mute);cursor:pointer;border-bottom:2px solid transparent}' +
    '.aesf-sort button[aria-pressed="true"]{color:var(--aesf-ink);border-bottom-color:var(--aesf-red)}' +
    '.aesf-list{list-style:none;margin:0;padding:0;border-top:1px solid var(--aesf-line)}' +
    '.aesf-row{display:grid;grid-template-columns:4.2rem 1fr auto auto;gap:1.1rem;align-items:center;padding:1rem .25rem;border-bottom:1px solid var(--aesf-line);transition:background .2s}' +
    '.aesf-row:hover{background:linear-gradient(90deg,rgba(225,0,26,.04),rgba(255,106,26,0))}' +
    '.aesf-dt{text-align:center;line-height:1.05;color:var(--aesf-ink)}' +
    '.aesf-dt small{display:block;font-size:.7rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--aesf-red)}' +
    '.aesf-dt b{display:block;font-size:1.7rem;font-weight:700}' +
    '.aesf-dt i{display:block;font-style:normal;font-size:.72rem;color:var(--aesf-mute)}' +
    '.aesf-nm b{display:block;font-size:1.02rem;color:var(--aesf-ink);line-height:1.3}' +
    '.aesf-nm span{display:block;font-size:.86rem;color:var(--aesf-mute);margin-top:.2rem}' +
    '.aesf-pr{text-align:right;white-space:nowrap}' +
    '.aesf-pr small{display:block;font-size:.72rem;letter-spacing:.06em;text-transform:uppercase;color:var(--aesf-mute)}' +
    '.aesf-pr b{display:block;font-size:1.45rem;color:var(--aesf-ink);font-weight:700}' +
    '.aesf-pr i{display:block;font-style:normal;font-size:.76rem;color:var(--aesf-mute)}' +
    '.aesf-go{font-weight:700;font-size:.88rem;text-decoration:none!important;color:#fff!important;white-space:nowrap;padding:.62rem 1rem;border-radius:999px;background:linear-gradient(92deg,#ff1a3c,#ff6a1a);box-shadow:0 10px 22px -14px rgba(255,26,60,.9);transition:transform .2s}' +
    '.aesf-go:hover{transform:translateY(-1px)}' +
    '.aesf-more{display:block;margin:1.1rem auto 0;font:inherit;font-weight:700;font-size:.9rem;background:none;border:0;color:var(--aesf-ink);cursor:pointer;border-bottom:2px solid var(--aesf-red);padding:.2rem 0}' +
    '.aesf-note{font-size:.82rem;color:var(--aesf-mute);margin-top:1rem;line-height:1.5}' +
    '.aesf-nm .aesf-low{display:inline-block;margin-top:0;margin-left:.4rem;font-size:.66rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--aesf-red);vertical-align:middle}' +
    '@media (max-width:640px){.aesf-row{grid-template-columns:3.4rem 1fr auto;gap:.7rem}.aesf-go{grid-column:2/4;justify-self:start;padding:.5rem .9rem}.aesf-dt b{font-size:1.4rem}.aesf-pr b{font-size:1.2rem}}';

  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function longDate(iso) { var p = iso.split('-'); return ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][+p[1] - 1] + ' ' + (+p[2]) + ', ' + p[0]; }
  function tidy(s) { return String(s || '').trim().replace(/\s*\/\s*/g, ' to ').replace(/\b([A-Z])([A-Z]+)\b/g, function (m, a, b) { return a + b.toLowerCase(); }); }

  function build(el, data) {
    var feedKey = el.getAttribute('data-ae-suites');
    var line = feedKey.replace(/^xmas-/, '');
    var show = +(el.getAttribute('data-ae-show') || 8);
    var only = el.getAttribute('data-ae-filter');
    var today = new Date(); today.setHours(0, 0, 0, 0);
    var iso = today.getFullYear() + '-' + ('0' + (today.getMonth() + 1)).slice(-2) + '-' + ('0' + today.getDate()).slice(-2);
    var rv = !!RIVER[line] && !(line === 'scenic' && only === 'Ocean Cruising');
    var F = function (s) { return rv ? (s.cabin || s.suite) : s.suite; };
    var all = (data.sailings || []).filter(function (s) { return F(s) && s.date > iso && (!only || s.line === only); });
    if (!all.length) { var hide = el.closest('[data-aesf-section]'); if (hide) hide.style.display = 'none'; return; }
    var counts = {};
    all.forEach(function (s) { if (s.region) counts[s.region] = (counts[s.region] || 0) + 1; });
    var regions = Object.keys(counts).sort(function (a, b) { return counts[b] - counts[a]; }).slice(0, 6);
    var state = { region: '', sort: 'soon', n: show };

    var by = {}; all.forEach(function (x) { by[x.id] = x; });
    var pk = data.picks || {};
    if (feedKey === 'scenic') pk = pk[only === 'Ocean Cruising' ? 'ocean' : 'river'] || {};
    var own = el.getAttribute('data-ae-imgs');
    var imgs = own ? own.split('|').filter(Boolean) : [].map.call(document.querySelectorAll('.phg img'), function (i) { return i.currentSrc || i.src; }).filter(Boolean);
    /* data-ae-rimgs: river-matched photos, e.g. Danube=url,url;Rhine=url. A sailing gets a photo from its own
       river (exact region first, then each part of "Danube & Main"); otherwise a generic photo from data-ae-imgs. */
    var rmap = {}, used = {};
    (el.getAttribute('data-ae-rimgs') || '').split(';').forEach(function (p) { var k = p.indexOf('='); if (k > 0) rmap[p.slice(0, k).trim()] = p.slice(k + 1).split(',').map(function (u) { return u.trim(); }).filter(Boolean); });
    var gi = 0;
    function take(list) { for (var i = 0; i < list.length; i++) if (!used[list[i]]) { used[list[i]] = 1; return list[i]; } return ''; }
    function pickImg(x) {
      var r = x.region || '', cands = [r].concat(r.split(/\s*&\s*/));
      for (var i = 0; i < cands.length; i++) { if (rmap[cands[i]]) { var u = take(rmap[cands[i]]); if (u) return u; } }
      var g = take(imgs); if (g) return g;
      return imgs.length ? imgs[(gi++) % imgs.length] : '';
    }
    var order = [['best', 'Best of the best', 'bb'], ['lowest', 'Lowest priced', ''], ['value', 'Best value', ''], ['deal', rv ? 'Best deal' : 'Best suite deal', '']];
    var cards = order.filter(function (o) { return pk[o[0]] && by[pk[o[0]].id]; }).map(function (o, n) {
      var x = by[pk[o[0]].id], d = x.date.split('-');
      var meta = MON[+d[1] - 1] + ' ' + (+d[2]) + ', ' + d[0] + ' \u00b7 ' + x.nights + ' nights' + (x.ship ? ' \u00b7 ' + x.ship : '') + (x.ports ? ' \u00b7 ' + x.ports + ' ports' : '');
      var why = pk[o[0]].why + (o[0] === 'deal' && pk.deal.usual ? ' Usually about ' + money(pk.deal.usual) + '.' : '');
      var pic = pickImg(x, n);
      var bg = pic ? ' style="background-image:url(\'' + pic + '\')"' : '';
      return '<a class="aesf-pk ' + o[2] + '" href="' + INTAKE + '" target="_blank" rel="noopener"' + bg + '><span class="aesf-t">' + o[1] + '</span><div class="aesf-c">' +
        '<div class="aesf-h">' + esc(tidy(x.name)) + '</div><div class="aesf-m">' + esc(meta) + '</div>' +
        '<div class="aesf-p">' + money(F(x)) + '<small>' + UNIT[line] + '</small></div><div class="aesf-w">' + esc(why) + '</div><span class="aesf-g">' + (rv ? 'Price this sailing' : 'Price this suite') + ' \u2192</span></div></a>';
    }).join('');
    el.innerHTML = '<div class="aesf">' + (cards ? '<div class="aesf-picks" style="--aesf-n:' + (cards.split('class="aesf-pk').length - 1) + '">' + cards + '</div>' : '') + '<div class="aesf-bar"><div class="aesf-chips"></div>' +
      '<div class="aesf-sort">Sort: <button data-s="soon">Soonest</button><button data-s="night">Best value per night</button><button data-s="low">' + (rv ? 'Lowest fare' : 'Lowest suite fare') + '</button></div></div>' +
      '<ul class="aesf-list"></ul><button class="aesf-more" type="button"></button>' +
      '<p class="aesf-note">' + (rv ? (ALLSUITE[line] ? 'Every cabin on these ships is a suite. Fares' : 'Fares are the lowest available cabin, with the lowest suite shown where one is open. They') : (line === 'celebrity' ? 'Retreat suite fares' : 'Suite fares')) + ' are ' + esc(BASIS[line] || 'as published') +
      ', as shown on the ' + esc(String(data.name).replace(/^The /, '')) + ' site on ' + longDate(data.updated) +
      (rv ? '. Fares move daily, and I confirm the live price, cabin category and any current offers before you book.</p></div>' : '. Suite fares move daily, and I confirm the live price, suite category and any current offers before you book.</p></div>');
    var chips = el.querySelector('.aesf-chips'), list = el.querySelector('.aesf-list'), more = el.querySelector('.aesf-more');
    chips.innerHTML = ['<button class="aesf-chip" data-r="">All</button>'].concat(regions.map(function (r) {
      return '<button class="aesf-chip" data-r="' + esc(r) + '">' + esc(r) + '</button>';
    })).join('');

    function draw() {
      var rows = all.filter(function (s) { return !state.region || s.region === state.region; });
      var low = Math.min.apply(null, rows.map(F));
      var pn = function (s) { return s.nights ? F(s) / s.nights : F(s); };
      rows = rows.slice().sort(state.sort === 'night' ? function (a, b) { return pn(a) - pn(b) || (a.date < b.date ? -1 : 1); } : state.sort === 'low'
        ? function (a, b) { return F(a) - F(b) || (a.date < b.date ? -1 : 1); }
        : function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : F(a) - F(b); });
      list.innerHTML = rows.slice(0, state.n).map(function (s) {
        var d = s.date.split('-');
        var bits = [s.nights ? s.nights + ' nights' : '', s.ship || '',
          s.from ? (!s.to ? 'From ' + tidy(s.from) : s.to !== s.from ? tidy(s.from) + ' to ' + tidy(s.to) : 'Round trip from ' + tidy(s.from)) : '',
          s.nights ? 'about ' + money(F(s) / s.nights) + ' a night' : ''].filter(Boolean);
        var extra = (line === 'celebrity' && s.balcony) ? '<i>Veranda from ' + money(s.balcony) + '</i>'
          : (rv && !ALLSUITE[line] && s.suite && s.suite > F(s)) ? '<i>Suites from ' + money(s.suite) + '</i>'
          : (rv && ALLSUITE[line]) ? '<i>All-suite ship</i>' : '<i>' + UNIT[line] + '</i>';
        return '<li class="aesf-row"><div class="aesf-dt"><small>' + MON[+d[1] - 1] + '</small><b>' + (+d[2]) + '</b><i>' + d[0] + '</i></div>' +
          '<div class="aesf-nm"><b>' + esc(tidy(s.name)) + (F(s) === low ? '<span class="aesf-low">Lowest</span>' : '') + '</b><span>' + esc(bits.join(' \u00b7 ')) + '</span></div>' +
          '<div class="aesf-pr"><small>' + esc(rv ? 'From' : LABEL[line]) + '</small><b>' + money(F(s)) + '</b>' + extra + '</div>' +
          '<a class="aesf-go" href="' + INTAKE + '" target="_blank" rel="noopener">' + (rv ? 'Price this sailing' : 'Price this suite') + ' \u2192</a></li>';
      }).join('');
      more.style.display = rows.length > state.n ? '' : 'none';
      more.textContent = 'Show more sailings (' + (rows.length - state.n) + ' more)';
      [].forEach.call(chips.children, function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-r') === state.region)); });
      [].forEach.call(el.querySelectorAll('.aesf-sort button'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-s') === state.sort)); });
    }
    chips.addEventListener('click', function (e) { var b = e.target.closest('[data-r]'); if (!b) return; state.region = b.getAttribute('data-r'); state.n = show; draw(); });
    el.querySelector('.aesf-sort').addEventListener('click', function (e) { var b = e.target.closest('[data-s]'); if (!b) return; state.sort = b.getAttribute('data-s'); state.n = show; draw(); });
    more.addEventListener('click', function () { state.n += show; draw(); });
    draw();
  }

  function run() {
    var els = document.querySelectorAll('[data-ae-suites]');
    if (!els.length) return;
    if (!document.getElementById('aesf-css')) { var st = document.createElement('style'); st.id = 'aesf-css'; st.textContent = css; document.head.appendChild(st); }
    [].forEach.call(els, function (el) {
      if (el.getAttribute('data-aesf-done')) return;
      el.setAttribute('data-aesf-done', '1');
      fetch(FEED + el.getAttribute('data-ae-suites') + '.json', { cache: 'no-cache' })
        .then(function (r) { return r.json(); })
        .then(function (d) { build(el, d); })
        .catch(function () { var s = el.closest('[data-aesf-section]'); if (s) s.style.display = 'none'; });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', run); else run();
  window.addEventListener('load', run);
})();
