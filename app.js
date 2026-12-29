(() => {
  'use strict';

  const KINDS = {
    artist: 'Artist', community: 'Community', event: 'Event', map: 'Map',
    media: 'Media', organization: 'Organization', resource: 'Resource'
  };
  const ENTITY = {
    organization: 'Organization', person: 'Person', resource: 'Resource',
    media: 'Media', community: 'Community', event: 'Event'
  };
  const SOURCES = {
    'existing-directory': 'Existing public directory',
    'master-spreadsheet': 'Master organization list',
    'airtable-directory': 'Airtable Social Justice Directory',
    'election-curation': 'Reviewed election resources',
    'community-submissions': 'Community submissions (Dec 2026)',
    'social-good-fund': 'Social Good Fund — fiscally sponsored projects (Dec 2026)'
  };
  const SGF_SPONSOR = 'Social Good Fund';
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
  const NON_COUNTRIES = new Set(['Global', 'Europe', 'International']);
  const VALID_VIEWS = new Set(['cards', 'list', 'map']);
  const VALID_SORTS = new Set(['atlas', 'newest', 'az', 'near']);
  const PAGE = 24;

  const $ = (id) => document.getElementById(id);
  const state = {
    entries: [], synonyms: {}, q: '', lens: '', domain: '', source: '', kind: '',
    country: '', region: '', state: '', sort: 'atlas', imagesOnly: false,
    mappedOnly: false, hubsOnly: false, sgfOnly: false, rapid: false, view: 'cards', page: 1,
    savedOnly: false, directoryQuery: ''
  };
  let map = null;
  let here = null;
  let bySlug = new Map();

  const saved = () => {
    try { return new Set(JSON.parse(localStorage.getItem('cn-saved') || '[]')); }
    catch { return new Set(); }
  };
  const writeSaved = (set) => localStorage.setItem('cn-saved', JSON.stringify([...set]));
  const categoryOverrides = () => {
    try { return JSON.parse(localStorage.getItem('cn-category-review') || '{}'); }
    catch { return {}; }
  };
  const writeCategoryOverrides = (obj) => localStorage.setItem('cn-category-review', JSON.stringify(obj));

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
  function isLogo(entry) {
    return entry.imageKind === 'logo' || (entry.image && !entry.imageKind);
  }
  function place(entry) {
    return [entry.city, entry.state, entry.country].filter(Boolean).join(', ');
  }
  function sortName(name) {
    return String(name || '').replace(/^[^A-Za-z0-9]+/, '').trim() || String(name || '');
  }
  function reviewStatus(entry) {
    const override = categoryOverrides()[entry.slug];
    if (override) return override;
    if (!(entry.domains || []).length) return 'needs-review';
    if ((entry.categoryStatus || '').toLowerCase().includes('review')) return 'suggested';
    return 'assigned';
  }
  function expandQuery(q) {
    const words = q.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    const phrases = [q.trim().toLocaleLowerCase(), ...words];
    const terms = new Set(words);
    phrases.forEach((phrase) => {
      const mapped = state.synonyms[phrase];
      if (mapped) mapped.forEach((item) => terms.add(String(item).toLocaleLowerCase()));
    });
    // also expand multi-word keys contained in the query
    Object.entries(state.synonyms).forEach(([key, values]) => {
      if (q.toLocaleLowerCase().includes(key)) values.forEach((item) => terms.add(String(item).toLocaleLowerCase()));
    });
    return [...terms];
  }
  function isSgf(entry) {
    return entry.fiscalSponsor === SGF_SPONSOR;
  }
  function haystack(entry) {
    return [
      entry.name, entry.summary, entry.city, entry.state, entry.region, entry.country,
      entry.neighborhood, entry.publisher, entry.hubType, entry.fiscalSponsor,
      isSgf(entry) ? 'sgf social good fund sponsored fiscally sponsored' : '',
      ...(entry.topics || []),
      ...(entry.domains || []), ...(entry.lenses || []), ...(entry.roles || []),
      ...(entry.offerings || []), ...(entry.emergencyCapabilities || [])
    ].join(' ').toLocaleLowerCase();
  }
  function matches(entry) {
    if (state.savedOnly && !saved().has(entry.slug)) return false;
    if (entry.endsAt && Date.parse(entry.endsAt) <= Date.now() && state.sort !== 'newest') {
      // past events stay findable by search/newest, but leave default atlas unless searching
    }
    if (state.lens && !(entry.lenses || []).includes(state.lens)) return false;
    if (state.domain === '__review__') {
      const status = reviewStatus(entry);
      const unassigned = !(entry.domains || []).length;
      if (!(unassigned || status === 'needs-review')) return false;
    }
    if (state.domain && state.domain !== '__review__' && !(entry.domains || []).includes(state.domain)) return false;
    if (state.source && !(entry.sources || []).includes(state.source)) return false;
    if (state.kind && entry.kind !== state.kind) return false;
    if (state.country && entry.country !== state.country) return false;
    if (state.region && entry.region !== state.region) return false;
    if (state.state && entry.state !== state.state) return false;
    if (state.imagesOnly && !hasImage(entry)) return false;
    if (state.mappedOnly && !(Number.isFinite(entry.latitude) && Number.isFinite(entry.longitude))) return false;
    if (state.hubsOnly && !entry.hubType) return false;
    if (state.sgfOnly && !isSgf(entry)) return false;
    if (state.rapid && !(entry.emergencyCapabilities || []).length && !/mutual aid|rapid response|shelter|clinic|warming|generator|disaster/i.test(haystack(entry))) {
      return false;
    }
    const q = state.q.trim();
    if (!q) return true;
    const ql = q.toLocaleLowerCase();
    // Fiscal-sponsor phrases should not match ordinary summaries that merely contain those words.
    if (/\bsgf\b|social good fund|fiscally sponsored/.test(ql) && !isSgf(entry)) return false;
    const text = haystack(entry);
    const terms = expandQuery(q);
    if (text.includes(ql)) return true;
    // Prefer synonym-aware match: all original words OR any expanded concept hit for multi-word role queries
    const original = ql.split(/\s+/).filter(Boolean);
    if (original.every((word) => text.includes(word))) return true;
    return terms.some((term) => term.length > 2 && text.includes(term));
  }
  function isPastEvent(entry) {
    return Boolean(entry.endsAt && Date.parse(entry.endsAt) <= Date.now());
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
      if (state.sort === 'az') return sortName(a.name).localeCompare(sortName(b.name));
      if (state.sort === 'newest') return b.addedAt.localeCompare(a.addedAt) || sortName(a.name).localeCompare(sortName(b.name));
      if (state.sort === 'near') {
        if (!here) return sortName(a.name).localeCompare(sortName(b.name));
        return distanceKm(a) - distanceKm(b) || sortName(a.name).localeCompare(sortName(b.name));
      }
      const pastDelta = Number(isPastEvent(a)) - Number(isPastEvent(b));
      if (pastDelta) return pastDelta;
      const imageDelta = Number(hasImage(b)) - Number(hasImage(a));
      if (imageDelta) return imageDelta;
      return b.addedAt.localeCompare(a.addedAt) || sortName(a.name).localeCompare(sortName(b.name));
    });
    return items;
  }

  function art(entry) {
    const logo = isLogo(entry) || (entry.imageKind === 'logo');
    const photo = entry.imageKind === 'image';
    const box = el('div', 'art' + (logo ? ' logo-plate' : '') + (photo ? ' photo' : ''));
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

  function sgfBadge() {
    const mark = el('span', 'badge sgf', 'SGF');
    mark.title = 'Fiscally sponsored by Social Good Fund';
    mark.setAttribute('aria-label', 'Fiscally sponsored by Social Good Fund');
    return mark;
  }

  function card(entry) {
    const node = el('article', 'card');
    node.append(art(entry));
    const body = el('div', 'body');
    const kindRow = el('div', 'kind-row');
    const kindLabel = ENTITY[entry.entityType] || KINDS[entry.kind] || entry.kind;
    kindRow.append(el('p', 'kind', kindLabel + (isPastEvent(entry) ? ' · Past' : '')));
    if (isSgf(entry)) kindRow.append(sgfBadge());
    body.append(kindRow);
    const h = el('h3');
    const a = el('a', '', entry.name);
    a.href = '#/directory/' + encodeURIComponent(entry.slug) + (state.directoryQuery ? '?' + state.directoryQuery : '');
    h.append(a);
    body.append(h);
    if (entry.summary) body.append(el('p', 'summary', entry.summary));
    const loc = place(entry);
    if (loc) body.append(el('p', 'meta', loc));
    if (entry.hubType) body.append(el('p', 'meta', 'Local hub · ' + entry.hubType));
    if ((entry.domains || []).length) {
      const tags = el('div', 'tags');
      entry.domains.slice(0, 2).forEach((domain) => tags.append(el('span', 'tag', domain)));
      body.append(tags);
    } else {
      body.append(el('p', 'meta', 'Categories need review'));
    }
    if (state.sort === 'near' && here && Number.isFinite(distanceKm(entry)) && distanceKm(entry) !== Infinity) {
      body.append(el('p', 'meta', Math.round(distanceKm(entry)) + ' km away · approximate'));
    }
    const actions = el('div', 'card-actions');
    const isSaved = saved().has(entry.slug);
    const save = el('button', 'ghost', isSaved ? 'Saved' : 'Save');
    save.type = 'button';
    save.setAttribute('aria-pressed', String(isSaved));
    save.setAttribute('aria-label', (isSaved ? 'Remove ' : 'Save ') + entry.name + (isSaved ? ' from saved' : ''));
    save.addEventListener('click', () => toggleSave(entry.slug, save));
    actions.append(save);
    body.append(actions);
    node.append(body);
    return node;
  }

  function toggleSave(slug, button) {
    const set = saved();
    if (set.has(slug)) set.delete(slug); else set.add(slug);
    writeSaved(set);
    if (button) {
      const on = set.has(slug);
      button.textContent = on ? 'Saved' : 'Save';
      button.setAttribute('aria-pressed', String(on));
      const entry = bySlug.get(slug);
      if (entry) button.setAttribute('aria-label', (on ? 'Remove ' : 'Save ') + entry.name + (on ? ' from saved' : ''));
    }
    if (state.savedOnly) renderSaved();
  }

  function fillSelect(id, values) {
    const select = $(id);
    if (!select) return;
    const current = state[id];
    const first = select.options[0];
    select.replaceChildren(first || new Option('All', ''));
    [...new Set(values.filter(Boolean).map(String))].sort((a, b) => a.localeCompare(b)).forEach((value) => {
      select.add(new Option(value, value));
    });
    if (current) select.value = current;
  }

  function syncStickyOffsets() {
    const nav = document.querySelector('.top');
    const toolbar = $('toolbar');
    const root = document.documentElement;
    if (nav) root.style.setProperty('--nav-h', nav.offsetHeight + 'px');
    if (toolbar) root.style.setProperty('--toolbar-h', toolbar.offsetHeight + 'px');
    const section = document.querySelector('.section-head');
    if (section) root.style.setProperty('--section-h', section.offsetHeight + 'px');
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
    syncStickyOffsets();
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
    if (state.domain === '__review__') add('Unassigned / needs review', () => { state.domain = ''; $('domain').value = ''; });
    else if (state.domain) add(state.domain, () => { state.domain = ''; $('domain').value = ''; });
    if (state.source) add(SOURCES[state.source] || state.source, () => { state.source = ''; $('source').value = ''; });
    if (state.kind) add(KINDS[state.kind] || state.kind, () => { state.kind = ''; $('kind').value = ''; });
    if (state.country) add(state.country, () => { state.country = ''; $('country').value = ''; });
    if (state.region) add(state.region, () => { state.region = ''; $('region').value = ''; });
    if (state.state) add(state.state, () => { state.state = ''; $('state').value = ''; });
    if (state.rapid) add('Rapid response', () => { state.rapid = false; $('rapid').checked = false; document.body.classList.remove('rapid'); });
    if (state.hubsOnly) add('Local hubs', () => { state.hubsOnly = false; $('hubs-only').checked = false; });
    if (state.sgfOnly) add('Social Good Fund sponsored', () => { state.sgfOnly = false; $('sgf-only').checked = false; });
    $('chips').replaceChildren(...chips);
    $('clear').hidden = chips.length === 0 && !state.imagesOnly && !state.mappedOnly;
  }

  function renderMap(items) {
    const geo = items.filter((e) => Number.isFinite(e.latitude) && Number.isFinite(e.longitude));
    const wrap = el('div', 'map-wrap');
    const tools = el('div', 'map-tools');
    const chicago = el('button', 'ghost', 'Zoom to Chicago');
    chicago.type = 'button';
    tools.append(chicago, el('span', 'fine', geo.length + ' of ' + items.length + ' matching entries have approximate coordinates'));
    const canvas = el('div', 'map');
    canvas.setAttribute('role', 'region');
    canvas.setAttribute('aria-label', 'Map of matching entries');
    const note = el('p', 'map-key', 'At higher zoom, entries that share a city-level point fan out for selection. Local hubs use outlined markers. Positions are approximate, not street addresses.');
    wrap.append(tools, canvas, note);
    requestAnimationFrame(() => {
      if (!canvas.isConnected || !window.L) return;
      map = L.map(canvas, { minZoom: 2, maxZoom: 17 }).setView([39, -96], 4);
      if (map.attributionControl) map.attributionControl.setPrefix('Leaflet');
      L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a>'
      }).addTo(map);
      const markers = L.layerGroup().addTo(map);
      const groups = new Map();
      geo.forEach((entry) => {
        const key = entry.latitude.toFixed(5) + ',' + entry.longitude.toFixed(5);
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(entry);
      });
      const icon = (count, hub, approx) => L.divIcon({
        className: 'marker' + (count > 1 ? ' cluster' : '') + (hub ? ' hub' : '') + (approx ? ' approx' : ''),
        html: '<span>' + (count > 1 ? count : (hub ? 'H' : '')) + '</span>',
        iconSize: [count > 1 ? 30 : 16, count > 1 ? 30 : 16]
      });
      function popup(entry, precision) {
        const box = el('div');
        box.append(el('strong', '', entry.name));
        const loc = place(entry); if (loc) box.append(el('p', '', loc));
        if (entry.hubType) box.append(el('p', '', 'Local hub · ' + entry.hubType));
        box.append(el('small', '', precision));
        const link = el('a', '', 'View profile');
        link.href = '#/directory/' + encodeURIComponent(entry.slug);
        box.append(el('br'), link);
        return box;
      }
      function draw() {
        markers.clearLayers();
        groups.forEach((entries) => {
          const anchor = L.latLng(entries[0].latitude, entries[0].longitude);
          if (entries.length > 1 && map.getZoom() < 11) {
            L.marker(anchor, { icon: icon(entries.length, false, false), title: entries.length + ' entries share this source coordinate' })
              .on('click', () => map.setView(anchor, Math.max(12, map.getZoom() + 2)))
              .addTo(markers);
            return;
          }
          entries.forEach((entry, index) => {
            let shown = anchor;
            if (entries.length > 1) {
              const radians = index * 2.399963229728653;
              const radius = 18 * Math.sqrt(index + 1);
              const origin = map.latLngToLayerPoint(anchor);
              const offset = L.point(origin.x + Math.cos(radians) * radius, origin.y + Math.sin(radians) * radius);
              shown = map.layerPointToLatLng(offset);
              L.polyline([anchor, shown], { color: '#c8c8c8', weight: 1, opacity: 0.8, dashArray: '3,4', interactive: false }).addTo(markers);
            }
            const precision = entries.length > 1
              ? 'Approximate display position · recorded coordinate shared with other entries'
              : 'Source coordinate · precision unverified';
            L.marker(shown, {
              icon: icon(1, Boolean(entry.hubType), entries.length > 1),
              title: entry.name
            }).bindPopup(popup(entry, precision), { maxWidth: 280 }).addTo(markers);
          });
        });
      }
      draw();
      map.on('zoomend', draw);
      chicago.addEventListener('click', () => map.setView([41.87556, -87.62442], 12));
      map.invalidateSize();
    });
    return wrap;
  }

  function renderResults() {
    if (map) { map.remove(); map = null; }
    const items = selected();
    $('count').textContent = items.length + (items.length === 1 ? ' entry' : ' entries');
    $('results').className = 'results ' + (state.view === 'map' ? 'view-map' : state.view);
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

  function renderUpcoming() {
    const now = Date.now();
    const items = state.entries.filter((e) => e.startsAt && Date.parse(e.endsAt || e.startsAt) >= now)
      .sort((a, b) => a.startsAt.localeCompare(b.startsAt));
    const panel = $('upcoming');
    panel.hidden = !items.length;
    if (items.length) {
      const label = panel.querySelector('summary span:last-child');
      if (label) label.textContent = 'Dated gatherings still ahead (' + items.length + ')';
    }
    $('upcoming-list').replaceChildren(...items.map((entry) => {
      const p = el('p');
      const a = el('a', '', entry.name);
      a.href = '#/directory/' + encodeURIComponent(entry.slug);
      p.append(a, document.createTextNode(' · ' + entry.startsAt.slice(0, 10) + (place(entry) ? ' · ' + place(entry) : '')));
      return p;
    }));
  }

  function relatedScore(base, other) {
    let score = 0;
    if (base.city && other.city === base.city && base.state === other.state) score += 5;
    const domains = new Set(base.domains || []);
    (other.domains || []).forEach((d) => { if (domains.has(d)) score += 2; });
    const roles = new Set((base.roles || []).map((r) => String(r).toLocaleLowerCase()));
    (other.roles || []).forEach((r) => { if (roles.has(String(r).toLocaleLowerCase())) score += 2; });
    const topics = new Set((base.topics || []).map((t) => String(t).toLocaleLowerCase()));
    (other.topics || []).forEach((t) => { if (topics.has(String(t).toLocaleLowerCase())) score += 1; });
    if (hasImage(other)) score += 0.2;
    return score;
  }

  function related(entry) {
    return state.entries
      .filter((other) => other.slug !== entry.slug)
      .map((other) => ({ other, score: relatedScore(entry, other) }))
      .filter((row) => row.score >= 2)
      .sort((a, b) => b.score - a.score || b.other.addedAt.localeCompare(a.other.addedAt))
      .slice(0, 4)
      .map((row) => row.other);
  }

  function renderConnections(entry) {
    const section = el('section', 'connections');
    section.append(el('h2', '', 'Connections'));
    section.append(el('p', 'note', 'Only links supported by public data. Shared city or topics are labeled as inferred. Partnerships are never invented.'));
    const rels = entry.relationships || [];
    if (!rels.length) {
      section.append(el('p', 'fine', 'No inferred connections yet for this entry.'));
    } else {
      rels.forEach((rel) => {
        const block = el('div', 'rel-block');
        block.append(el('p', 'rel-label', rel.label));
        const grid = el('div', 'results cards');
        (rel.slugs || []).map((slug) => bySlug.get(slug)).filter(Boolean).slice(0, 4).forEach((item) => grid.append(card(item)));
        block.append(grid);
        section.append(block);
      });
    }
    const scored = related(entry);
    if (scored.length) {
      const block = el('div', 'rel-block');
      block.append(el('p', 'rel-label', 'Inferred · related by place or topics'));
      const grid = el('div', 'results cards');
      scored.forEach((item) => grid.append(card(item)));
      block.append(grid);
      section.append(block);
    }
    return section;
  }

  function renderDetail(slug) {
    const entry = bySlug.get(slug);
    show('detail');
    $('detail').replaceChildren();
    const back = el('a', '', 'Back to directory');
    back.href = '#/directory' + (state.directoryQuery ? '?' + state.directoryQuery : '');
    $('detail').append(back);
    if (!entry) {
      $('detail').append(el('h1', '', 'Entry not found'));
      document.title = 'Entry not found — Collective Now';
      $('detail').focus();
      return;
    }
    const head = el('div', 'detail-head');
    const text = el('div');
    const kindLabel = ENTITY[entry.entityType] || KINDS[entry.kind] || entry.kind;
    const kicker = el('p', 'kicker');
    kicker.append(document.createTextNode(kindLabel + (isPastEvent(entry) ? ' · Past event' : '')));
    if (isSgf(entry)) {
      kicker.append(document.createTextNode(' · '));
      kicker.append(sgfBadge());
    }
    text.append(kicker);
    text.append(el('h1', '', entry.name));
    if (isSgf(entry)) text.append(el('p', 'meta', 'Fiscally sponsored by Social Good Fund'));
    head.append(text);
    const src = imageSrc(entry);
    if (src) {
      const img = el('img', 'detail-art' + (entry.imageKind === 'image' ? ' photo' : ''));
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
    if (isPastEvent(entry)) $('detail').append(el('span', 'badge past', 'Past event'));
    if (entry.hubType) $('detail').append(el('p', 'meta', 'Local hub · ' + entry.hubType));
    $('detail').append(el('p', 'meta', [place(entry), entry.addedAt ? 'Added ' + entry.addedAt : ''].filter(Boolean).join(' · ')));
    if ((entry.domains || []).length) {
      $('detail').append(el('p', '', 'Suggested categories · ' + entry.domains.join(' · ')));
    } else {
      $('detail').append(el('p', '', 'Categories not assigned'));
    }
    const review = el('div', 'category-review');
    review.append(el('span', 'fine', 'AI category suggestion: ' + (entry.categoryStatus || 'unassigned')));
    ['accepted', 'needs-review'].forEach((value) => {
      const button = el('button', 'ghost', value === 'accepted' ? 'Mark accepted' : 'Mark needs review');
      button.type = 'button';
      button.setAttribute('aria-pressed', String(reviewStatus(entry) === value));
      button.addEventListener('click', () => {
        const map = categoryOverrides();
        map[entry.slug] = value;
        writeCategoryOverrides(map);
        renderDetail(entry.slug);
      });
      review.append(button);
    });
    $('detail').append(review);
    if ((entry.roles || []).length) {
      $('detail').append(el('p', 'kicker', 'Roles'));
      const chips = el('div', 'tags');
      entry.roles.forEach((role) => chips.append(el('span', 'tag', role)));
      $('detail').append(chips);
    }
    if ((entry.offerings || []).length) {
      $('detail').append(el('p', 'kicker', 'Offerings'));
      const chips = el('div', 'tags');
      entry.offerings.slice(0, 12).forEach((item) => chips.append(el('span', 'tag', item)));
      $('detail').append(chips);
    }
    const actions = el('div', 'detail-actions');
    if (entry.websiteUrl) {
      const site = el('a', '', 'Open public page');
      site.href = entry.websiteUrl;
      site.target = '_blank';
      site.rel = 'noopener noreferrer';
      actions.append(site);
    }
    const isSaved = saved().has(entry.slug);
    const save = el('button', 'ghost', isSaved ? 'Saved on this device' : 'Save on this device');
    save.type = 'button';
    save.setAttribute('aria-pressed', String(isSaved));
    save.setAttribute('aria-label', (isSaved ? 'Remove ' : 'Save ') + entry.name + (isSaved ? ' from saved' : ''));
    save.addEventListener('click', () => {
      toggleSave(entry.slug, save);
      save.textContent = saved().has(entry.slug) ? 'Saved on this device' : 'Save on this device';
    });
    actions.append(save);
    $('detail').append(actions);
    $('detail').append(renderConnections(entry));
    document.title = entry.name + ' — Collective Now';
    window.scrollTo(0, 0);
    $('detail').focus();
  }

  function renderSaved() {
    const items = state.entries.filter((e) => saved().has(e.slug));
    $('saved-list').replaceChildren(...(items.length ? items.map(card) : [el('p', 'empty', 'No saved entries yet.')]));
  }

  function show(which) {
    const home = which === 'home' || which === 'directory';
    const stack = $('home-stack');
    if (stack) stack.hidden = !home;
    ['detail', 'saved', 'guide', 'architecture'].forEach((id) => {
      const node = $(id);
      if (node) node.hidden = id !== which;
    });
    if (home) {
      $('hero').hidden = false;
      $('directory').hidden = false;
      renderUpcoming();
    }
  }

  function focusSection(id) {
    const node = $(id);
    if (!node) return;
    window.scrollTo(0, 0);
    node.focus();
  }

  function route() {
    const hash = location.hash || '#/';
    const path = hash.split('?')[0];
    const query = hash.includes('?') ? hash.split('?')[1] : '';
    if (path === '#/directory' || path === '#/') state.directoryQuery = query;
    state.savedOnly = path === '#/saved';
    document.querySelectorAll('nav a').forEach((a) => a.removeAttribute('aria-current'));
    const current = document.querySelector('nav a[href="' + path + '"]');
    if (current) current.setAttribute('aria-current', 'page');
    const detail = path.match(/^#\/directory\/([^/]+)$/);
    if (detail) { renderDetail(decodeURIComponent(detail[1])); return; }
    if (path === '#/saved') {
      show('saved');
      renderSaved();
      document.title = 'Saved — Collective Now';
      focusSection('saved');
      return;
    }
    if (path === '#/guide') { show('guide'); document.title = 'Guide — Collective Now'; focusSection('guide'); return; }
    if (path === '#/architecture') { show('architecture'); document.title = 'Architecture — Collective Now'; focusSection('architecture'); return; }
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
    const sort = params.get('sort') || 'atlas';
    state.sort = VALID_SORTS.has(sort) ? sort : 'atlas';
    const view = params.get('view') || 'cards';
    state.view = VALID_VIEWS.has(view) ? view : 'cards';
    const page = Number(params.get('page') || 1);
    state.page = Number.isFinite(page) && page > 0 ? Math.floor(page) : 1;
    state.imagesOnly = params.get('images') === '1';
    state.mappedOnly = params.get('mapped') === '1';
    state.hubsOnly = params.get('hubs') === '1';
    state.sgfOnly = params.get('sgf') === '1';
    state.rapid = params.get('rapid') === '1';
    if ($('q')) $('q').value = state.q;
    ['domain', 'source', 'kind', 'country', 'region', 'state', 'sort'].forEach((id) => {
      const node = $(id);
      if (node) node.value = state[id];
    });
    if ($('images-only')) $('images-only').checked = state.imagesOnly;
    if ($('mapped-only')) $('mapped-only').checked = state.mappedOnly;
    if ($('hubs-only')) $('hubs-only').checked = state.hubsOnly;
    if ($('sgf-only')) $('sgf-only').checked = state.sgfOnly;
    if ($('rapid')) $('rapid').checked = state.rapid;
    document.body.classList.toggle('rapid', state.rapid);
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
    if (state.hubsOnly) params.set('hubs', '1');
    if (state.sgfOnly) params.set('sgf', '1');
    if (state.rapid) params.set('rapid', '1');
    const query = params.toString();
    if (path === '#/directory' || path === '#/') state.directoryQuery = query;
    const next = path + (query ? '?' + query : '');
    if (location.hash !== next) history.replaceState(null, '', next);
  }

  function render() {
    renderLenses();
    renderResults();
  }

  function applyTheme(theme) {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('cn-theme', theme);
    const light = theme === 'light';
    $('theme').textContent = light ? 'Dark' : 'Light';
    $('theme').setAttribute('aria-label', light ? 'Use dark theme' : 'Use light theme');
    $('theme').setAttribute('aria-pressed', String(light));
    document.querySelector('meta[name="theme-color"]').content = light ? '#f4f4f1' : '#050505';
  }

  function requestLocation(fromSort) {
    const status = $('near-status');
    if (!navigator.geolocation) {
      status.textContent = 'Nearest needs location, which is not available in this browser. Showing Name A–Z instead.';
      if (fromSort) { state.sort = 'az'; $('sort').value = 'az'; syncUrl(); renderResults(); }
      $('directory').scrollIntoView({ behavior: 'smooth', block: 'start' });
      return;
    }
    status.textContent = 'Requesting location for Nearest sort…';
    navigator.geolocation.getCurrentPosition((pos) => {
      here = { lat: pos.coords.latitude, lon: pos.coords.longitude };
      state.sort = 'near';
      $('sort').value = 'near';
      status.textContent = 'Sorted by approximate distance. Location stays in this browser.';
      syncUrl();
      renderResults();
    }, () => {
      status.textContent = 'Nearest needs location permission. Showing Name A–Z instead — or tap Use my location after allowing access.';
      if (fromSort) { state.sort = 'az'; $('sort').value = 'az'; syncUrl(); renderResults(); }
      $('directory').scrollIntoView({ behavior: 'smooth', block: 'start' });
      status.focus?.();
    });
  }

  function on(id, eventName, handler) {
    const node = $(id);
    if (node) node.addEventListener(eventName, handler);
  }

  function setup() {
    applyTheme(document.documentElement.dataset.theme || 'dark');
    on('theme', 'click', () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'));
    on('search-form', 'submit', (event) => {
      event.preventDefault();
      state.q = $('q') ? $('q').value : '';
      state.page = 1;
      syncUrl();
      renderResults();
      if ($('directory')) $('directory').scrollIntoView({ behavior: 'smooth' });
    });
    on('q', 'input', () => { state.q = $('q').value; state.page = 1; syncUrl(); renderResults(); });
    ['domain', 'source', 'kind', 'country', 'region', 'state'].forEach((id) => {
      on(id, 'change', () => { state[id] = $(id).value; state.page = 1; syncUrl(); renderResults(); });
    });
    on('sort', 'change', () => {
      const value = $('sort').value;
      if (value === 'near' && !here) {
        requestLocation(true);
        return;
      }
      state.sort = value;
      state.page = 1;
      syncUrl();
      renderResults();
    });
    on('images-only', 'change', () => { state.imagesOnly = $('images-only').checked; state.page = 1; syncUrl(); renderResults(); });
    on('mapped-only', 'change', () => { state.mappedOnly = $('mapped-only').checked; state.page = 1; syncUrl(); renderResults(); });
    on('hubs-only', 'change', () => { state.hubsOnly = $('hubs-only').checked; state.page = 1; syncUrl(); renderResults(); });
    on('sgf-only', 'change', () => { state.sgfOnly = $('sgf-only').checked; state.page = 1; syncUrl(); renderResults(); });
    on('rapid', 'change', () => {
      state.rapid = $('rapid').checked;
      document.body.classList.toggle('rapid', state.rapid);
      state.page = 1;
      syncUrl();
      renderResults();
    });
    on('clear', 'click', () => {
      Object.assign(state, { q: '', lens: '', domain: '', source: '', kind: '', country: '', region: '', state: '', imagesOnly: false, mappedOnly: false, hubsOnly: false, sgfOnly: false, rapid: false, page: 1 });
      if ($('q')) $('q').value = '';
      ['domain', 'source', 'kind', 'country', 'region', 'state'].forEach((id) => { if ($(id)) $(id).value = ''; });
      if ($('images-only')) $('images-only').checked = false;
      if ($('mapped-only')) $('mapped-only').checked = false;
      if ($('hubs-only')) $('hubs-only').checked = false;
      if ($('sgf-only')) $('sgf-only').checked = false;
      if ($('rapid')) $('rapid').checked = false;
      document.body.classList.remove('rapid');
      syncUrl();
      render();
    });
    document.querySelectorAll('[data-view]').forEach((button) => button.addEventListener('click', () => {
      state.view = button.dataset.view;
      document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(b === button)));
      syncUrl();
      renderResults();
    }));
    on('near', 'click', () => requestLocation(false));
    window.addEventListener('hashchange', () => { readUrl(); route(); });
    document.addEventListener('keydown', (event) => {
      if (event.key !== '/') return;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const tag = (event.target && event.target.tagName) || '';
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(tag) || (event.target && event.target.isContentEditable)) return;
      event.preventDefault();
      if ($('q')) $('q').focus();
    });
  }

  async function loadJson(url) {
    const response = await fetch(url, { cache: 'no-cache' });
    if (!response.ok) throw new Error(url + ' returned HTTP ' + response.status);
    try {
      return await response.json();
    } catch (error) {
      throw new Error(url + ' is not valid JSON (' + (error && error.message ? error.message : error) + ')');
    }
  }

  async function boot() {
    try {
      setup();
    } catch (error) {
      console.error('Atlas setup failed:', error);
    }
    syncStickyOffsets();
    window.addEventListener('resize', syncStickyOffsets);
    if (window.ResizeObserver) {
      const observer = new ResizeObserver(syncStickyOffsets);
      const nav = document.querySelector('.top');
      if (nav) observer.observe(nav);
      if ($('toolbar')) observer.observe($('toolbar'));
      const section = document.querySelector('.section-head');
      if (section) observer.observe(section);
    }
    const filtersPanel = $('filters-panel');
    if (filtersPanel && window.matchMedia('(min-width: 861px)').matches) filtersPanel.open = true;
    if ($('count')) $('count').textContent = 'Loading…';
    try {
      // Load entries first. Synonyms are optional — a failed synonyms fetch must not blank the directory.
      state.entries = await loadJson('./entries.json');
      if (!Array.isArray(state.entries) || !state.entries.length) {
        throw new Error('entries.json did not contain a non-empty array');
      }
      bySlug = new Map(state.entries.map((entry) => [entry.slug, entry]));
      try {
        state.synonyms = await loadJson('./synonyms.json');
      } catch (synonymError) {
        console.warn('Atlas synonyms unavailable; continuing without them.', synonymError);
        state.synonyms = {};
      }
      if ($('hero-count')) $('hero-count').textContent = String(state.entries.length);
      const domain = $('domain');
      if (domain) {
        DOMAINS.forEach((name) => domain.add(new Option(name, name)));
        domain.add(new Option('Unassigned / needs review', '__review__'));
      }
      const source = $('source');
      if (source) {
        Object.entries(SOURCES).forEach(([id, label]) => {
          const count = state.entries.filter((e) => (e.sources || []).includes(id)).length;
          if (count) source.add(new Option(label + ' (' + count + ')', id));
        });
      }
      fillSelect('kind', state.entries.map((e) => e.kind));
      const kind = $('kind');
      if (kind) [...kind.options].forEach((option) => { if (option.value) option.textContent = KINDS[option.value] || option.value; });
      fillSelect('country', state.entries.map((e) => e.country).filter((value) => value && !NON_COUNTRIES.has(value)));
      fillSelect('region', state.entries.map((e) => e.region));
      fillSelect('state', state.entries.map((e) => e.state).filter((value) => !NON_STATES.has(value)));
      readUrl();
      route();
    } catch (error) {
      const message = error && error.message ? error.message : String(error);
      console.error('Atlas directory failed to load:', error);
      if ($('count')) $('count').textContent = 'Directory unavailable';
      const box = el('div', 'empty');
      box.append(
        el('h3', '', 'Directory unavailable'),
        el('p', '', 'The atlas data could not be loaded.'),
        el('p', 'fine', message)
      );
      if ($('results')) $('results').replaceChildren(box);
    }
  }
  boot();
})();
