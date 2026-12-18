const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

const FRONTEND_HTML = path.resolve(
  __dirname,
  '..',
  'frontend',
  'index.html',
);

function makeElement() {
  const classes = new Set();
  const attributes = new Map();
  const element = {
    children: [],
    classes,
    attributes,
    hidden: false,
    classList: {
      add(...names) {
        names.forEach((name) => classes.add(name));
      },
      remove(...names) {
        names.forEach((name) => classes.delete(name));
      },
      toggle(name, force) {
        const enabled = force === undefined ? !classes.has(name) : force;
        if (enabled) classes.add(name);
        else classes.delete(name);
        return enabled;
      },
      contains(name) {
        return classes.has(name);
      },
    },
    set className(value) {
      classes.clear();
      String(value).split(/\s+/).filter(Boolean).forEach((name) => classes.add(name));
    },
    get className() {
      return [...classes].join(' ');
    },
    setAttribute(name, value) {
      attributes.set(name, String(value));
    },
    getAttribute(name) {
      return attributes.has(name) ? attributes.get(name) : null;
    },
    removeAttribute(name) {
      attributes.delete(name);
    },
    listeners: {},
    addEventListener(type, handler) {
      (element.listeners[type] ||= []).push(handler);
    },
    dispatch(type, event = {}) {
      (element.listeners[type] || []).forEach((handler) => handler(event));
    },
    appendChild(child) {
      element.children.push(child);
      child.parentElement = element;
      return child;
    },
    insertBefore(child, reference) {
      const index = element.children.indexOf(reference);
      element.children.splice(index < 0 ? element.children.length : index, 0, child);
      child.parentElement = element;
      return child;
    },
    get lastChild() {
      return element.children.at(-1) ?? null;
    },
    replaceChildren(...children) {
      element.children.length = 0;
      children.forEach((child) => element.appendChild(child));
    },
    closest(selector) {
      let current = element;
      const name = selector.replace(/^\./, '');
      while (current) {
        if (current.classes && current.classes.has(name)) return current;
        current = current.parentElement;
      }
      return null;
    },
    focus() {
      element.focused = true;
    },
    querySelectorAll() {
      return [];
    },
    scrollHeight: 0,
    scrollTop: 0,
    style: {},
    textContent: '',
    innerHTML: '',
    value: '',
  };
  return element;
}

function makeLeafletMap() {
  return {
    layers: new Set(),
    handlers: {},
    fitBounds() {},
    invalidateSize() {},
    setView() {
      return this;
    },
    on(event, handler) {
      this.handlers[event] = handler;
      return this;
    },
    hasLayer(layer) {
      return this.layers.has(layer);
    },
    removeLayer(layer) {
      this.layers.delete(layer);
      return this;
    },
  };
}

function makeLayer() {
  return {
    items: [],
    addTo() {
      return this;
    },
    clearLayers() {
      this.items.length = 0;
    },
  };
}

function loadDrawBuildings() {
  return loadApp().__drawBuildings;
}

function loadApp() {
  const html = fs.readFileSync(FRONTEND_HTML, 'utf8');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const elements = new Map();
  const document = {
    body: makeElement(),
    getElementById(id) {
      if (!elements.has(id)) elements.set(id, makeElement());
      return elements.get(id);
    },
    createElement() {
      return makeElement();
    },
    addEventListener() {},
    querySelectorAll() {
      return [];
    },
  };
  const L = {
    layerGroup() {
      return makeLayer();
    },
    latLngBounds(points) {
      return {
        points,
        extend(other) {
          this.points.push(...other.points);
          return this;
        },
      };
    },
    map() {
      return makeLeafletMap();
    },
    circleMarker(coords, options) {
      return {
        coords,
        options,
        type: 'circleMarker',
        addTo(layer) {
          layer.items.push(this);
          return this;
        },
        bindPopup(content) {
          this.popup = content;
          return this;
        },
      };
    },
    marker(coords) {
      return {
        coords,
        type: 'marker',
        addTo(layer) {
          layer.items.push(this);
          return this;
        },
        bindPopup(content) {
          this.popup = content;
          return this;
        },
      };
    },
    polygon(coords, options) {
      return {
        coords,
        type: 'polygon',
        options,
        addTo(layer) {
          layer.items.push(this);
          return this;
        },
        bindPopup(content) {
          this.popup = content;
          return this;
        },
        openPopup() {
          this.popupOpen = true;
          return this;
        },
        getBounds() {
          return {
            points: [coords],
            extend(other) {
              this.points.push(...other.points);
              return this;
            },
          };
        },
      };
    },
    polyline(coords, options) {
      return {
        coords,
        options,
        type: 'polyline',
        addTo(layer) {
          layer.items.push(this);
          return this;
        },
        bindPopup(content) {
          this.popup = content;
          return this;
        },
        getBounds() {
          return {
            points: [coords],
            extend(other) {
              this.points.push(...other.points);
              return this;
            },
          };
        },
      };
    },
    tileLayer() {
      return {
        addTo() {
          return this;
        },
      };
    },
  };
  L.tileLayer.wms = (url, options) => ({
    type: 'wms',
    url,
    options,
    addTo(map) {
      map.layers.add(this);
      return this;
    },
  });
  const context = {
    document,
    L,
    window: {
      setTimeout(callback) {
        callback();
      },
    },
  };
  context.globalThis = context;

  vm.runInNewContext(
    `${script}\nglobalThis.__drawBuildings = drawBuildings;`
      + '\nglobalThis.__setChatOpen = typeof setChatOpen === "function" ? setChatOpen : null;'
      + '\nglobalThis.__appendMapChatMessage = appendMapChatMessage;'
      + '\nglobalThis.__showParcelAt = typeof showParcelAt === "function" ? showParcelAt : null;'
      + '\nglobalThis.__runQuery = runQuery;'
      + '\nglobalThis.__buildAggregateTable = typeof buildAggregateTable === "function" ? buildAggregateTable : null;'
      + '\nglobalThis.__buildExplanation = typeof buildExplanation === "function" ? buildExplanation : null;'
      + '\nglobalThis.__resetConversation = typeof resetConversation === "function" ? resetConversation : null;'
      + '\nglobalThis.__context = () => (typeof conversationContext === "undefined" ? undefined : conversationContext);'
      + '\nglobalThis.__notifyAssistantReply = typeof notifyAssistantReply === "function" ? notifyAssistantReply : null;',
    context,
  );
  context.__elements = elements;
  return context;
}

