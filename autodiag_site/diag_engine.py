from __future__ import annotations

import hashlib
import re
from typing import Any

from catalog import FAULT_LOOKUP, NODES, OEM_PART_MULT, SYMPTOMS_BY_NODE, VEHICLES


def fmt_kzt(val: float) -> str:
    rounded = int(round(val / 500.0) * 500)
    return f"{rounded:,}".replace(",", " ") + " ₸"


def split_100(weights: list[float]) -> list[int]:
    if not weights:
        return []
    if len(weights) == 1:
        return [100]
    total_w = sum(weights)
    exact = [w * 100.0 / total_w for w in weights]
    shares = [max(1, int(x)) for x in exact]
    delta = 100 - sum(shares)
    ranked = sorted(range(len(exact)), key=lambda i: exact[i] - int(exact[i]), reverse=True)
    for idx in ranked:
        if delta == 0:
            break
        if delta > 0:
            shares[idx] += 1
            delta -= 1
        elif shares[idx] > 1:
            shares[idx] -= 1
            delta += 1
    if sum(shares) != 100:
        shares[0] = max(1, shares[0] + (100 - sum(shares)))
    return shares


def compute_cause_limit(car_label: str, nid: str, sraw: str, available_cnt: int, auto: bool) -> int:
    if available_cnt <= 1:
        return available_cnt
    digest = hashlib.md5(f"{car_label}::{nid}::{sraw}".encode("utf-8")).hexdigest()
    seed_val = int(digest[:6], 16)
    target = (1 + (seed_val % 3)) if auto else (2 + (seed_val % 4))
    return max(1, min(target, available_cnt))


def _has_token(text: str, tokens: set[str]) -> bool:
    parts = set(re.findall(r"[a-zа-я0-9-]+", text))
    return bool(parts & tokens)


def resolve_car(key: str, custom: str) -> dict[str, Any]:
    cleaned = custom.strip()
    if cleaned:
        low = cleaned.lower()
        is_ev = _has_token(low, {"tesla", "leaf", "zeekr", "byd", "ev", "электро"})
        is_diesel = _has_token(low, {"tdi", "crdi", "diesel", "дизель", "cdi", "d-4d", "di-d"})
        has_turbo = (
            _has_token(low, {"turbo", "biturbo", "tsi", "tfsi", "aan", "aeb", "tdi", "crdi", "cdi", "kompressor", "s4", "rs"})
            and not is_ev
        )
        has_kjet = _has_token(low, {"aar", "jetronic", "230e", "ke-jet"})
        has_awd = _has_token(low, {"quattro", "4matic", "awd", "4wd", "prado", "pajero", "patrol", "forester", "x5"})
        is_hybrid = _has_token(low, {"hybrid", "prius"})

        tags: list[str] = ["ev"] if is_ev else (["diesel"] if is_diesel else ["petrol"])
        for tag, flag in (("turbo", has_turbo), ("kjet", has_kjet), ("awd", has_awd), ("hybrid", is_hybrid)):
            if flag and tag not in tags:
                tags.append(tag)

        mult = 1.05 + (0.12 if has_turbo else 0.0) + (0.08 if has_awd else 0.0) + (0.10 if (is_ev or is_hybrid) else 0.0)
        return {"label": cleaned, "key": "custom", "mult": round(mult, 2), "tags": tags}

    for vehicle in VEHICLES:
        if vehicle["key"] == key:
            return vehicle
    return VEHICLES[0]


def build_symptom_catalog(car_tags: set[str], lang: str) -> tuple[dict[str, list[dict[str, str]]], list[dict[str, str]]]:
    sym_map: dict[str, list[dict[str, str]]] = {}
    for nid, _ in NODES:
        options = [
            {"raw": s["raw"], "label": s["label"][lang]}
            for s in SYMPTOMS_BY_NODE.get(nid, [])
            if set(s["tags"]) & car_tags
        ]
        if options:
            sym_map[nid] = options
    node_list = [{"id": nid, "title": names[lang]} for nid, names in NODES if nid in sym_map]
    return sym_map, node_list


def parse_selected_symptoms(
    raw_selected: list[str],
    sym_map: dict[str, list[dict[str, str]]],
    node_list: list[dict[str, str]],
) -> list[dict[str, str]]:
    items: list[dict[str, str]] = []
    seen_pairs: set[str] = set()
    for token in raw_selected:
        if "::" not in token:
            continue
        nid, sraw = token.split("::", 1)
        if nid not in sym_map:
            continue
        valid_raws = [opt["raw"] for opt in sym_map[nid]]
        pair = f"{nid}::{sraw}"
        if sraw not in valid_raws or pair in seen_pairs:
            sraw = next((r for r in valid_raws if f"{nid}::{r}" not in seen_pairs), "")
            pair = f"{nid}::{sraw}"
        if sraw and pair not in seen_pairs:
            seen_pairs.add(pair)
            items.append({"nid": nid, "raw": sraw})

    if not items and node_list:
        first_nid = node_list[0]["id"]
        items.append({"nid": first_nid, "raw": sym_map[first_nid][0]["raw"]})
    return items


