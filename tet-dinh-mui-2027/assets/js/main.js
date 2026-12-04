(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const smooth = t => t * t * (3 - 2 * t);
  const range = (p, a, b) => clamp((p - a) / (b - a));
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ===================================================
     0. VẼ MẶT TRỐNG ĐỒNG (sao 14 cánh, vành dê, chim Lạc…)
     tone 'bronze' = trống đồng thật · 'gold' = nét vàng trên nền đỏ
     =================================================== */
  function drumMarkup(tone = 'bronze', animated = false) {
    const line = tone === 'bronze' ? '#5A3B0E' : '#E5C976';
    const fillMotif = tone === 'bronze' ? '#6B4612' : '#E5C976';
    const deg = Math.PI / 180;
    const P = (r, a) => [(r * Math.sin(a * deg)).toFixed(2), (-r * Math.cos(a * deg)).toFixed(2)];
    let s = '';
    if (tone === 'bronze') s += `<circle r="198" fill="url(#gBronze)"/><circle r="198" fill="none" stroke="#4A300A" stroke-width="3"/>`;
    [194,183,178,152,148,140,138,114,112,104].forEach(r => s += `<circle r="${r}" fill="none" stroke="${line}" stroke-width="1.1" opacity=".75"/>`);
    // răng cưa
    let saw = '';
    for (let i = 0; i < 72; i++) { const a = i * 5, [x1,y1] = P(193,a-2.5), [x2,y2] = P(193,a+2.5), [x3,y3] = P(184,a); saw += `M${x1} ${y1}L${x2} ${y2}L${x3} ${y3}Z`; }
    s += `<path d="${saw}" fill="${fillMotif}" opacity=".6"/>`;
    // vành đàn dê đi quanh trống
    let goats = '';
    for (let i = 0; i < 8; i++) goats += `<use href="#g-goat" x="-17" y="-180" width="34" height="28" transform="rotate(${i * 45})"/>`;
    s += `<g class="${animated ? 'rot-cw' : ''}" color="${fillMotif}">${goats}</g>`;
    // vòng tròn chấm
    let dots = '';
    for (let i = 0; i < 48; i++) { const [x,y] = P(144, i * 7.5); dots += `<circle cx="${x}" cy="${y}" r="3.2" fill="none" stroke="${line}" stroke-width="1"/><circle cx="${x}" cy="${y}" r="1" fill="${line}"/>`; }
    s += dots;
    // vành chim Lạc (én) bay ngược chiều
    let birds = '';
    for (let i = 0; i < 10; i++) birds += `<use href="#s-swallow" x="-20" y="-138" width="40" height="27" transform="rotate(${i * 36}) scale(-1 1)"/>`;
    s += `<g class="${animated ? 'rot-ccw' : ''}" color="${fillMotif}">${birds}</g>`;
    // vạch thang
    let ticks = '';
    for (let i = 0; i < 90; i++) { const [x1,y1] = P(104,i*4), [x2,y2] = P(112,i*4); ticks += `M${x1} ${y1}L${x2} ${y2}`; }
    s += `<path d="${ticks}" stroke="${line}" stroke-width="1" opacity=".7"/>`;
    // ngôi sao 14 cánh ở tâm
    let star = '';
    for (let i = 0; i < 28; i++) { const [x,y] = P(i % 2 ? 22 : 92, i * (360/28)); star += (i ? 'L' : 'M') + x + ' ' + y; }
    s += `<path d="${star}Z" fill="${fillMotif}" opacity="${tone === 'bronze' ? .28 : .55}"/><circle r="20" fill="${fillMotif}" opacity="${tone === 'bronze' ? .3 : .6}"/>`;
    return s;
  }
  // trống ở cảnh 1 (có chú dê lớn dưới chữ)
  $('#heroDrum').innerHTML = `<svg viewBox="-200 -200 400 400">${drumMarkup('bronze', !reduceMotion)}
    <g color="#7A1212" opacity=".85"><use href="#g-goat" x="-30" y="44" width="60" height="50"/></g></svg>`;
  $$('[data-drum]').forEach(el => el.outerHTML = `<svg viewBox="-200 -200 400 400">${drumMarkup(el.dataset.drum)}</svg>`);
  $$('[data-drum-inline]').forEach(g => g.innerHTML = drumMarkup(g.dataset.drumInline));


  /* ---- vẽ 4 cánh bao lì xì (mặt trong kem nhũ · mặt ngoài đỏ viền vàng) ---- */
  const FLAP_SHAPES = {
    left:   ['0 0 100 300', 'M100 0 L100 300 L20 291 Q3 288 3 270 L3 30 Q3 12 20 9 Z'],
    right:  ['0 0 100 300', 'M0 0 L0 300 L80 291 Q97 288 97 270 L97 30 Q97 12 80 9 Z'],
    bottom: ['0 0 200 160', 'M0 0 H200 L197 92 Q193 152 150 157 L50 157 Q7 152 3 92 Z'],
    top:    ['0 0 200 116', 'M0 116 H200 V88 Q200 72 186 62 L114 10 Q100 0 86 10 L14 62 Q0 72 0 88 Z']
  };
  $$('.f-flap').forEach(f => {
    const [vb, d] = FLAP_SHAPES[f.dataset.flap];
    f.innerHTML = `<svg viewBox="${vb}" preserveAspectRatio="none">
      <g class="fi"><path d="${d}" fill="url(#gFoldIn)"/><path d="${d}" fill="url(#pFoil)"/>
        <path d="${d}" fill="none" stroke="#C59B27" stroke-width="1" stroke-opacity=".7" vector-effect="non-scaling-stroke"/></g>
      <g class="fo"><path d="${d}" fill="url(#gFoldRed)"/>
        <path d="${d}" fill="none" stroke="#E5C976" stroke-width="1.6" vector-effect="non-scaling-stroke"/></g>
      <path class="fs" d="${d}"/><path class="fh" d="${d}" fill="url(#gFlapHL)"/></svg>`;
  });

  /* ---- vẽ đôi bàn tay: tay nắm mép phong bao + tay đỡ phía dưới ---- */
  function handSet(c) {
    const cap = (x, y, w, h, r) => `<rect x="${x}" y="${y - h / 2}" width="${w}" height="${h}" rx="${h / 2}" transform="rotate(${r} ${x} ${y})" fill="${c.skin}" stroke="${c.line}" stroke-width="1.3"/>`;
    const at = (x, y, r, inner) => `<g transform="translate(${x} ${y}) rotate(${r})">${inner}</g>`;
    // tay đỡ: lòng bàn tay ngửa, các ngón duỗi về phía trước
    const support = [[15, 38], [7, 46], [-2, 51], [-11, 46]].map(([y, w]) => cap(38, y, w, 10, 2)).join('')
      + `<path d="M-2 -17 C16 -23 38 -23 50 -17 C55 -6 55 10 50 21 C34 25 14 25 -2 21 Z" fill="${c.skin}" stroke="${c.line}" stroke-width="1.3"/>`
      + `<path d="M12 4 C22 8 34 8 44 3" fill="none" stroke="${c.line}" stroke-width="1" opacity=".55"/>`
      + cap(24, -16, 30, 12, -58);
    // tay nắm: mu bàn tay, các ngón vòng ra sau phong bao
    const gripBack = [[12, 36], [3, 44], [-6, 46], [-15, 42]].map(([y, w]) => cap(44, y, w, 10, 4)).join('')
      + `<path d="M-2 -21 C16 -27 40 -27 54 -19 C59 -6 59 10 54 21 C36 26 14 26 -2 21 Z" fill="${c.skin}" stroke="${c.line}" stroke-width="1.3"/>`
      + `<path d="M50 -17 q6 4 0 8 M52 -7 q6 4 0 8 M52 3 q6 4 0 8" fill="none" stroke="${c.line}" stroke-width="1" opacity=".55"/>`;
    // ngón cái đặt lên mặt phong bao (có móng)
    const thumb = cap(36, -12, 52, 17, -16)
      + `<ellipse cx="78" cy="-24" rx="7" ry="5" transform="rotate(-16 78 -24)" fill="${c.nail}" stroke="${c.line}" stroke-width=".8"/>`
      + `<path d="M58 -14 q4 -5 2 -10" fill="none" stroke="${c.line}" stroke-width="1" opacity=".5"/>`;
    const dy = c.dy || 0;
    const sleeve = `<path d="M-90 ${164 + dy} C40 154 170 164 262 ${174 + dy} L272 ${308 + dy} C170 314 50 318 -90 ${322 + dy} Z" fill="${c.sleeve}"/>
      <path d="M-90 ${242 + dy} C60 238 180 ${240 + dy} 266 ${240 + dy}" fill="none" stroke="${c.fold}" stroke-width="2" opacity=".7"/>
      ${c.motif}
      <path d="M250 ${174 + dy} L276 ${176 + dy} L278 ${230 + dy} L252 ${232 + dy} Z M252 ${252 + dy} L278 ${254 + dy} L281 ${310 + dy} L255 ${312 + dy} Z" fill="${c.cuff}"/>`;
    return {
      back: sleeve + at(274, 276 + dy, -6, support) + at(274, 200 + dy, -3, gripBack),
      front: at(274, 200 + dy, -3, thumb)
    };
  }
  const G = handSet({ skin:'#E9B48C', line:'#A86B45', nail:'#F7D9C4', sleeve:'#9E1B1B', fold:'#6E0F0F', cuff:'#C59B27',
    motif:'<g color="#E5C976" opacity=".55"><use href="#s-blossom" x="30" y="196" width="22" height="22"/><use href="#s-blossom" x="120" y="262" width="18" height="18"/><use href="#s-blossom" x="196" y="200" width="16" height="16"/><use href="#s-blossom" x="60" y="276" width="14" height="14"/></g>' });
  const R = handSet({ skin:'#F4CFA9', line:'#B97E59', nail:'#FBE6D6', sleeve:'#2E5B6B', fold:'#1E3E4A', cuff:'#E5C976', dy:6,
    motif:'<g color="#E5C976" opacity=".5"><use href="#s-cloud" x="30" y="200" width="44" height="28"/><use href="#s-cloud" x="150" y="268" width="38" height="24"/></g>' });
  const mirror = s => `<g transform="translate(800 0) scale(-1 1)">${s}</g>`;
  $('#giver').innerHTML = G.back;  $('#giverThumb').innerHTML = G.front;
  $('#receiver').innerHTML = mirror(R.back); $('#receiverThumb').innerHTML = mirror(R.front);

  /* ===================================================
     1. LOGO – lấy từ #shopLogo gán cho mọi [data-shop-logo]
     =================================================== */
  const ORIGINAL_LOGO = $('#shopLogo').getAttribute('src');
  const LOGO_KEY = 'tiemnho-logo-preview';
  const applyLogo = src => $$('[data-shop-logo]').forEach(img => img.src = src);
  let saved = null; try { saved = localStorage.getItem(LOGO_KEY); } catch (e) {}
  applyLogo(saved || ORIGINAL_LOGO);

  /* ===================================================
     2. HEADER · MENU · REVEAL · ĐỔI MÀU NỀN
     =================================================== */

  const revealIO = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); revealIO.unobserve(e.target); } }),
    { threshold: .06, rootMargin: '0px 0px -4% 0px' });
  $$('.reveal').forEach(el => revealIO.observe(el));

  const sectionIO = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    const s = e.target;
    document.documentElement.style.setProperty('--bg', s.dataset.bg);
    document.body.classList.toggle('theme-dark', s.dataset.theme === 'dark');
    document.dispatchEvent(new CustomEvent('section:change', { detail: { id: s.id, theme: s.dataset.theme || 'light' } }));
  }), { rootMargin: '-48% 0px -48% 0px' });
  $$('section[data-bg]').forEach(s => sectionIO.observe(s));

  const drumZone = $('#drumZone');
  const sizeDrum = () => drumZone.style.setProperty('--dz', drumZone.offsetWidth + 'px');
  sizeDrum();
  addEventListener('load', () => requestAnimationFrame(() => document.body.classList.add('loaded')));
  setTimeout(() => document.body.classList.add('loaded'), 1500);

  /* ===================================================
     3. HÀNH TRÌNH 4 CẢNH – điều khiển bằng thanh cuộn
     =================================================== */
  const story = $('#hanh-trinh');
  const scenes = $$('.scene', story);
  const foldStage = $('#foldStage'), foldGroup = $('#foldGroup'), foldGlow = $('#foldGlow');
  const flaps = Object.fromEntries($$('.f-flap').map(f => [f.dataset.flap, f]));
  const seal = $('#fSeal'), stamp = $('#doneStamp');
  const steps = $$('#steps li');
  const giver = $('#giver'), receiver = $('#receiver'), giftEnv = $('#giftEnv');
  const giverThumb = $('#giverThumb'), receiverThumb = $('#receiverThumb'), giftGlow = $('#giftGlow');
  const meanings = $$('.meaning');
  const N = scenes.length;

  // thanh chuyển cảnh
  const bar = $('#sceneBar'), track = $('#trackPath'), fill = $('#trackFill'), goat = $('#barGoat');
  const LABELS = ['Khởi Xuân', 'Gấp Bao', 'Hoàn Thành', 'Trao Lộc'];
  const trackLen = track.getTotalLength();
  fill.style.strokeDasharray = trackLen; fill.style.strokeDashoffset = trackLen;
  const stationBox = $('#stations');
  const stations = LABELS.map((label, k) => {
    const b = document.createElement('button');
    b.className = 'station'; b.type = 'button';
    b.innerHTML = `<i></i><span>${label}</span>`;
    b.setAttribute('aria-label', 'Chuyển tới cảnh ' + (k + 1) + ': ' + label);
    b.addEventListener('click', () => scrollToScene(k));
    stationBox.appendChild(b);
    return b;
  });
  function placeStations() {
    const w = bar.offsetWidth, h = 62;
    stations.forEach((b, k) => {
      const pt = track.getPointAtLength(trackLen * k / (N - 1));
      b.style.left = (pt.x / 1000 * w) + 'px'; b.style.top = (pt.y / 62 * h) + 'px';
    });
  }
  function scrollDist() { return story.offsetHeight - innerHeight; }
  function scrollToScene(k) {
    const y = story.offsetTop + scrollDist() * (k + .5) / N;
    window.scrollTo({ top: k === 0 ? story.offsetTop : y, behavior: 'smooth' });
  }

  let target = 0, cur = 0, lastPos = 0, raf = null, walkTimer;
  function readScroll() {
    const d = scrollDist();
    target = clamp((scrollY - story.offsetTop) / d);
    const inStory = scrollY < story.offsetTop + story.offsetHeight - innerHeight * .6;
    bar.classList.toggle('hide', !inStory);
    if (!raf) raf = requestAnimationFrame(tick);
  }
  function tick() {
    cur += (target - cur) * (reduceMotion ? 1 : .12);
    if (Math.abs(target - cur) < .0004) cur = target;
    render(cur);
    raf = Math.abs(target - cur) > 0 ? requestAnimationFrame(tick) : null;
  }

  const setFlap = (el, axis, deg, z) => {
    const a = Math.abs(deg), s = Math.sin(a * Math.PI / 180);
    el.style.transform = `translateZ(${z}px) rotate${axis}(${deg}deg)`;
    el.classList.toggle('flipped', a > 90);
    el.style.setProperty('--shade', (s * .22).toFixed(3));
    el.style.setProperty('--hl', (a > 90 ? s * 1.1 : s * .35).toFixed(3));     // ánh sáng lướt trên giấy
  };
  // gấp "dứt khoát": tăng tốc rồi nảy nhẹ khi áp xuống (không xuyên qua thân bao)
  const foldAngle = t => t <= 0 ? 0 : t < .8 ? 180 * (1 - Math.cos(Math.PI / 2 * (t / .8))) : 180 - 12 * Math.sin(Math.PI * (t - .8) / .2) * (1 - (t - .8) / .2 * .6);
  const foldFloat = $('#foldFloat'), fShine = $('#fShine'), sealRings = $$('.seal-ring'), foldRays = $('#foldRays');
  const ffFoil = $('#ffFoil'), foldShadow = $('#foldShadow');
  const fx = { landed: [false, false, false], sealed: false, front: false };
  let mx = 0, my = 0;
  const replay = (el, cls) => { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); };
  function thud() { if (!reduceMotion) replay(foldFloat, 'thud'); }
  function dustBurst(count, spread) {
    if (reduceMotion) return;
    const sr = foldStage.getBoundingClientRect(), r = seal.getBoundingClientRect();
    const cx = r.left - sr.left + r.width / 2, cy = r.top - sr.top + r.height / 2;
    for (let k = 0; k < count; k++) {
      const d = document.createElement('i'); d.className = 'gold-dust'; foldStage.appendChild(d);
      const a = Math.random() * Math.PI * 2, dist = spread * (.4 + Math.random() * .8);
      d.animate([{ transform:`translate(${cx}px,${cy}px) scale(1)`, opacity:1 },
                 { transform:`translate(${cx + Math.cos(a) * dist}px,${cy + Math.sin(a) * dist - 30}px) scale(${.3 + Math.random()})`, opacity:0 }],
        { duration: 900 + Math.random() * 900, easing:'cubic-bezier(.15,.7,.3,1)', fill:'forwards' }).finished.then(() => d.remove());
    }
  }
  addEventListener('pointermove', e => {
    mx = e.clientX / innerWidth * 2 - 1; my = e.clientY / innerHeight * 2 - 1;
    if (fx.front && !raf) raf = requestAnimationFrame(tick);
  }, { passive: true });

  function render(p) {
    // --- độ hiện của từng cảnh (mờ dần + trượt nhẹ) ---
    scenes.forEach((sc, k) => {
      const a = k / N, b = (k + 1) / N, fw = .035;
      let v = k === 0 ? 1 - range(p, b - fw, b + fw * .5)
            : k === N - 1 ? range(p, a - fw * .5, a + fw)
            : Math.min(range(p, a - fw * .5, a + fw), 1 - range(p, b - fw, b + fw * .5));
      v = smooth(v);
      const dir = p < (a + b) / 2 ? 1 : -1;
      sc.style.opacity = v.toFixed(3);
      sc.style.transform = k === 0
        ? `scale(${(1 - (1 - v) * .08).toFixed(4)})` : `translateY(${((1 - v) * 26 * dir).toFixed(1)}px)`;
      sc.style.filter = v < .98 ? `blur(${((1 - v) * 6).toFixed(1)}px)` : '';
      sc.classList.toggle('on', v > .5);
    });

    // --- bao lì xì 3D: hiện ở cảnh 2 & 3 ---
    const vis = smooth(Math.min(range(p, .215, .27), 1 - range(p, .735, .77)));
    foldStage.style.opacity = vis.toFixed(3);
    const f = range(p, .27, .47);                                   // tiến trình gấp
    const fs = range(f, 0, .32), fb = range(f, .36, .64), ft = range(f, .68, .94);
    setFlap(flaps.left, 'Y', foldAngle(range(fs, 0, .92)), 1);
    setFlap(flaps.right, 'Y', -foldAngle(range(fs, .08, 1)), 2);
    setFlap(flaps.bottom, 'X', foldAngle(fb), 3);
    setFlap(flaps.top, 'X', -foldAngle(ft), 4);
    [fs, fb, ft].forEach((s, i) => {                       // tiếng "áp" nhẹ khi mỗi cánh chạm thân bao
      const now = s >= .8;
      if (now && !fx.landed[i] && target >= cur) thud();
      fx.landed[i] = now;
    });
    const sealed = f > .97;                                  // niêm phong: dấu ấn + sóng vàng + bụi nhũ + vệt sáng
    if (sealed && !fx.sealed) {
      seal.classList.add('show');
      sealRings.forEach(r => replay(r, 'go'));
      replay(fShine, 'go');
      setTimeout(() => dustBurst(26, 120), 380);
    } else if (!sealed && fx.sealed) { seal.classList.remove('show'); sealRings.forEach(r => r.classList.remove('go')); fShine.classList.remove('go'); }
    fx.sealed = sealed;
    const flip = smooth(range(p, .5, .58));                         // lật ra mặt trước
    const front = flip > .9;
    if (front && !fx.front) setTimeout(() => dustBurst(34, 170), 150);
    fx.front = front;
    foldStage.classList.toggle('is-front', front && p < .74);
    foldRays.style.opacity = (flip * .9).toFixed(3);
    ffFoil.style.setProperty('--foil', (20 + mx * 40 + flip * 30).toFixed(1) + '%');
    const scale = .92 + flip * .22 + (1 - vis) * .06;
    const tiltX = 12 * (1 - flip) + 4 * flip;
    const rz = -4 * (1 - f) + 3 * flip;
    const lift = (1 - fb) * 8;                                      // căn giữa khi còn mở
    const px = flip * my * -9, py = flip * mx * 12;                // nghiêng theo chuột ở cảnh 3
    foldGroup.style.transform = `translateY(${lift}%) rotateX(${tiltX + px}deg) rotateY(${180 * flip + py}deg) rotateZ(${rz}deg) scale(${scale})`;
    foldShadow.style.transform = `translateX(-50%) scale(${(1 + flip * .25).toFixed(3)})`;
    foldGlow.style.opacity = (flip * .9).toFixed(3);
    steps.forEach((li, i) => {
      const s = [fs, fb, ft][i];
      li.classList.toggle('active', s > 0 && s < 1 || (i === 0 && f === 0));
      li.classList.toggle('done', s >= 1);
    });
    stamp.classList.toggle('show', p > .575 && p < .76);

    // --- cảnh 4: trao – nhận ---
    const t = smooth(range(p, .77, .86));
    const gx = (-340 * (1 - t)).toFixed(1), rx = (340 * (1 - t)).toFixed(1);
    giver.setAttribute('transform', `translate(${gx} 0)`);
    giverThumb.setAttribute('transform', `translate(${gx} 0)`);
    giftEnv.setAttribute('transform', `translate(${gx} ${(-14 * smooth(range(p, .86, .9))).toFixed(1)})`);
    receiver.setAttribute('transform', `translate(${rx} 0)`);
    receiverThumb.setAttribute('transform', `translate(${rx} 0)`);
    giftGlow.style.opacity = smooth(range(p, .85, .9)).toFixed(3);
    meanings.forEach((m, i) => m.classList.toggle('show', p > .86 + i * .016));

    // --- thanh chuyển cảnh + chú dê ---
    const pos = clamp((p * N - .5) / (N - 1));
    fill.style.strokeDashoffset = (trackLen * (1 - pos)).toFixed(1);
    const pt = track.getPointAtLength(trackLen * pos);
    goat.style.left = (pt.x / 1000 * bar.offsetWidth) + 'px';
    goat.style.top = (pt.y / 62 * 62) + 'px';
    if (Math.abs(pos - lastPos) > .0005) {
      goat.classList.add('walking'); goat.classList.toggle('back', pos < lastPos);
      clearTimeout(walkTimer); walkTimer = setTimeout(() => goat.classList.remove('walking'), 180);
    }
    lastPos = pos;
    const active = Math.min(N - 1, Math.floor(p * N));
    stations.forEach((b, k) => b.classList.toggle('active', k === active));
  }

  addEventListener('scroll', readScroll, { passive: true });
  addEventListener('resize', () => { placeStations(); sizeDrum(); readScroll(); });
  placeStations(); readScroll(); cur = target; render(cur);

  /* ===================================================
     4. SẢN PHẨM: tải logo & ảnh thiết kế thật để xem trước
     =================================================== */
  const cards = $$('.card');
  const sel = $('#designTarget');
  cards.forEach((c, i) => {
    const o = document.createElement('option');
    o.value = i; o.textContent = (c.closest('.premium') ? 'Premium' : 'Teen') + ' — ' + c.dataset.name;
    sel.appendChild(o);
    const img = $('.real-design', c);
    if (img.getAttribute('src')) { img.hidden = false; c.classList.add('has-real'); $('.tag', c).textContent = 'Thiết kế chính thức'; }
  });
  function setDesign(card, file) {
    if (!card || !file || !file.type.startsWith('image/')) return;
    const img = $('.real-design', card);
    img.src = URL.createObjectURL(file); img.hidden = false;
    card.classList.add('has-real'); $('.tag', card).textContent = 'Ảnh xem trước';
  }
  $('#designInput').addEventListener('change', e => {
    const start = +sel.value;
    [...e.target.files].forEach((f, k) => setDesign(cards[(start + k) % cards.length], f));
    e.target.value = '';
  });
  $('#logoInput').addEventListener('change', e => {
    const f = e.target.files[0]; if (!f || !f.type.startsWith('image/')) return;
    const r = new FileReader();
    r.onload = () => { applyLogo(r.result); try { localStorage.setItem(LOGO_KEY, r.result); } catch (err) {} };
    r.readAsDataURL(f); e.target.value = '';
  });
  $('#resetPreview').addEventListener('click', () => {
    applyLogo(ORIGINAL_LOGO); try { localStorage.removeItem(LOGO_KEY); } catch (e) {}
    cards.forEach(c => { const img = $('.real-design', c);
      if (img.src.startsWith('blob:')) { URL.revokeObjectURL(img.src); img.removeAttribute('src'); img.hidden = true; c.classList.remove('has-real'); $('.tag', c).textContent = 'Mẫu minh họa'; } });
  });
  cards.forEach(c => {
    const v = $('.visual', c);
    ['dragenter','dragover'].forEach(ev => v.addEventListener(ev, e => { e.preventDefault(); v.classList.add('dragover'); }));
    ['dragleave','drop'].forEach(ev => v.addEventListener(ev, e => { e.preventDefault(); v.classList.remove('dragover'); }));
    v.addEventListener('drop', e => setDesign(c, e.dataTransfer.files[0]));
  });

  /* ===================================================
     5. ĐẾM NGƯỢC MÙNG MỘT TẾT ĐINH MÙI (06/02/2027)
     =================================================== */
  const today = new Date(); today.setHours(0,0,0,0);
  const days = Math.round((new Date(2027, 1, 6) - today) / 864e5);
  if (days > 0) $('#cdDays').textContent = days;
  else if (days > -15) $('#countdown').innerHTML = '<b style="font-size:2.4rem">Chúc Mừng Năm Mới!</b>';
  else $('#countdown').style.display = 'none';
})();