function loadFormatMapAssistantMessage() {
  const html = fs.readFileSync(FRONTEND_HTML, 'utf8');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const functions = [
    'objectLabel',
    'nearDistance',
    'nearTarget',
    'referenceNoun',
    'ambiguityNote',
    'aggregatePlan',
    'formatNumber',
    'pluralize',
    'describeParcelContents',
    'formatMapAssistantMessage',
  ].map((name) => {
    const start = script.indexOf(`function ${name}(`);
    assert.notEqual(start, -1, `brak funkcji ${name}`);
    let depth = 0;
    for (let index = script.indexOf('{', start); index < script.length; index += 1) {
      if (script[index] === '{') depth += 1;
      if (script[index] === '}') depth -= 1;
      if (depth === 0) return script.slice(start, index + 1);
    }
    throw new Error(`niezamknięta funkcja ${name}`);
  });
  const context = {};
  vm.runInNewContext(
    `${functions.join('\n')}\nthis.format = formatMapAssistantMessage;`,
    context,
  );
  return context.format;
}

function emptyMapState() {
  return {
    layer: makeLayer(),
    map: {
      fitBounds() {},
    },
  };
}

test('renders PointObject results as markers at their coordinates', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = {
    layer: makeLayer(),
    map: {
      fitBounds() {},
    },
  };

  drawBuildings(
    {
      results: [
        {
          id: 'point:0201:first',
          geometry: 'POINT (15.49069103309933 51.200415246362176)',
          lat: 51.200415246362176,
          lon: 15.49069103309933,
          RODZAJ: 'komin',
        },
        {
          id: 'point:0201:second',
          geometry: 'POINT (15.550036333192407 51.26365518370032)',
        },
      ],
    },
    mapState,
  );

  assert.equal(mapState.layer.items.length, 2);
  assert.ok(mapState.layer.items.every((item) => item.type === 'marker'));
  assert.deepEqual(
    JSON.parse(JSON.stringify(mapState.layer.items.map((item) => item.coords))),
    [
      [51.200415246362176, 15.49069103309933],
      [51.26365518370032, 15.550036333192407],
    ],
  );
  assert.equal(mapState.layer.items[0].popup, 'Rodzaj: komin');
  assert.equal(mapState.layer.items[1].popup, 'Rodzaj: Obiekt techniczny');
  assert.doesNotMatch(mapState.layer.items[0].popup, /point:0201:first/);
});

test('renders LINESTRING and MULTILINESTRING road results as polylines', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = {
    layer: makeLayer(),
    map: {
      fitBounds() {},
    },
  };

  drawBuildings(
    {
      results: [
        {
          id: 'road:2014:first',
          geometry: 'LINESTRING (21 52, 21.1 52.1)',
          nazwaDrogi: 'Droga testowa',
        },
        {
          id: 'road:2014:second',
          geometry: 'MULTILINESTRING ((21 52,21.1 52.1),(21.2 52.2,21.3 52.3))',
        },
      ],
    },
    mapState,
  );

  assert.equal(mapState.layer.items.length, 2);
  assert.ok(mapState.layer.items.every((item) => item.type === 'polyline'));
  assert.deepEqual(
    JSON.parse(JSON.stringify(mapState.layer.items[0].coords)),
    [
      [52, 21],
      [52.1, 21.1],
    ],
  );
  assert.deepEqual(
    JSON.parse(JSON.stringify(mapState.layer.items[1].coords)),
    [
      [
        [52, 21],
        [52.1, 21.1],
      ],
      [
        [52.2, 21.2],
        [52.3, 21.3],
      ],
    ],
  );
  assert.equal(mapState.layer.items[0].popup, 'Droga: Droga testowa');
  assert.equal(mapState.layer.items[1].popup, 'Droga: Droga bez nazwy');
  assert.doesNotMatch(mapState.layer.items[0].popup, /road:2014:first/);
});