def build_cause_groups(
    sym_items: list[dict[str, str]],
    car: dict[str, Any],
    auto: bool,
    lang: str,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]], list[str]]:
    car_tags = set(car["tags"])
    car_mult = float(car["mult"])
    car_seed = int(hashlib.md5(f"{car['key']}::{car['label']}".encode("utf-8")).hexdigest()[:8], 16)
    node_titles = dict(NODES)

    groups: list[dict[str, Any]] = []
    by_uid: dict[str, dict[str, Any]] = {}
    auto_picked: list[str] = []

    for s_idx, item in enumerate(sym_items):
        nid = item["nid"]
        sraw = item["raw"]
        stpl = next((s for s in SYMPTOMS_BY_NODE.get(nid, []) if s["raw"] == sraw), None)
        if not stpl:
            continue

        scored: list[tuple[float, dict[str, Any]]] = []
        for f_idx, fid in enumerate(stpl["fault_ids"]):
            fault = FAULT_LOOKUP.get(fid)
            if not fault:
                continue
            overlap = len(set(fault["tags"]) & car_tags)
            if overlap == 0:
                continue
            car_offset = ((car_seed + s_idx * 7 + f_idx * 11) % 13) - 6
            score = max(5.0, float(fault["w"]) + overlap * 7.0 + car_offset)
            scored.append((score, fault))

        if not scored:
            continue

        scored.sort(key=lambda pair: pair[0], reverse=True)
        limit = compute_cause_limit(str(car["label"]), nid, sraw, len(scored), auto)
        chosen = scored[:limit]
        probs = split_100([w for w, _ in chosen])

        built: list[dict[str, Any]] = []
        for (_, fault), prob in zip(chosen, probs):
            uid = f"{nid}_{sraw}_{fault['id']}"
            labor = fault["labor"] * car_mult
            parts_after = fault["parts"] * car_mult
            parts_oem = parts_after * OEM_PART_MULT
            oem_req = bool(fault.get("oem_required", False))
            obj = {
                "uid": uid,
                "title": fault["title"][lang],
                "sym_label": stpl["label"][lang],
                "prob": prob,
                "oem_required": oem_req,
                "labor_val": labor,
                "parts_after_val": parts_after,
                "parts_oem_val": parts_oem,
                "labor_s": fmt_kzt(labor),
                "parts_after_s": fmt_kzt(parts_after),
                "parts_oem_s": fmt_kzt(parts_oem),
            }
            built.append(obj)
            by_uid[uid] = obj

        if auto and built:
            auto_picked.append(built[0]["uid"])

        groups.append({
            "node_title": node_titles[nid][lang],
            "sym_label": stpl["label"][lang],
            "causes": built,
        })

    return groups, by_uid, auto_picked


def calculate_estimate(
    selected_causes: list[dict[str, Any]],
    args: Any,
    saved_choices: dict[str, str],
    txt: dict[str, str],
) -> tuple[dict[str, str], list[dict[str, Any]], dict[str, float], dict[str, str]]:
    part_choices: dict[str, str] = {}
    calc_items: list[dict[str, Any]] = []
    tot_labor = 0.0
    tot_parts = 0.0

    for sc in selected_causes:
        default_type = "oem" if sc.get("oem_required") else "aftermarket"
        ptype = args.get(f"ptype_{sc['uid']}") or saved_choices.get(sc["uid"], default_type)
        if ptype not in ("aftermarket", "oem"):
            ptype = default_type
        part_choices[sc["uid"]] = ptype
        p_val = sc["parts_oem_val"] if ptype == "oem" else sc["parts_after_val"]
        l_val = sc["labor_val"]
        tot_labor += l_val
        tot_parts += p_val
        calc_items.append({
            "uid": sc["uid"],
            "title": sc["title"],
            "type": ptype,
            "type_label": txt["oem"] if ptype == "oem" else txt["aftermarket"],
            "labor_val": l_val,
            "parts_val": p_val,
            "labor_s": fmt_kzt(l_val),
            "parts_s": fmt_kzt(p_val),
            "total_s": fmt_kzt(l_val + p_val),
        })

    totals_raw = {"labor": tot_labor, "parts": tot_parts, "total": tot_labor + tot_parts}
    totals_fmt = {
        "labor_s": fmt_kzt(tot_labor),
        "parts_s": fmt_kzt(tot_parts),
        "total_s": fmt_kzt(tot_labor + tot_parts),
    }
    return part_choices, calc_items, totals_raw, totals_fmt