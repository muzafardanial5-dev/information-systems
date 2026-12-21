HOME_HTML = """<!doctype html>
<html lang="{{ lang }}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ txt.title }} — {{ car.label }}</title>
  <style>
    body { margin:0; font-family:system-ui,sans-serif; background:#0d1117; color:#e6edf3; }
    .wrap { max-width:1080px; margin:0 auto; padding:20px 16px 56px; }
    .card { background:#161b22; border:1px solid #30363d; border-radius:12px; padding:16px; margin-bottom:14px; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }
    h2 { margin:0 0 12px; font-size:17px; }
    .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:10px; }
    label { display:block; font-size:12px; color:#8b949e; margin-bottom:4px; }
    select, input[type="text"], input[type="date"] { width:100%; padding:8px 10px; border-radius:8px; border:1px solid #30363d; background:#0d1117; color:#e6edf3; box-sizing:border-box; }
    .row { display:grid; grid-template-columns:1fr 2fr auto; gap:10px; align-items:end; margin-bottom:8px; }
    @media (max-width:720px) { .row { grid-template-columns:1fr; } }
    .btn { padding:8px 13px; border-radius:8px; border:1px solid #30363d; background:#21262d; color:#e6edf3; cursor:pointer; font-size:14px; text-decoration:none; display:inline-block; }
    .btn-pri { background:#d97706; border-color:#d97706; color:#fff; font-weight:600; }
    .btn-ok { background:#15803d; border-color:#15803d; color:#fff; font-weight:600; }
    .actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:10px; }
    .causes { display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:10px; margin-top:8px; }
    .cause { background:#0d1117; border:1px solid #30363d; border-radius:10px; padding:10px; }
    .cause.oem-pref { border-color:#f59e0b; background:#1c160b; }
    .prob { color:#f59e0b; font-weight:700; }
    .oem-badge { display:inline-block; margin-top:6px; padding:2px 7px; border-radius:6px; font-size:11px; font-weight:600; background:rgba(245,158,11,0.18); color:#fbbf24; }
    .muted { color:#8b949e; font-size:12px; }
    .pick-row { display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; padding:8px 10px; border-radius:8px; background:#0d1117; border:1px solid #30363d; margin-bottom:8px; }
    .notice { border-color:#22c55e; background:#0f2417; color:#86efac; }
    .err { border-color:#ef4444; background:#2a1215; color:#fca5a5; }
  </style>
</head>
<body>
<div class="wrap">
  <div class="card top">
    <div>
      <strong>{{ txt.title }}</strong> — <span class="prob">{{ car.label }}</span>
      <span class="muted">({{ total_models }} моделей · 10 узлов · {{ total_faults }} поломок)</span>
    </div>
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <a class="btn" href="{{ url_for('bookings_page') }}">{{ txt.bookings_nav }}</a>
      <a class="btn" href="{{ url_for('set_lang', code='ru') }}">RU</a>
      <a class="btn" href="{{ url_for('set_lang', code='kk') }}">KK</a>
      <a class="btn" href="{{ url_for('set_lang', code='en') }}">EN</a>
    </div>
  </div>

  {% if saved_id %}
    <div class="card notice">{{ txt.saved_msg.format(id=saved_id) }} <a href="{{ url_for('bookings_page') }}" style="color:#fff;">{{ txt.bookings_nav }}</a></div>
  {% endif %}
  {% if error_msg %}
    <div class="card err">{{ error_msg }}</div>
  {% endif %}

  <form class="card top" action="{{ url_for('home') }}" method="get">
    <input type="text" name="q" value="{{ q }}" placeholder="{{ txt.search_ph }}" style="max-width:420px;">
    <button class="btn" type="submit">{{ txt.search_btn }}</button>
  </form>

  {% if dtc_rows %}
    <div class="card">
      {% for r in dtc_rows %}
        <div style="margin-bottom:6px;"><strong>{{ r.code }}</strong> — {{ r.title_ru }} <span class="muted">({{ r.causes_ru }})</span></div>
      {% endfor %}
    </div>
  {% endif %}

  <form id="f" action="{{ url_for('home') }}" method="get">
    <input type="hidden" name="stage" id="stage" value="{{ stage }}">
    <input type="hidden" name="auto" id="auto" value="{{ '1' if auto else '0' }}">
    <input type="hidden" name="calc_done" id="calc_done" value="{{ '1' if calc_done else '0' }}">

    <div class="card grid">
      <div>
        <label>{{ txt.car }}</label>
        <select name="model_key" onchange="onCarChange()">
          {% for m in vehicles %}
            <option value="{{ m.key }}" {{ 'selected' if m.key == car.key else '' }}>{{ m.label }}</option>
          {% endfor %}
        </select>
      </div>
      <div>
        <label>{{ txt.custom }}</label>
        <input type="text" id="custom_model" name="custom_model" value="{{ custom_model }}">
      </div>
    </div>

    <div class="card">
      <h2>{{ txt.symptom }}</h2>
      <div class="muted" style="margin-bottom:8px;">{{ txt.dup_warn }}</div>
      <div id="rows">
        {% for item in sym_items %}
          <div class="row" data-r>
            <div>
              <label>{{ txt.node }}</label>
              <select class="nid" onchange="onNodeChange(this)">
                {% for n in node_list %}
                  <option value="{{ n.id }}" {{ 'selected' if n.id == item.nid else '' }}>{{ n.title }}</option>
                {% endfor %}
              </select>
            </div>
            <div>
              <label>{{ txt.symptom }}</label>
              <select class="sraw" name="sym" onchange="refreshSymLocks()">
                {% for opt in sym_map.get(item.nid, []) %}
                  {% set val = item.nid ~ '::' ~ opt.raw %}
                  <option value="{{ val }}" {{ 'selected' if opt.raw == item.raw else '' }}>{{ opt.label }}</option>
                {% endfor %}
              </select>
            </div>
            <button class="btn" type="button" onclick="delRow(this)">{{ txt.del_sym }}</button>
          </div>
        {% endfor %}
      </div>
      <div class="actions">
        <button class="btn" id="addSymBtn" type="button" onclick="addRow()">{{ txt.add_sym }}</button>
        <button class="btn btn-pri" type="button" onclick="showCauses(false)">{{ txt.show_causes }}</button>
        <button class="btn" type="button" onclick="showCauses(true)">{{ txt.auto_pick }}</button>
      </div>
    </div>

    {% if groups %}
      <div class="card">
        <h2>{{ txt.causes_title }}</h2>
        {% for g in groups %}
          <div style="margin-bottom:14px;">
            <div><strong>{{ g.sym_label }}</strong> <span class="muted">({{ g.node_title }})</span> — <span class="prob">100%</span></div>
            <div class="causes">
              {% for c in g.causes %}
                <label class="cause {{ 'oem-pref' if c.oem_required else '' }}">
                  <input type="checkbox" name="picked" value="{{ c.uid }}" {{ 'checked' if c.uid in picked else '' }} onchange="onManualPick()">
                  <strong>{{ c.title }}</strong> — <span class="prob">{{ c.prob }}%</span>
                  <div class="muted">{{ txt.labor }}: {{ c.labor_s }} · {{ txt.parts }} ({{ txt.aftermarket }}): {{ c.parts_after_s }}</div>
                  {% if c.oem_required %}<div class="oem-badge">{{ txt.oem_pref }}</div>{% endif %}
                </label>
              {% endfor %}
            </div>
          </div>
        {% endfor %}
      </div>

      <div class="card">
        <h2>{{ txt.parts_choice_title }}</h2>
        {% if selected_causes %}
          {% for sc in selected_causes %}
            {% set cur_type = part_choices.get(sc.uid, 'oem' if sc.oem_required else 'aftermarket') %}
            <div class="pick-row">
              <div>
                <strong>{{ sc.title }}</strong> <span class="prob">({{ sc.prob }}%)</span>
                <div class="muted">{{ sc.sym_label }} · {{ txt.labor }}: {{ sc.labor_s }}</div>
              </div>
              <div style="min-width:200px;">
                <select name="ptype_{{ sc.uid }}" onchange="onPartTypeChange()">
                  <option value="aftermarket" {{ 'selected' if cur_type == 'aftermarket' else '' }}>{{ txt.aftermarket }} ({{ sc.parts_after_s }})</option>
                  <option value="oem" {{ 'selected' if cur_type == 'oem' else '' }}>{{ txt.oem }} ({{ sc.parts_oem_s }})</option>
                </select>
              </div>
            </div>
          {% endfor %}
          <div class="actions">
            <button class="btn btn-ok" type="button" onclick="calcPrice()">{{ txt.calc_btn }}</button>
          </div>
        {% else %}
          <div class="muted">{{ txt.empty }}</div>
        {% endif %}
      </div>
    {% endif %}

    {% if calc_done and calc_items %}
      <div class="card">
        <h2>{{ txt.estimate_title }}</h2>
        {% for ci in calc_items %}
          <div class="pick-row">
            <div><strong>{{ ci.title }}</strong> <span class="muted">[{{ ci.type_label }}]</span></div>
            <div>{{ txt.labor }}: <strong>{{ ci.labor_s }}</strong> · {{ txt.parts }}: <strong>{{ ci.parts_s }}</strong> · {{ txt.total }}: <span class="prob">{{ ci.total_s }}</span></div>
          </div>
        {% endfor %}
        <div style="margin-top:10px; font-size:16px;">
          <strong>{{ txt.total }}:</strong> {{ txt.labor }} <strong>{{ totals.labor_s }}</strong> + {{ txt.parts }} <strong>{{ totals.parts_s }}</strong> = <span class="prob">{{ totals.total_s }}</span>
        </div>
      </div>
    {% endif %}
  </form>

  {% if calc_done and calc_items %}
    <form class="card" action="{{ url_for('create_booking_route') }}" method="post">
      <h2>{{ txt.booking_title }}</h2>
      <div class="grid">
        <div><label>{{ txt.client_name }}</label><input type="text" name="client_name" required></div>
        <div><label>{{ txt.phone }}</label><input type="text" name="phone" required placeholder="+7 777 ..."></div>
        <div><label>{{ txt.plate_vin }}</label><input type="text" name="plate_vin" placeholder="123 ABC 02 / VIN"></div>
        <div><label>{{ txt.visit_date }}</label><input type="date" name="visit_date" value="{{ today }}"></div>
      </div>
      <div style="margin-top:10px;">
        <label>{{ txt.notes }}</label>
        <input type="text" name="notes">
      </div>
      <div class="actions">
        <button class="btn btn-ok" type="submit">{{ txt.save_booking }}</button>
      </div>
    </form>
  {% endif %}
</div>

<script>
  const SYM_MAP = {{ sym_map | tojson }};
  const NODES = {{ node_list | tojson }};

  function allUsedValues(exceptSelect) {
    const used = new Set();
    document.querySelectorAll("#rows .sraw").forEach(sel => {
      if (sel !== exceptSelect && sel.value) used.add(sel.value);
    });
    return used;
  }

  function firstFreePair() {
    const used = allUsedValues(null);
    for (const n of NODES) {
      for (const o of (SYM_MAP[n.id] || [])) {
        const val = n.id + "::" + o.raw;
        if (!used.has(val)) return { nid: n.id, val };
      }
    }
    return null;
  }

  function fillSyms(sel, nid, curRaw) {
    const list = SYM_MAP[nid] || [];
    const used = allUsedValues(sel);
    sel.innerHTML = "";
    let pickedAny = false;
    list.forEach(o => {
      const val = nid + "::" + o.raw;
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = o.label;
      if (used.has(val) && o.raw !== curRaw) {
        opt.disabled = true;
      } else if (o.raw === curRaw && !pickedAny) {
        opt.selected = true;
        pickedAny = true;
      }
      sel.appendChild(opt);
    });
    if (!pickedAny) {
      const freeOpt = Array.from(sel.options).find(op => !op.disabled);
      if (freeOpt) freeOpt.selected = true;
    }
  }

  function refreshSymLocks() {
    document.querySelectorAll("#rows [data-r]").forEach(row => {
      const nidSel = row.querySelector(".nid");
      const symSel = row.querySelector(".sraw");
      const curRaw = symSel.value.includes("::") ? symSel.value.split("::", 2)[1] : "";
      fillSyms(symSel, nidSel.value, curRaw);
    });
    const addBtn = document.getElementById("addSymBtn");
    if (addBtn) addBtn.disabled = (firstFreePair() === null);
  }

  function onNodeChange(nidSel) {
    const row = nidSel.closest("[data-r]");
    const symSel = row.querySelector(".sraw");
    const nid = nidSel.value;
    const used = allUsedValues(symSel);
    const freeItem = (SYM_MAP[nid] || []).find(o => !used.has(nid + "::" + o.raw));
    if (!freeItem) {
      const fallback = firstFreePair();
      if (fallback) {
        nidSel.value = fallback.nid;
        fillSyms(symSel, fallback.nid, fallback.val.split("::", 2)[1]);
      }
    } else {
      fillSyms(symSel, nid, freeItem.raw);
    }
    refreshSymLocks();
  }

  function addRow() {
    const nextPair = firstFreePair();
    if (!nextPair) return;
    const box = document.getElementById("rows");
    const div = document.createElement("div");
    div.className = "row";
    div.setAttribute("data-r", "1");
    div.innerHTML = `<div><label>{{ txt.node }}</label><select class="nid" onchange="onNodeChange(this)">${NODES.map(n=>`<option value="${n.id}">${n.title}</option>`).join("")}</select></div><div><label>{{ txt.symptom }}</label><select class="sraw" name="sym" onchange="refreshSymLocks()"></select></div><button class="btn" type="button" onclick="delRow(this)">{{ txt.del_sym }}</button>`;
    box.appendChild(div);
    div.querySelector(".nid").value = nextPair.nid;
    fillSyms(div.querySelector(".sraw"), nextPair.nid, nextPair.val.split("::", 2)[1]);
    refreshSymLocks();
  }

  function delRow(btn) {
    if (document.querySelectorAll("#rows [data-r]").length > 1) {
      btn.closest("[data-r]").remove();
      refreshSymLocks();
    }
  }

  function onCarChange() {
    const customInput = document.getElementById("custom_model");
    if (customInput) customInput.value = "";
    document.getElementById("stage").value = "symptoms";
    document.getElementById("auto").value = "0";
    document.getElementById("calc_done").value = "0";
    document.getElementById("f").submit();
  }

  function onManualPick() {
    document.getElementById("auto").value = "0";
    document.getElementById("calc_done").value = "0";
    document.getElementById("f").submit();
  }

  function onPartTypeChange() {
    document.getElementById("calc_done").value = "0";
  }

  function showCauses(isAuto) {
    document.getElementById("stage").value = "causes";
    document.getElementById("auto").value = isAuto ? "1" : "0";
    document.getElementById("calc_done").value = "0";
    document.getElementById("f").submit();
  }

  function calcPrice() {
    document.getElementById("stage").value = "causes";
    document.getElementById("calc_done").value = "1";
    document.getElementById("f").submit();
  }

  refreshSymLocks();
</script>
</body>
</html>
"""