test('road popup describes category and road numbers', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = emptyMapState();

  drawBuildings(
    {
      results: [
        {
          geometry: 'LINESTRING (22 53, 22.1 53.1)',
          KATEGORIAZARZADZANIA: 'krajowa',
          NUMERDROGI: '63',
        },
        {
          geometry: 'LINESTRING (22 53, 22.1 53.1)',
          KATEGORIAZARZADZANIA: 'krajowa',
          NUMERDROGI: 'E67|S8',
        },
        {
          geometry: 'LINESTRING (22 53, 22.1 53.1)',
          NAZWADROGI: 'Baczewska Droga',
          NUMERDROGI: '2025B',
        },
        {
          geometry: 'LINESTRING (22 53, 22.1 53.1)',
          KLASADROGI: 'droga lokalna',
        },
      ],
    },
    mapState,
  );

  assert.deepEqual(
    mapState.layer.items.map((item) => item.popup),
    [
      'Droga: krajowa nr 63',
      'Droga: krajowa nr E67, S8',
      'Droga: Baczewska Droga (nr 2025B)',
      'Droga: droga lokalna',
    ],
  );
});

test('proximity results show distance and draw reference roads separately', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = emptyMapState();

  drawBuildings(
    {
      results: [
        {
          id: 'point:2014:a',
          RODZAJ: 'komin',
          lat: 53.0,
          lon: 22.2,
          distance_m: 120,
        },
      ],
      reference: [
        {
          id: 'road:2014:r',
          geometry: 'LINESTRING (22.1 53, 22.3 53)',
          KATEGORIAZARZADZANIA: 'krajowa',
          NUMERDROGI: '63',
        },
      ],
    },
    mapState,
  );

  const reference = mapState.layer.items.find((item) => item.type === 'polyline');
  const marker = mapState.layer.items.find((item) => item.type === 'marker');
  assert.equal(mapState.layer.items.length, 2);
  assert.equal(reference.options.color, '#f59e0b');
  assert.equal(reference.popup, 'Droga odniesienia: krajowa nr 63');
  assert.equal(marker.popup, 'Rodzaj: komin<br>Odległość: 120 m');
});

test('chat message describes proximity search outcome', () => {
  const format = loadFormatMapAssistantMessage();
  const llm = JSON.stringify({ near: { target: 'Road', filters: [], distance_m: 500 } });

  assert.equal(
    format({ llm, results: [{}, {}, {}], reference: [{}] }),
    'Udało się znaleźć 3 obiekty w odległości do 500 m od drogi. Przybliżyłem mapę do wyników.',
  );
  assert.equal(
    format({ llm, results: [], reference: [{}] }),
    'Niestety, nie znaleziono obiektów w odległości do 500 m od wskazanej drogi.',
  );
  assert.equal(
    format({ llm, results: [], reference: [] }),
    'Nie znalazłem drogi pasującej do polecenia, więc nie mogłem sprawdzić odległości.',
  );
  assert.equal(
    format({ results: [{}] }),
    'Udało się znaleźć 1 obiekt. Przybliżyłem mapę do wyników.',
  );
});

test('street and address references are drawn with readable labels', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = emptyMapState();

  drawBuildings(
    {
      results: [
        {
          id: 'building:2014:a',
          fobud: 'budynki mieszkalne',
          address: 'Kołobrzeska 35, Zambrów',
          geometry: 'POLYGON ((22.24 52.98, 22.2401 52.98, 22.2401 52.9801, 22.24 52.98))',
          distance_m: 40,
        },
      ],
      reference: [
        {
          id: 'street:2014:s',
          geometry: 'MULTILINESTRING ((22.23 52.98, 22.25 52.98))',
          name: 'Lipowa',
          locality: 'Zambrów',
        },
        {
          id: 'address:2014:p',
          label: 'Kołobrzeska 33, Zambrów',
          lat: 52.98,
          lon: 22.24,
        },
      ],
    },
    mapState,
  );

  const street = mapState.layer.items.find((item) => item.type === 'polyline');
  const point = mapState.layer.items.find((item) => item.type === 'circleMarker');
  const building = mapState.layer.items.find((item) => item.type === 'polygon');
  assert.equal(street.popup, 'Ulica odniesienia: Lipowa, Zambrów');
  assert.equal(point.popup, 'Punkt odniesienia: Kołobrzeska 33, Zambrów');
  assert.equal(point.options.color, '#f59e0b');
  assert.equal(
    building.popup,
    '<b>Kołobrzeska 35, Zambrów</b><br>Funkcja: budynki mieszkalne<br>Odległość: 40 m',
  );
  assert.doesNotMatch(building.popup, /building:2014/);
});

