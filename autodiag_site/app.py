from __future__ import annotations

import os
from datetime import date
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from flask import Flask, redirect, render_template_string, request, session, url_for

from catalog import NODE_FAULTS, STATUS_LABELS, UI, VEHICLES
from db import (
    VALID_STATUSES,
    create_booking,
    delete_booking,
    list_bookings,
    search_dtc,
    update_booking_status,
)
from diag_engine import (
    build_cause_groups,
    build_symptom_catalog,
    calculate_estimate,
    fmt_kzt,
    parse_selected_symptoms,
    resolve_car,
)
from templates import BOOKINGS_HTML, HOME_HTML

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(24).hex()


def get_lang() -> str:
    lang = session.get("lang", "ru")
    return lang if lang in UI else "ru"


def _with_query(base_url: str, **extra: str) -> str:
    parts = urlsplit(base_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.pop("saved_id", None)
    query.pop("error", None)
    for k, v in extra.items():
        if v:
            query[k] = v
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


@app.route("/lang/<code>")
def set_lang(code: str):
    if code in UI:
        session["lang"] = code
    return redirect(request.referrer or url_for("home"))


@app.route("/")
def home():
    lang = get_lang()
    txt = UI[lang]

    q = request.args.get("q", "").strip()
    dtc_rows = search_dtc(q)

    model_key = request.args.get("model_key", VEHICLES[0]["key"])
    custom_model = request.args.get("custom_model", "")
    car = resolve_car(model_key, custom_model)

    sym_map, node_list = build_symptom_catalog(set(car["tags"]), lang)
    sym_items = parse_selected_symptoms(request.args.getlist("sym"), sym_map, node_list)

    stage = request.args.get("stage", "symptoms")
    auto = request.args.get("auto", "0") == "1"
    calc_done = request.args.get("calc_done", "0") == "1"
    picked_in = request.args.getlist("picked")

    groups: list[dict[str, Any]] = []
    by_uid: dict[str, dict[str, Any]] = {}
    auto_picked: list[str] = []

    if stage == "causes":
        groups, by_uid, auto_picked = build_cause_groups(sym_items, car, auto, lang)

    picked = auto_picked if auto else [u for u in picked_in if u in by_uid]
    selected_causes = [by_uid[u] for u in picked]

    saved_choices = session.get("part_choices", {})
    if not isinstance(saved_choices, dict):
        saved_choices = {}

    part_choices, calc_items, totals_raw, totals = calculate_estimate(
        selected_causes, request.args, saved_choices, txt
    )
    session["part_choices"] = part_choices

    sym_label_lookup = {
        opt["raw"]: opt["label"]
        for opts in sym_map.values()
        for opt in opts
    }
    sym_labels = [sym_label_lookup.get(it["raw"], it["raw"]) for it in sym_items]

    if calc_done and calc_items:
        session["last_estimate"] = {
            "car_label": car["label"],
            "symptoms": sym_labels,
            "items": calc_items,
            "labor_total": totals_raw["labor"],
            "parts_total": totals_raw["parts"],
            "grand_total": totals_raw["total"],
        }
        session["last_home_url"] = _with_query(request.full_path)
    else:
        session.pop("last_estimate", None)

    saved_id = request.args.get("saved_id", "").strip()
    error_msg = request.args.get("error", "").strip()

    return render_template_string(
        HOME_HTML,
        lang=lang,
        txt=txt,
        q=q,
        dtc_rows=dtc_rows,
        vehicles=VEHICLES,
        total_models=len(VEHICLES),
        total_faults=sum(len(v) for v in NODE_FAULTS.values()),
        car=car,
        custom_model=custom_model,
        node_list=node_list,
        sym_map=sym_map,
        sym_items=sym_items,
        stage=stage,
        auto=auto,
        groups=groups,
        picked=picked,
        selected_causes=selected_causes,
        part_choices=part_choices,
        calc_done=calc_done,
        calc_items=calc_items,
        totals=totals,
        today=date.today().isoformat(),
        saved_id=saved_id,
        error_msg=error_msg,
    )


@app.route("/bookings", methods=["POST"])
def create_booking_route():
    lang = get_lang()
    txt = UI[lang]
    back_url = session.get("last_home_url") or url_for("home")

    client_name = request.form.get("client_name", "").strip()
    phone = request.form.get("phone", "").strip()
    if not client_name or not phone:
        return redirect(_with_query(back_url, error=txt["err_contact"]))

    estimate = session.get("last_estimate")
    if not isinstance(estimate, dict) or not estimate.get("items"):
        return redirect(_with_query(back_url, error=txt["err_estimate"]))

    booking_id = create_booking({
        "visit_date": request.form.get("visit_date", "").strip() or date.today().isoformat(),
        "client_name": client_name,
        "phone": phone,
        "plate_or_vin": request.form.get("plate_or_vin", "").strip(),
        "car_label": estimate.get("car_label") or VEHICLES[0]["label"],
        "symptoms": estimate.get("symptoms") or [],
        "items": estimate.get("items") or [],
        "notes": request.form.get("notes", "").strip(),
    })
    session.pop("last_estimate", None)
    session.pop("last_home_url", None)
    return redirect(url_for("home", saved_id=booking_id))


@app.route("/bookings")
def bookings_page():
    lang = get_lang()
    txt = UI[lang]
    status = request.args.get("status", "").strip()
    q = request.args.get("q", "").strip()
    bookings = list_bookings(status=status, q=q)
    return render_template_string(
        BOOKINGS_HTML,
        lang=lang,
        txt=txt,
        status_labels=STATUS_LABELS,
        bookings=bookings,
        statuses=VALID_STATUSES,
        status=status,
        q=q,
        fmt_kzt=fmt_kzt,
    )


@app.route("/bookings/<int:booking_id>/status", methods=["POST"])
def set_booking_status(booking_id: int):
    status = request.form.get("status", "").strip()
    update_booking_status(booking_id, status)
    return redirect(request.referrer or url_for("bookings_page"))


@app.route("/bookings/<int:booking_id>/delete", methods=["POST"])
def delete_booking_route(booking_id: int):
    delete_booking(booking_id)
    return redirect(request.referrer or url_for("bookings_page"))


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)