BOOKINGS_HTML = """<!doctype html>
<html lang="{{ lang }}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ txt.bookings_nav }}</title>
  <style>
    body { margin:0; font-family:system-ui,sans-serif; background:#0d1117; color:#e6edf3; }
    .wrap { max-width:1080px; margin:0 auto; padding:20px 16px 56px; }
    .card { background:#161b22; border:1px solid #30363d; border-radius:12px; padding:16px; margin-bottom:14px; }
    .top { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px; }
    .btn { padding:7px 12px; border-radius:8px; border:1px solid #30363d; background:#21262d; color:#e6edf3; cursor:pointer; font-size:13px; text-decoration:none; display:inline-block; }
    .btn-del { background:#3b151a; border-color:#7f1d1d; color:#fca5a5; }
    input, select { padding:8px 10px; border-radius:8px; border:1px solid #30363d; background:#0d1117; color:#e6edf3; }
    .prob { color:#f59e0b; font-weight:700; }
    .muted { color:#8b949e; font-size:12px; }
  </style>
</head>
<body>
<div class="wrap">
  <div class="card top">
    <strong>{{ txt.bookings_nav }} ({{ bookings | length }})</strong>
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      <a class="btn" href="{{ url_for('home') }}">{{ txt.title }}</a>
      <a class="btn" href="{{ url_for('set_lang', code='ru') }}">RU</a>
      <a class="btn" href="{{ url_for('set_lang', code='kk') }}">KK</a>
      <a class="btn" href="{{ url_for('set_lang', code='en') }}">EN</a>
    </div>
  </div>

  <form class="card top" method="get" action="{{ url_for('bookings_page') }}">
    <div style="display:flex; gap:8px; flex-wrap:wrap;">
      <input type="text" name="q" value="{{ q }}" placeholder="{{ txt.bookings_search_ph }}">
      <select name="status">
        <option value="">{{ txt.all_statuses }}</option>
        {% for st in statuses %}
          <option value="{{ st }}" {{ 'selected' if st == status else '' }}>{{ status_labels[st][lang] }}</option>
        {% endfor %}
      </select>
      <button class="btn" type="submit">{{ txt.search_btn }}</button>
    </div>
  </form>

  {% for b in bookings %}
    <div class="card">
      <div class="top">
        <div>
          <strong>#{{ b.id }} · {{ b.client_name }}</strong> — <span class="prob">{{ b.car_label }}</span>
          <div class="muted">{{ txt.phone_lbl }}: {{ b.phone }} · {{ txt.plate_lbl }}: {{ b.plate_or_vin or '—' }} · {{ txt.visit_lbl }}: {{ b.visit_date }} · {{ txt.created_lbl }}: {{ b.created_at }}</div>
        </div>
        <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
          <form method="post" action="{{ url_for('set_booking_status', booking_id=b.id) }}" style="display:flex; gap:6px;">
            <select name="status">
              {% for st in statuses %}
                <option value="{{ st }}" {{ 'selected' if st == b.status else '' }}>{{ status_labels[st][lang] }}</option>
              {% endfor %}
            </select>
            <button class="btn" type="submit">OK</button>
          </form>
          <form method="post" action="{{ url_for('delete_booking_route', booking_id=b.id) }}">
            <button class="btn btn-del" type="submit">{{ txt.delete_btn }}</button>
          </form>
        </div>
      </div>
      <div class="muted" style="margin-top:8px;">{{ txt.symptoms_lbl }}: {{ b.symptoms | join(', ') }}</div>
      <div style="margin-top:6px;">
        {% for it in b.items %}
          <div class="muted">• {{ it.title }} [{{ it.type_label }}] — {{ it.total_s }}</div>
        {% endfor %}
      </div>
      <div style="margin-top:8px;">
        <strong>{{ txt.total }}:</strong> <span class="prob">{{ fmt_kzt(b.grand_total) }}</span>
        {% if b.notes %}<span class="muted"> · {{ b.notes }}</span>{% endif %}
      </div>
    </div>
  {% else %}
    <div class="card muted">{{ txt.no_bookings }}</div>
  {% endfor %}
</div>
</body>
</html>
"""