test('street and address results get their own popups', () => {
  const drawBuildings = loadDrawBuildings();
  const mapState = emptyMapState();

  drawBuildings(
    {
      results: [
        {
          geometry: 'MULTILINESTRING ((22.23 52.98, 22.25 52.98))',
          name: 'Ostrowska',
          locality: 'Zambrów',
        },
        { label: 'Ostrowska 5, Zambrów', lat: 52.98, lon: 22.24 },
      ],
    },
    mapState,
  );

  assert.deepEqual(
    mapState.layer.items.map((item) => item.popup),
    ['Ulica: Ostrowska (Zambrów)', 'Adres: Ostrowska 5, Zambrów'],
  );
});

test('chat names the reference type and warns about ambiguous streets', () => {
  const format = loadFormatMapAssistantMessage();
  const streetPlan = JSON.stringify({ near: { target: 'Street', distance_m: 30 } });
  const addressPlan = JSON.stringify({ near: { target: 'Address', distance_m: 500 } });

  assert.equal(
    format({
      llm: streetPlan,
      results: [{}, {}],
      reference: [{ locality: 'Zambrów' }, { locality: 'Zambrów' }],
    }),
    'Udało się znaleźć 2 obiekty w odległości do 30 m od ulicy. Przybliżyłem mapę do wyników.',
  );
  assert.equal(
    format({
      llm: streetPlan,
      results: [{}],
      reference: [{ locality: 'Zambrów' }, { locality: 'Szumowo' }, { locality: 'Kołaki' }],
    }),
    'Udało się znaleźć 1 obiekt w odległości do 30 m od ulicy. Przybliżyłem mapę do wyników. ' +
      'Ulica o tej nazwie jest w 3 miejscowościach (Kołaki, Szumowo, Zambrów) — dopisz miejscowość, żeby zawęzić wynik.',
  );
  assert.equal(
    format({ llm: addressPlan, results: [], reference: [] }),
    'Nie znalazłem adresu pasującego do polecenia, więc nie mogłem sprawdzić odległości.',
  );
  assert.equal(
    format({ llm: addressPlan, results: [], reference: [{}] }),
    'Niestety, nie znaleziono obiektów w odległości do 500 m od wskazanego adresu.',
  );
});

test('chat widget opens and closes from the launcher', () => {
  const app = loadApp();
  const launcher = app.__elements.get('mapChatLauncher');
  const panel = app.__elements.get('mapChatPanel');
  const input = app.__elements.get('mapQueryInput');

  assert.equal(typeof app.__setChatOpen, 'function');
  app.__setChatOpen(true);
  assert.equal(launcher.getAttribute('aria-expanded'), 'true');
  assert.equal(panel.hidden, false);
  assert.ok(panel.classList.contains('open'));
  assert.equal(input.focused, true);

  app.__setChatOpen(false);
  assert.equal(launcher.getAttribute('aria-expanded'), 'false');
  assert.equal(panel.classList.contains('open'), false);
});

test('reply arriving while the chat is closed shows an unread badge', () => {
  const app = loadApp();
  const unread = app.__elements.get('mapChatUnread');

  app.__setChatOpen(false);
  app.__notifyAssistantReply();
  assert.equal(unread.hidden, false);
  assert.equal(unread.textContent, '1');
  app.__notifyAssistantReply();
  assert.equal(unread.textContent, '2');

  app.__setChatOpen(true);
  assert.equal(unread.hidden, true);
});

test('chat messages carry sender class and a time stamp', () => {
  const app = loadApp();
  const messages = app.__elements.get('mapChatMessages');

  const bubble = app.__appendMapChatMessage('Szukam...', 'assistant', true);

  const wrapper = messages.children.at(-1);
  assert.ok(wrapper.classList.contains('chat-message'));
  assert.ok(wrapper.classList.contains('assistant'));
  assert.ok(wrapper.classList.contains('pending'));
  assert.equal(bubble.closest('.chat-message'), wrapper);
  const texts = JSON.stringify(wrapper, (key, value) => (key === 'parentElement' ? undefined : value));
  assert.match(texts, /chat-time/);
});

