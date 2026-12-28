(() => {
  'use strict';

  const KINDS = {
    artist: 'Artist', community: 'Community', event: 'Event', map: 'Map',
    media: 'Media', organization: 'Organization', resource: 'Resource'
  };
  const SOURCES = {
    'existing-directory': 'Existing public directory',
    'master-spreadsheet': 'Master organization list',
    'airtable-directory': 'Airtable Social Justice Directory',
    'election-curation': 'Reviewed election resources',
    'community-submissions': 'Community submissions (Dec 2026)'
  };
  const DOMAINS = [
    'Arts, Culture & Media', 'Community & Place', 'Economy, Ownership & Labor',
    'Education & Learning', 'Environment, Energy & Ecology',
    'Facilitation, Process & Dialogue', 'Food & Agriculture',
    'Governance, Democracy & Decision-Making', 'Health, Care & Healing',
    'Justice, Safety & Accountability', 'Land & Housing',
    'Movement-Building & Organizing', 'Technology & Digital Infrastructure'
  ];
  const LENSES = ['Environmental', 'Political', 'Social', 'Economic', 'Well-being'];
  const NON_STATES = new Set(['Global', 'International']);
  const PAGE = 24;
  const FOCUS = {
    'federal-interference-guide': { file: 'media/federal-interference.webp', alt: 'Guide header with Brennan Center and Protect Democracy logos.', credit: 'Document header · Brennan Center & Protect Democracy' },
    'community-resilience': { file: 'media/community-logos.webp', alt: 'Protect Democracy and Over Zero publisher logos.', credit: 'Publisher logos · Protect Democracy & Over Zero' },
    'election-risk-map': { file: 'media/election-risk-map.webp', alt: 'Voting Rights Lab 2026 Election Risk Heat Map preview.', credit: 'Official preview · Voting Rights Lab' }
  };

  const $ = (id) => document.getElementById(id);
  const state = {
    entries: [], q: '', lens: '', domain: '', source: '', kind: '', country: '',
    region: '', state: '', sort: 'atlas', imagesOnly: false, mappedOnly: false,
    view: 'cards', page: 1, savedOnly: false
  };
  let map = null;
  let here = null;

  const saved = () => {
    try { return new Set(JSON.parse(localStorage.getItem('cn-saved') || '[]')); }
    catch { return new Set(); }
  };
  const writeSaved = (set) => localStorage.setItem('cn-saved', JSON.stringify([...set]));

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function hasImage(entry) {
    return Boolean(entry.image || entry.imageUrl);
  }
  function imageSrc(entry) {
    return entry.image || entry.imageUrl || '';
  }
  function place(entry) {
    return [entry.city, entry.state, entry.country].filter(Boolean).join(', ');
  }
  function haystack(entry) {
    return [
      entry.name, entry.summary, entry.city, entry.state, entry.region, entry.country,
      entry.neighborhood, entry.publisher, ...(entry.topics || []), ...(entry.domains || []),
      ...(entry.lenses || []), ...(entry.roles || []), ...(entry.offerings || [])
    ].join(' ').toLocaleLowerCase();
  }
  function matches(entry) {
    if (state.savedOnly && !saved().has(entry.slug)) return false;
    if (state.lens && !(entry.lenses || []).includes(state.lens)) return false;
    if (state.domain && !(entry.domains || []).includes(state.domain)) return false;
    if (state.source && !(entry.sources || []).includes(state.source)) return false;
    if (state.kind && entry.kind !== state.kind) return false;
    if (state.country && entry.country !== state.country) return false;
    if (state.region && entry.region !== state.region) return false;
    if (state.state && entry.state !== state.state) return false;
    if (state.imagesOnly && !hasImage(entry)) return false;
    if (state.mappedOnly && !(Number.isFinite(entry.latitude) && Number.isFinite(entry.longitude))) return false;
    const q = state.q.trim().toLocaleLowerCase();
    if (!q) return true;
    return q.split(/\s+/).every((word) => haystack(entry).includes(word));
  }
  function distanceKm(entry) {
    if (!here || !Number.isFinite(entry.latitude)) return Infinity;
    const toRad = (n) => n * Math.PI / 180;
    const dLat = toRad(entry.latitude - here.lat);
    const dLon = toRad(entry.longitude - here.lon);
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(here.lat)) * Math.cos(toRad(entry.latitude)) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }
  function selected() {
    const items = state.entries.filter(matches);
    items.sort((a, b) => {
      if (state.sort === 'az') return a.name.localeCompare(b.name);
      if (state.sort === 'newest') return b.addedAt.localeCompare(a.addedAt) || a.name.localeCompare(b.name);
      if (state.sort === 'near') return distanceKm(a) - distanceKm(b) || a.name.localeCompare(b.name);
      const imageDelta = Number(hasImage(b)) - Number(hasImage(a));
      if (imageDelta) return imageDelta;
      return b.addedAt.localeCompare(a.addedAt) || a.name.localeCompare(b.name);
    });
    return items;
  }

  function art(entry) {
    const box = el('div', 'art');
    const fallback = el('span', 'fallback', entry.name.split(/\s+/).slice(0, 2).map((w) => w[0] || '').join('').toUpperCase());
    box.append(fallback);
    const src = imageSrc(entry);
    if (src) {
      const img = el('img');
      img.src = src;
      img.alt = '';
      img.loading = 'lazy';
      img.referrerPolicy = 'no-referrer';
      img.addEventListener('load', () => { fallback.hidden = true; });
      img.addEventListener('error', () => { img.remove(); fallback.hidden = false; });
      box.append(img);
    }
    return box;
  }

  function card(entry) {
    const node = el('article', 'card');
    node.append(art(entry));
    const body = el('div', 'body');
    body.append(el('p', 'kind', KINDS[entry.kind] || entry.kind));
    const h = el('h3');
    const a = el('a', '', entry.name);
    a.href = '#/directory/' + encodeURIComponent(entry.slug);
    h.append(a);
    body.append(h);
    if (entry.summary) body.append(el('p', 'summary', entry.summary));
    const loc = place(entry);
    if (loc) body.append(el('p', 'meta', loc));
    if (state.sort === 'near' && Number.isFinite(distanceKm(entry)) && distanceKm(entry) !== Infinity) {
      body.append(el('p', 'meta', Math.round(distanceKm(entry)) + ' km away · approximate'));
    }
    const actions = el('div', 'card-actions');
    const save = el('button', 'ghost', saved().has(entry.slug) ? 'Saved' : 'Save');
    save.type = 'button';
    save.setAttribute('aria-pressed', String(saved().has(entry.slug)));
    save.addEventListener('click', () => {
      const set = saved();
      if (set.has(entry.slug)) set.delete(entry.slug); else set.add(entry.slug);
      writeSaved(set);
      save.textContent = set.has(entry.slug) ? 'Saved' : 'Save';
      save.setAttribute('aria-pressed', String(set.has(entry.slug)));
    });
    actions.append(save);
    body.append(actions);
    node.append(body);
    return node;
  }

  function fillSelect(id, values) {
    const select = $(id);
    const current = state[id];
    const first = select.options[0];
    select.replaceChildren(first);
    [...new Set(values.filter(Boolean))].sort((a, b) => a.localeCompare(b)).forEach((value) => {
      select.add(new Option(value, value));
    });
    select.value = current;
  }

  function renderLenses() {
    const buttons = ['', ...LENSES].map((lens) => {
      const button = el('button', 'lens');
      button.type = 'button';
      const count = state.entries.filter((e) => !lens || (e.lenses || []).includes(lens)).length;
      button.append(el('span', '', lens || 'All'), el('b', '', String(count)));
      button.setAttribute('aria-pressed', String(state.lens === lens));
      button.addEventListener('click', () => {
        state.lens = lens;
        state.page = 1;
        syncUrl();
        render();
        $('directory').scrollIntoView({ behavior: 'smooth' });
      });
      return button;
    });
    $('lenses').replaceChildren(...buttons);
  }

  function renderChips() {
    const chips = [];
    const add = (label, clear) => {
      const chip = el('button', 'chip', label + ' ×');
      chip.type = 'button';
      chip.addEventListener('click', () => { clear(); state.page = 1; syncUrl(); render(); });
      chips.push(chip);
    };
    if (state.q) add('Search: ' + state.q, () => { state.q = ''; $('q').value = ''; });
    if (state.lens) add(state.lens, () => { state.lens = ''; });
    if (state.domain) add(state.domain, () => { state.domain = ''; $('domain').value = ''; });
    if (state.source) add(SOURCES[state.source] || state.source, () => { state.source = ''; $('source').value = ''; });
    if (state.kind) add(KINDS[state.kind] || state.kind, () => { state.kind = ''; $('kind').value = ''; });
    if (state.country) add(state.country, () => { state.country = ''; $('country').value = ''; });
    if (state.region) add(state.region, () => { state.region = ''; $('region').value = ''; });
    if (state.state) add(state.state, () => { state.state = ''; $('state').value = ''; });
    $('chips').replaceChildren(...chips);
    $('clear').hidden = chips.length === 0 && !state.imagesOnly && !state.mappedOnly;
  }

  function renderMap(items) {
    const geo = items.filter((e) => Number.isFinite(e.latitude) && Number.isFinite(e.longitude));
    const wrap = el('div', 'map-wrap');
    const note = el('p', 'fine', geo.length + ' of ' + items.length + ' matching entries have approximate coordinates. Positions are city-level, not street addresses.');
    const canvas = el('div', 'map');
    canvas.setAttribute('role', 'region');
    canvas.setAttribute('aria-label', 'Map of matching entries');
    wrap.append(note, canvas);
    requestAnimationFrame(() => {
      if (!canvas.isConnected || !window.L) return;
      map = L.map(canvas, { minZoom: 2 }).setView([39, -96], 4);
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      }).addTo(map);
      const groups = new Map();
      geo.forEach((entry) => {
        const key = entry.latitude.toFixed(4) + ',' + entry.longitude.toFixed(4);
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(entry);
      });
      groups.forEach((entries) => {
        const icon = L.divIcon({
          className: 'marker' + (entries.length > 1 ? ' cluster' : ''),
          html: '<span>' + (entries.length > 1 ? entries.length : '') + '</span>',
          iconSize: [entries.length > 1 ? 28 : 14, entries.length > 1 ? 28 : 14]
        });
        const marker = L.marker([entries[0].latitude, entries[0].longitude], { icon, title: entries.length > 1 ? entries.length + ' entries' : entries[0].name });
        const box = el('div');
        entries.slice(0, 8).forEach((entry) => {
          const link = el('a', '', entry.name);
          link.href = '#/directory/' + encodeURIComponent(entry.slug);
          box.append(link, el('br'));
        });
        if (entries.length > 8) box.append(el('span', '', '+' + (entries.length - 8) + ' more'));
        marker.bindPopup(box);
        marker.addTo(map);
      });
      map.invalidateSize();
    });
    return wrap;
  }

  function renderResults() {
    if (map) { map.remove(); map = null; }
    const items = selected();
    $('count').textContent = items.length + (items.length === 1 ? ' entry' : ' entries');
    $('results').className = 'results ' + state.view;
    $('results').replaceChildren();
    $('pager').replaceChildren();
    renderChips();
    if (!items.length) {
      const empty = el('div', 'empty');
      empty.append(el('h3', '', 'No entries match'), el('p', '', 'Try a broader search or clear the filters.'));
      $('results').append(empty);
      return;
    }
    if (state.view === 'map') {
      $('results').append(renderMap(items));
      return;
    }
    const pages = Math.ceil(items.length / PAGE);
    state.page = Math.min(Math.max(1, state.page), pages);
    $('results').append(...items.slice((state.page - 1) * PAGE, state.page * PAGE).map(card));
    if (pages > 1) {
      const prev = el('button', '', 'Previous');
      const next = el('button', '', 'Next');
      prev.disabled = state.page === 1;
      next.disabled = state.page === pages;
      prev.addEventListener('click', () => { state.page -= 1; syncUrl(); renderResults(); $('directory').scrollIntoView(); });
      next.addEventListener('click', () => { state.page += 1; syncUrl(); renderResults(); $('directory').scrollIntoView(); });
      $('pager').append(prev, el('span', '', 'Page ' + state.page + ' of ' + pages), next);
    }
  }

  function renderFocus() {
    const items = state.entries.filter((e) => e.election === true);
    $('focus').hidden = !items.length;
    $('focus-count').textContent = items.length + ' highlighted resources';
    $('focus-list').replaceChildren(...items.map((entry) => {
      const node = el('article', 'focus-card');
      const preview = FOCUS[entry.slug];
      if (preview) {
        const img = el('img');
        img.src = preview.file;
        img.alt = preview.alt;
        node.append(img);
      }
      const body = el('div', 'body');
      body.append(el('p', 'kind', 'Public resource'));
      const h = el('h3');
      const a = el('a', '', entry.name);
      a.href = '#/directory/' + encodeURIComponent(entry.slug);
      h.append(a);
      body.append(h);
      if (entry.summary) body.append(el('p', 'summary', entry.summary));
      if (entry.publisher) body.append(el('p', 'meta', entry.publisher));
      if (preview) body.append(el('p', 'fine', preview.credit));
      if (entry.note) body.append(el('p', 'fine', entry.note));
      node.append(body);
      return node;
    }));
  }

  function renderUpcoming() {
    const now = Date.now();
    const items = state.entries.filter((e) => e.startsAt && Date.parse(e.endsAt || e.startsAt) >= now)
      .sort((a, b) => a.startsAt.localeCompare(b.startsAt));
    $('upcoming').hidden = !items.length;
    $('upcoming-list').replaceChildren(...items.map((entry) => {
      const p = el('p');
      const a = el('a', '', entry.name);
      a.href = '#/directory/' + encodeURIComponent(entry.slug);
      p.append(a, document.createTextNode(' · ' + entry.startsAt.slice(0, 10) + (place(entry) ? ' · ' + place(entry) : '')));
      return p;
    }));
  }

  function related(entry) {
    return state.entries.filter((other) => other.slug !== entry.slug && (
      (entry.city && other.city === entry.city) ||
      (entry.domains || []).some((d) => (other.domains || []).includes(d))
    )).sort((a, b) => Number(hasImage(b)) - Number(hasImage(a)) || b.addedAt.localeCompare(a.addedAt)).slice(0, 4);
  }

  function renderDetail(slug) {
    const entry = state.entries.find((e) => e.slug === slug);
    show('detail');
    $('detail').replaceChildren();
    const back = el('a', '', 'Back to directory');
    back.href = '#/directory';
    $('detail').append(back);
    if (!entry) {
      $('detail').append(el('h1', '', 'Entry not found'));
      return;
    }
    const head = el('div', 'detail-head');
    const text = el('div');
    text.append(el('p', 'kicker', (KINDS[entry.kind] || entry.kind) + (entry.entityType ? ' · ' + entry.entityType : '')));
    text.append(el('h1', '', entry.name));
    head.append(text);
    const src = imageSrc(entry);
    if (src) {
      const img = el('img', 'detail-art');
      img.src = src;
      img.alt = entry.name;
      img.referrerPolicy = 'no-referrer';
      img.addEventListener('error', () => img.remove());
      head.append(img);
    }
    $('detail').append(head);
    if (entry.summary) $('detail').append(el('p', 'lead', entry.summary));
    if (entry.summaryAttribution) $('detail').append(el('p', 'fine', entry.summaryAttribution));
    if (entry.publisher) $('detail').append(el('p', '', entry.publisher));
    if (entry.note) $('detail').append(el('p', 'note', entry.note));
    const meta = el('p', 'meta', [place(entry), entry.addedAt ? 'Added ' + entry.addedAt : ''].filter(Boolean).join(' · '));
    $('detail').append(meta);
    if (entry.domains && entry.domains.length) $('detail').append(el('p', '', entry.domains.join(' · ')));
    if (entry.roles && entry.roles.length) {
      $('detail').append(el('p', 'kicker', 'Roles and offerings'));
      const chips = el('div', 'chips');
      entry.roles.forEach((role) => chips.append(el('span', 'chip', role)));
      $('detail').append(chips);
    }
    if (entry.websiteUrl) {
      const site = el('a', '', 'Open public page');
      site.href = entry.websiteUrl;
      site.target = '_blank';
      site.rel = 'noopener noreferrer';
      $('detail').append(site);
    }
    const save = el('button', 'ghost', saved().has(entry.slug) ? 'Saved on this device' : 'Save on this device');
    save.type = 'button';
    save.addEventListener('click', () => {
      const set = saved();
      if (set.has(entry.slug)) set.delete(entry.slug); else set.add(entry.slug);
      writeSaved(set);
      save.textContent = set.has(entry.slug) ? 'Saved on this device' : 'Save on this device';
    });
    $('detail').append(save);
    const rel = related(entry);
    if (rel.length) {
      $('detail').append(el('h2', '', 'Related entries'));
      const grid = el('div', 'results cards');
      rel.forEach((item) => grid.append(card(item)));
      $('detail').append(grid);
    }
    document.title = entry.name + ' — Collective Now';
  }

  function show(which) {
    ['hero', 'focus', 'upcoming', 'directory', 'detail', 'saved', 'guide', 'architecture'].forEach((id) => {
      $(id).hidden = id !== which && !(which === 'home' && (id === 'hero' || id === 'focus' || id === 'upcoming' || id === 'directory'));
    });
    if (which === 'home' || which === 'directory') {
      $('hero').hidden = false;
      $('directory').hidden = false;
      renderFocus();
      renderUpcoming();
    }
  }

  function route() {
    const hash = location.hash || '#/';
    const path = hash.split('?')[0];
    state.savedOnly = path === '#/saved';
    document.querySelectorAll('nav a').forEach((a) => a.removeAttribute('aria-current'));
    const current = document.querySelector('nav a[href="' + path + '"]');
    if (current) current.setAttribute('aria-current', 'page');
    const detail = path.match(/^#\/directory\/([^/]+)$/);
    if (detail) { renderDetail(decodeURIComponent(detail[1])); return; }
    if (path === '#/saved') {
      show('saved');
      const items = state.entries.filter((e) => saved().has(e.slug));
      $('saved-list').replaceChildren(...(items.length ? items.map(card) : [el('p', 'empty', 'No saved entries yet.')]));
      document.title = 'Saved — Collective Now';
      return;
    }
    if (path === '#/guide') { show('guide'); document.title = 'Guide — Collective Now'; return; }
    if (path === '#/architecture') { show('architecture'); document.title = 'Architecture — Collective Now'; return; }
    show(path === '#/directory' ? 'directory' : 'home');
    document.title = 'Collective Now — Atlas';
    renderLenses();
    renderResults();
    if (path === '#/directory') $('directory').scrollIntoView();
  }

  function readUrl() {
    const params = new URLSearchParams((location.hash.split('?')[1] || ''));
    state.q = params.get('q') || '';
    state.lens = params.get('lens') || '';
    state.domain = params.get('domain') || '';
    state.source = params.get('source') || '';
    state.kind = params.get('kind') || '';
    state.country = params.get('country') || '';
    state.region = params.get('region') || '';
    state.state = params.get('state') || '';
    state.sort = params.get('sort') || 'atlas';
    state.view = params.get('view') || 'cards';
    state.page = Number(params.get('page') || 1);
    state.imagesOnly = params.get('images') === '1';
    state.mappedOnly = params.get('mapped') === '1';
    $('q').value = state.q;
    ['domain', 'source', 'kind', 'country', 'region', 'state', 'sort'].forEach((id) => { $(id).value = state[id]; });
    $('images-only').checked = state.imagesOnly;
    $('mapped-only').checked = state.mappedOnly;
    document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === state.view)));
  }

  function syncUrl() {
    const path = (location.hash.split('?')[0] || '#/');
    if (path.startsWith('#/directory/')) return;
    const params = new URLSearchParams();
    if (state.q) params.set('q', state.q);
    ['lens', 'domain', 'source', 'kind', 'country', 'region', 'state'].forEach((key) => { if (state[key]) params.set(key, state[key]); });
    if (state.sort !== 'atlas') params.set('sort', state.sort);
    if (state.view !== 'cards') params.set('view', state.view);
    if (state.page > 1) params.set('page', String(state.page));
    if (state.imagesOnly) params.set('images', '1');
    if (state.mappedOnly) params.set('mapped', '1');
    const next = path + (params.toString() ? '?' + params.toString() : '');
    if (location.hash !== next) history.replaceState(null, '', next);
  }

  function render() {
    renderLenses();
    renderResults();
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('cn-theme', theme);
    $('theme').textContent = theme === 'dark' ? 'Light' : 'Dark';
    $('theme').setAttribute('aria-pressed', String(theme === 'light'));
    document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#0a0a0a' : '#f7f7f5';
  }

  function setup() {
    applyTheme(document.documentElement.dataset.theme || 'dark');
    $('theme').addEventListener('click', () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'));
    $('search-form').addEventListener('submit', (event) => {
      event.preventDefault();
      state.q = $('q').value;
      state.page = 1;
      syncUrl();
      renderResults();
      $('directory').scrollIntoView({ behavior: 'smooth' });
    });
    $('q').addEventListener('input', () => { state.q = $('q').value; state.page = 1; syncUrl(); renderResults(); });
    ['domain', 'source', 'kind', 'country', 'region', 'state', 'sort'].forEach((id) => {
      $(id).addEventListener('change', () => { state[id] = $(id).value; state.page = 1; syncUrl(); renderResults(); });
    });
    $('images-only').addEventListener('change', () => { state.imagesOnly = $('images-only').checked; state.page = 1; syncUrl(); renderResults(); });
    $('mapped-only').addEventListener('change', () => { state.mappedOnly = $('mapped-only').checked; state.page = 1; syncUrl(); renderResults(); });
    $('clear').addEventListener('click', () => {
      Object.assign(state, { q: '', lens: '', domain: '', source: '', kind: '', country: '', region: '', state: '', imagesOnly: false, mappedOnly: false, page: 1 });
      $('q').value = '';
      ['domain', 'source', 'kind', 'country', 'region', 'state'].forEach((id) => { $(id).value = ''; });
      $('images-only').checked = false;
      $('mapped-only').checked = false;
      syncUrl();
      render();
    });
    document.querySelectorAll('[data-view]').forEach((button) => button.addEventListener('click', () => {
      state.view = button.dataset.view;
      document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
      syncUrl();
      renderResults();
    }));
    $('near').addEventListener('click', () => {
      if (!navigator.geolocation) { $('near-status').textContent = 'Location is not available in this browser.'; return; }
      $('near-status').textContent = 'Requesting location…';
      navigator.geolocation.getCurrentPosition((pos) => {
        here = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        state.sort = 'near';
        $('sort').value = 'near';
        $('near-status').textContent = 'Sorted by approximate distance. Location stays in this browser.';
        syncUrl();
        renderResults();
      }, () => { $('near-status').textContent = 'Location permission was not granted.'; });
    });
    window.addEventListener('hashchange', () => { readUrl(); route(); });
    document.addEventListener('keydown', (event) => {
      if (event.key === '/' && document.activeElement !== $('q')) { event.preventDefault(); $('q').focus(); }
    });
  }

  async function boot() {
    setup();
    $('count').textContent = 'Loading…';
    try {
      const response = await fetch('./entries.json');
      if (!response.ok) throw new Error('Data request failed');
      state.entries = await response.json();
      DOMAINS.forEach((domain) => $('domain').add(new Option(domain, domain)));
      Object.entries(SOURCES).forEach(([id, label]) => {
        const count = state.entries.filter((e) => (e.sources || []).includes(id)).length;
        if (count) $('source').add(new Option(label + ' (' + count + ')', id));
      });
      fillSelect('kind', state.entries.map((e) => e.kind));
      [...$('kind').options].forEach((option) => { if (option.value) option.textContent = KINDS[option.value] || option.value; });
      fillSelect('country', state.entries.map((e) => e.country));
      fillSelect('region', state.entries.map((e) => e.region));
      fillSelect('state', state.entries.map((e) => e.state).filter((value) => !NON_STATES.has(value)));
      readUrl();
      route();
    } catch (error) {
      $('count').textContent = 'Directory unavailable';
      $('results').replaceChildren(el('p', 'empty', 'The atlas data could not be loaded. Serve the repository through a local web server.'));
      console.error(error);
    }
  }
  boot();
})();
