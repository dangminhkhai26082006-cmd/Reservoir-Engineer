/* =========================================================
   HEADER · THANH ĐIỀU HƯỚNG
   - Viên trượt theo mục đang xem (nhận sự kiện 'section:change' từ main.js)
   - Thu gọn khi cuộn, ẩn khi cuộn xuống, hiện khi cuộn lên
   - Vòng vàng quanh logo = tiến độ đọc trang
   - Menu toàn màn hình trên điện thoại
   - Đếm ngày tới Mùng Một Tết Đinh Mùi (06/02/2027)
   ========================================================= */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  const root = document.documentElement;
  const body = document.body;
  const hd = $('#siteHeader');
  const nav = $('#hdNav');
  const pill = $('.hd-pill', nav);
  const ghost = $('.hd-ghost', nav);
  const ring = $('#hdProgress');
  const burger = $('#menuToggle');
  const menu = $('#mobileMenu');
  const links = $$('a[data-nav]', nav);
  const menuLinks = $$('.mm-nav a[data-nav]');

  /* ---------- 1. viên trượt ---------- */
  function place(el, a, instant) {
    if (instant) el.style.transition = 'none';
    el.style.width = a.offsetWidth + 'px';
    el.style.transform = `translateX(${a.offsetLeft}px)`;
    el.style.opacity = 1;
    if (instant) { void el.offsetWidth; el.style.transition = ''; }
  }

  let current = null;
  function setActive(id) {
    if (id === current) return;
    const first = current === null;
    current = id;
    hd.dataset.section = id;
    [...links, ...menuLinks].forEach(a => {
      const on = a.hash === '#' + id;
      a.classList.toggle('active', on);
      if (on) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current');
    });
    const a = links.find(l => l.hash === '#' + id);
    if (!a) return;
    place(pill, a, first);
    pill.classList.remove('glint'); void pill.offsetWidth; pill.classList.add('glint');
  }

  links.forEach(a => a.addEventListener('pointerenter', () => place(ghost, a)));
  nav.addEventListener('pointerleave', () => { ghost.style.opacity = 0; });

  document.addEventListener('section:change', e => {
    setActive(e.detail.id);
    hd.classList.toggle('is-dark', e.detail.theme === 'dark');
  });

  const replacePill = () => {
    const a = links.find(l => l.classList.contains('active'));
    if (a && a.offsetWidth) place(pill, a, true);
  };
  addEventListener('resize', replacePill);
  if (document.fonts) document.fonts.ready.then(replacePill);

  /* ---------- 2. cuộn: thu gọn · ẩn/hiện · tiến độ ---------- */
  let anchorY = scrollY, ticking = false, holdUntil = 0;
  function onScroll() {
    ticking = false;
    const y = scrollY;
    const max = Math.max(1, root.scrollHeight - innerHeight);
    hd.classList.toggle('is-scrolled', y > 24);
    if (!nav.matches(':hover')) ghost.style.opacity = 0;
    ring.style.strokeDashoffset = (100 * (1 - Math.min(1, y / max))).toFixed(2);

    if (body.classList.contains('nav-open') || performance.now() < holdUntil) { hd.classList.remove('is-hidden'); anchorY = y; return; }
    if (y < 200) { hd.classList.remove('is-hidden'); anchorY = y; return; }
    if (y > anchorY + 12) { hd.classList.add('is-hidden'); anchorY = y; }
    else if (y < anchorY - 12) { hd.classList.remove('is-hidden'); anchorY = y; }
  }
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
  addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && e.clientY < 90) hd.classList.remove('is-hidden'); }, { passive: true });
  hd.addEventListener('focusin', () => hd.classList.remove('is-hidden'));
  onScroll();

  /* ---------- 3. menu điện thoại ---------- */
  function setMenu(open) {
    if (open === body.classList.contains('nav-open')) return;
    const r = burger.getBoundingClientRect();
    menu.style.setProperty('--cx', (r.left + r.width / 2) + 'px');
    menu.style.setProperty('--cy', (r.top + r.height / 2) + 'px');
    body.classList.toggle('nav-open', open);
    root.classList.toggle('nav-lock', open);
    burger.setAttribute('aria-expanded', open);
    burger.setAttribute('aria-label', open ? 'Đóng menu' : 'Mở menu');
    menu.setAttribute('aria-hidden', !open);
    menu.inert = !open;
    if (open) { hd.classList.remove('is-hidden'); setTimeout(() => menuLinks[0] && menuLinks[0].focus({ preventScroll: true }), 400); }
  }
  menu.inert = true;
  burger.addEventListener('click', () => setMenu(!body.classList.contains('nav-open')));
  // bấm menu → giữ header hiện trong lúc trang trượt tới phần cần xem
  $$('[data-nav]').forEach(a => a.addEventListener('click', () => { holdUntil = performance.now() + 1600; setMenu(false); }));
  addEventListener('keydown', e => { if (e.key === 'Escape' && body.classList.contains('nav-open')) { setMenu(false); burger.focus(); } });
  matchMedia('(min-width: 981px)').addEventListener('change', e => { if (e.matches) setMenu(false); replacePill(); });

  /* ---------- 4. đếm ngày tới Tết ---------- */
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const days = Math.round((new Date(2027, 1, 6) - today) / 864e5);
  if (days > 0) {
    $$('[data-days]').forEach(b => { b.textContent = days; });
  } else {
    const chip = $('.hd-cta-days'); if (chip) chip.hidden = true;
    const p = $('.mm-foot p'); if (p) p.textContent = 'Chúc Mừng Năm Mới Đinh Mùi!';
  }
})();