test('fitting results leaves room for the open chat panel', () => {
  const app = loadApp();
  const calls = [];
  const mapState = {
    layer: makeLayer(),
    reservesChatSpace: true,
    map: {
      fitBounds(bounds, options) {
        calls.push(options);
      },
    },
  };
  const data = { results: [{ label: 'Ostrowska 5, Zambrów', lat: 52.98, lon: 22.24 }] };

  app.__setChatOpen(true);
  app.__drawBuildings(data, mapState);
  app.__setChatOpen(false);
  app.__drawBuildings(data, mapState);

  assert.ok(calls[0].paddingBottomRight[0] >= 420);
  assert.ok(calls[1].paddingBottomRight[0] < 100);
});

const PARCEL = {
  kind: 'parcel',
  id: '146509_8.0919.33/1',
  parcel: '33/1',
  region: '3-09-19',
  commune: 'Warszawa (miasto)',
  address: 'ul. Ignacego Paderewskiego 33, Warszawa',
  geometry: 'POLYGON((21.158 52.2619,21.1583 52.262,21.1581 52.2622,21.158 52.2619))',
  lat: 52.262,
  lon: 21.158,
};

function parcelMapState() {
  return { layer: makeLayer(), map: makeLeafletMap() };
}

test('parcel WMS layer is shown only for parcel answers', () => {
  const app = loadApp();
  const mapState = parcelMapState();

  app.__drawBuildings({ mode: 'cadastre', layers: ['parcels'], results: [PARCEL] }, mapState);
  const [wms] = [...mapState.map.layers];
  assert.equal(wms.type, 'wms');
  assert.match(wms.url, /KrajowaIntegracjaEwidencjiGruntow/);
  assert.equal(wms.options.layers, 'dzialki,numery_dzialek');
  assert.equal(wms.options.transparent, true);

  app.__drawBuildings({ mode: 'dynamic', layers: [], results: [] }, mapState);
  assert.equal(mapState.map.layers.size, 0);

  app.__drawBuildings({ mode: 'cadastre', layers: ['parcels'], results: [PARCEL] }, mapState);
  assert.equal(mapState.map.layers.size, 1);
  assert.equal([...mapState.map.layers][0], wms);
});

test('parcels and cadastral buildings get their own style and popups', () => {
  const app = loadApp();
  const mapState = parcelMapState();

  app.__drawBuildings(
    {
      layers: ['parcels'],
      results: [
        PARCEL,
        {
          kind: 'cadastral_building',
          building: '873_BUD',
          region: 'Zambrów',
          address: 'Ostrowska 22, Zambrów',
          geometry: 'POLYGON((22.23 52.98,22.24 52.98,22.24 52.99,22.23 52.98))',
        },
      ],
    },
    mapState,
  );

  const [parcel, building] = mapState.layer.items;
  assert.equal(
    parcel.popup,
    '<b>Działka 33/1</b><br>Identyfikator: 146509_8.0919.33/1<br>Obręb 3-09-19<br>Gmina Warszawa (miasto)<br>Adres: ul. Ignacego Paderewskiego 33, Warszawa',
  );
  assert.equal(parcel.options.color, '#059669');
  assert.equal(
    building.popup,
    '<b>Budynek z ewidencji gruntów</b><br>Adres: Ostrowska 22, Zambrów<br>Obręb Zambrów',
  );
});

test('chat describes cadastral answers and notices', () => {
  const format = loadFormatMapAssistantMessage();

  assert.equal(
    format({ mode: 'cadastre', results: [PARCEL] }),
    'To działka 33/1 w obrębie 3-09-19 (gmina Warszawa (miasto)). Pokazałem ją na mapie razem z warstwą działek.',
  );
  assert.equal(
    format({
      mode: 'cadastre',
      results: [{ ...PARCEL, parcel: '59', region: 'Obręb 3', commune: 'Złotoryja (miasto)' }],
    }),
    'To działka 59 w obrębie 3 (gmina Złotoryja (miasto)). Pokazałem ją na mapie razem z warstwą działek.',
  );
  assert.equal(
    format({ mode: 'cadastre', results: [PARCEL, PARCEL, PARCEL] }),
    'Znalazłem 3 działki o tym numerze. Pokazałem je na mapie razem z warstwą działek.',
  );
  assert.equal(
    format({
      mode: 'cadastre',
      results: [{ kind: 'cadastral_building', address: 'Ostrowska 22, Zambrów' }],
    }),
    'Pod adresem Ostrowska 22, Zambrów znalazłem budynek z ewidencji gruntów. Zaznaczyłem go na mapie.',
  );
  assert.equal(
    format({ mode: 'cadastre', results: [], notice: 'Nie znalazłem adresu Zambrów 33 w rejestrze adresów.' }),
    'Nie znalazłem adresu Zambrów 33 w rejestrze adresów.',
  );
});

test('clicking the map looks up a parcel only while the parcel layer is on', async () => {
  const app = loadApp();
  const mapState = parcelMapState();
  const urls = [];
  app.fetch = async (url) => {
    urls.push(url);
    return { ok: true, json: async () => ({ ...PARCEL, parcel: '618', address: null }) };
  };

  await app.__showParcelAt(mapState, { lat: 52.98, lng: 22.23 });
  assert.equal(urls.length, 0);

  app.__drawBuildings({ layers: ['parcels'], results: [] }, mapState);
  await app.__showParcelAt(mapState, { lat: 52.98, lng: 22.23 });

  assert.equal(urls.length, 1);
  assert.match(urls[0], /\/parcel-at\?lat=52\.98&lon=22\.23$/);
  const [highlight] = mapState.layer.items;
  assert.match(highlight.popup, /^<b>Działka 618<\/b>/);
  assert.equal(highlight.popupOpen, true);
});

const LIPOWA_PLAN = {
  target: 'Building',
  area: null,
  filters: [],
  near: { target: 'Street', filters: [{ property: 'name', operator: 'contains', value: 'Lipow' }], distance_m: 30 },
  return_fields: ['id'],
  limit: 1000,
};

function scriptedBackend(app, responses) {
  const bodies = [];
  app.fetch = async (url, options) => {
    bodies.push(JSON.parse(options.body));
    const data = responses.shift();
    return { ok: true, json: async () => data };
  };
  return bodies;
}

function dynamicResponse(plan, extra = {}) {
  return {
    mode: 'dynamic',
    layers: [],
    llm: JSON.stringify(plan),
    cypher: 'MATCH (n:Building) RETURN n.id AS id LIMIT $limit',
    parameters: { limit: 1000 },
    explanation: 'Szukałem: budynki · do 30 m od ulicy (nazwa zawiera „Lipow…”)',
    results: [],
    followup: false,
    ...extra,
  };
}

test('chat sends the previous question and plan with follow-up questions', async () => {
  const app = loadApp();
  const mieszkalne = { ...LIPOWA_PLAN, filters: [{ property: 'fobud', operator: 'contains', value: 'mieszkal' }] };
  const bodies = scriptedBackend(app, [
    dynamicResponse(LIPOWA_PLAN),
    dynamicResponse(mieszkalne, { followup: true }),
    dynamicResponse(mieszkalne, { followup: true }),
    { mode: 'cadastre', layers: ['parcels'], llm: '{"target": "Parcel"}', results: [], followup: false },
    dynamicResponse(LIPOWA_PLAN),
  ]);

  await app.__runQuery('znajdź budynki przy Lipowej w Zambrowie', { fromMap: true });
  await app.__runQuery('a teraz tylko mieszkalne', { fromMap: true });
  await app.__runQuery('zwiększ do 100 m', { fromMap: true });
  await app.__runQuery('znajdź działkę Zambrów 618', { fromMap: true });
  await app.__runQuery('znajdź budynki przy Lipowej', { fromMap: true });

  assert.equal(bodies[0].context, undefined);
  assert.deepEqual(JSON.parse(JSON.stringify(bodies[1].context)), {
    query: 'znajdź budynki przy Lipowej w Zambrowie',
    plan: LIPOWA_PLAN,
  });
  assert.equal(
    bodies[2].context.query,
    'znajdź budynki przy Lipowej w Zambrowie a teraz tylko mieszkalne',
  );
  assert.deepEqual(JSON.parse(JSON.stringify(bodies[2].context.plan)), mieszkalne);
  assert.equal(bodies[4].context, undefined);
});

test('query tab never sends conversation context', async () => {
  const app = loadApp();
  const bodies = scriptedBackend(app, [dynamicResponse(LIPOWA_PLAN), dynamicResponse(LIPOWA_PLAN)]);

  await app.__runQuery('znajdź budynki przy Lipowej w Zambrowie', { fromMap: true });
  await app.__runQuery('znajdź budynki', { fromMap: false });

  assert.equal(bodies[1].context, undefined);
});

test('follow-up answers say that the previous search was changed', async () => {
  const app = loadApp();
  scriptedBackend(app, [dynamicResponse(LIPOWA_PLAN, { followup: true, results: [{}, {}] })]);

  await app.__runQuery('a teraz tylko mieszkalne', { fromMap: true });

  const messages = app.__elements.get('mapChatMessages').children;
  const body = messages.at(-1).children.at(-1);
  assert.match(body.children[0].textContent, /^Zmieniłem poprzednie wyszukiwanie\. Udało się znaleźć 2 obiekty/);
  assert.ok(body.children.some((child) => child.classList.contains('chat-explanation')));
  assert.ok(body.children.at(-1).classList.contains('chat-time'));
});

test('explanation shows the plan and toggles the Cypher query with parameters', () => {
  const app = loadApp();
  const box = app.__buildExplanation(dynamicResponse(LIPOWA_PLAN));

  const [text, toggle, code] = box.children;
  assert.ok(box.classList.contains('chat-explanation'));
  assert.equal(text.textContent, 'Szukałem: budynki · do 30 m od ulicy (nazwa zawiera „Lipow…”)');
  assert.equal(toggle.textContent, 'Pokaż zapytanie Cypher');
  assert.equal(code.hidden, true);
  assert.match(code.textContent, /^MATCH \(n:Building\)/);
  assert.match(code.textContent, /\n\/\/ parametry\n\$limit = 1000$/);

  toggle.dispatch('click');
  assert.equal(code.hidden, false);
  assert.equal(toggle.textContent, 'Ukryj zapytanie');
  assert.equal(toggle.getAttribute('aria-expanded'), 'true');
  toggle.dispatch('click');
  assert.equal(code.hidden, true);
  assert.equal(toggle.textContent, 'Pokaż zapytanie Cypher');
});

test('cadastral explanation offers the request plan instead of Cypher', () => {
  const app = loadApp();
  const box = app.__buildExplanation({
    mode: 'cadastre',
    cypher: null,
    llm: '{"target": "Parcel", "parcel": {"id": "022602_1.0003.59"}}',
    explanation: 'Szukałem: działka o identyfikatorze 022602_1.0003.59 · źródło: GUGiK (ULDK)',
  });

  const [, toggle, code] = box.children;
  assert.equal(toggle.textContent, 'Pokaż plan zapytania');
  assert.match(code.textContent, /"id": "022602_1\.0003\.59"/);
  assert.equal(app.__buildExplanation({ results: [] }), null);
});

test('new conversation clears context and chat history', async () => {
  const app = loadApp();
  scriptedBackend(app, [dynamicResponse(LIPOWA_PLAN)]);
  await app.__runQuery('znajdź budynki przy Lipowej w Zambrowie', { fromMap: true });
  assert.ok(app.__context());

  app.__resetConversation();

  assert.equal(app.__context(), null);
  const messages = app.__elements.get('mapChatMessages').children;
  assert.equal(messages.length, 1);
  assert.equal(app.__elements.get('mapChatSuggestions').hidden, false);
});

function aggregateResponse(aggregate, results) {
  return {
    mode: 'dynamic',
    layers: [],
    llm: JSON.stringify({ target: 'Building', area: null, filters: [], aggregate, limit: 1000 }),
    cypher: 'MATCH (n:Building) RETURN count(DISTINCT n) AS value',
    parameters: {},
    explanation: 'Policzyłem: budynki',
    results,
    followup: false,
  };
}

const COUNTIES = [
  { group: 'Piaseczyński', value: 1949 },
  { group: 'Przasnyski', value: 1689 },
  { group: 'Nowodworski', value: 243 },
];

test('chat summarises counts and statistics', () => {
  const format = loadFormatMapAssistantMessage();
  const n = (value) => value.toLocaleString('pl-PL');

  assert.equal(
    format(aggregateResponse({ function: 'count', group_by: { area_level: 'powiat' } }, COUNTIES)),
    `Policzyłem obiekty w 3 powiatach — razem ${n(3881)} obiektów. Szczegóły w tabeli poniżej.`,
  );
  assert.equal(
    format(aggregateResponse({ function: 'count' }, [{ value: 9 }])),
    'Wynik: 9 obiektów pasujących do zapytania.',
  );
  assert.equal(
    format(aggregateResponse({ function: 'avg', property: 'floors' }, [{ value: 1.9054451 }])),
    `Średnia wartość: ${n(1.91)}.`,
  );
  assert.equal(
    format(aggregateResponse({ function: 'max', property: 'floors', group_by: { property: 'fobud' } }, COUNTIES)),
    'Policzyłem wartości dla 3 grup. Szczegóły w tabeli poniżej.',
  );
  assert.equal(
    format(aggregateResponse({ function: 'count', group_by: { property: 'fobud' } }, [])),
    'Nie znalazłem obiektów do policzenia.',
  );
});

test('grouped statistics render as a table with proportional bars', () => {
  const app = loadApp();
  const rows = Array.from({ length: 14 }, (_, index) => ({
    group: index === 13 ? null : `Grupa ${index + 1}`,
    value: 1400 - index * 100,
  }));

  const table = app.__buildAggregateTable(
    aggregateResponse({ function: 'count', group_by: { property: 'fobud' } }, rows),
  );

  assert.ok(table.classList.contains('chat-table'));
  const tableRows = table.children.filter((child) => child.classList.contains('chat-table-row'));
  assert.equal(tableRows.length, 12);
  const [label, bar, value] = tableRows[0].children;
  assert.equal(label.textContent, 'Grupa 1');
  assert.equal(bar.children[0].style.width, '100%');
  assert.equal(value.textContent, (1400).toLocaleString('pl-PL'));
  assert.equal(tableRows[1].children[1].children[0].style.width, `${(1300 / 1400 * 100).toFixed(1)}%`);
  assert.equal(table.children.at(-1).textContent, '… i 2 więcej — pełna lista w odpowiedzi JSON.');
  assert.equal(
    app.__buildAggregateTable(aggregateResponse({ function: 'count' }, [{ value: 9 }])),
    null,
  );
});

test('grouped statistics appear in the chat above the explanation', async () => {
  const app = loadApp();
  scriptedBackend(app, [
    aggregateResponse({ function: 'count', group_by: { area_level: 'powiat' } }, COUNTIES),
  ]);

  await app.__runQuery('ile budynków jest w każdym powiecie', { fromMap: true });

  const body = app.__elements.get('mapChatMessages').children.at(-1).children.at(-1);
  const classes = body.children.map((child) => [...child.classes][0]);
  assert.deepEqual(classes, ['chat-bubble', 'chat-table', 'chat-explanation', 'chat-time']);
});

test('statistics and rows without coordinates never land at 0,0', () => {
  const app = loadApp();
  const fitted = [];
  const mapState = {
    layer: makeLayer(),
    map: { ...makeLeafletMap(), fitBounds(bounds) { fitted.push(bounds); } },
  };

  app.__drawBuildings(
    aggregateResponse({ function: 'count', group_by: { property: 'fobud' } }, COUNTIES),
    mapState,
  );
  assert.equal(mapState.layer.items.length, 0);
  assert.equal(fitted.length, 0);

  app.__drawBuildings({ results: [{ id: 'x', lat: null, lon: null }, { value: 3 }] }, mapState);
  assert.equal(mapState.layer.items.length, 0);
});

test('grouped counts name the kind of group', () => {
  const format = loadFormatMapAssistantMessage();
  const voivodeships = [{ group: 'Podlaskie', value: 5 }];

  assert.equal(
    format(aggregateResponse({ function: 'count', group_by: { area_level: 'wojewodztwo' } }, voivodeships)),
    'Policzyłem obiekty w 1 województwie — razem 5 obiektów. Szczegóły w tabeli poniżej.',
  );
  assert.equal(
    format(aggregateResponse({ function: 'count', group_by: { property: 'fobud' } }, COUNTIES)),
    `Policzyłem obiekty w 3 grupach — razem ${(3881).toLocaleString('pl-PL')} obiektów. Szczegóły w tabeli poniżej.`,
  );
});

function contentsResponse(buildings, points, hasData = true) {
  return {
    mode: 'cadastre',
    layers: ['parcels'],
    contents: { buildings: buildings.length, points: points.length, has_data: hasData },
    results: [
      { ...PARCEL, parcel: '1270/6', region: 'Zambrów', commune: 'Zambrów (miasto)' },
      ...buildings.map((fobud, index) => ({ kind: 'building', id: `b${index}`, fobud, overlap: 1 })),
      ...points.map((RODZAJ, index) => ({ kind: 'point_object', id: `p${index}`, RODZAJ })),
    ],
  };
}

test('chat describes what stands on a parcel', () => {
  const format = loadFormatMapAssistantMessage();

  assert.equal(
    format(contentsResponse(
      ['budynki przemysłowe', 'budynki przemysłowe', 'budynki mieszkalne'],
      ['komin'],
    )),
    'Na działce 1270/6 w obrębie Zambrów stoją 3 budynki (budynki przemysłowe: 2, budynki mieszkalne: 1) i 1 budowla techniczna (komin: 1). Zaznaczyłem je na mapie.',
  );
  assert.equal(
    format(contentsResponse(['budynki mieszkalne'], [])),
    'Na działce 1270/6 w obrębie Zambrów stoi 1 budynek (budynki mieszkalne: 1). Zaznaczyłem go na mapie.',
  );
  assert.equal(
    format(contentsResponse([], [])),
    'Na działce 1270/6 w obrębie Zambrów nie ma budynków ani budowli w bazie BDOT10k.',
  );
  assert.equal(
    format(contentsResponse([], [], false)),
    'To działka 1270/6 w obrębie Zambrów. W tej okolicy nie zaimportowano danych BDOT10k, więc nie mogę sprawdzić, co na niej stoi.',
  );
});

test('building popup shows how much of it lies on the parcel', () => {
  const app = loadApp();
  const mapState = parcelMapState();

  app.__drawBuildings(
    {
      layers: ['parcels'],
      results: [
        {
          kind: 'building',
          fobud: 'budynki przemysłowe',
          overlap: 0.61,
          geometry: 'POLYGON((22.23 52.98,22.24 52.98,22.24 52.99,22.23 52.98))',
        },
      ],
    },
    mapState,
  );

  assert.equal(
    mapState.layer.items[0].popup,
    '<b>Budynek</b><br>Funkcja: budynki przemysłowe<br>Na działce: 61% obrysu',
  );
});
