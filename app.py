"""
SPK Pemilihan Ketua UKM Pramuka (AHP-SAW) - Aplikasi Web Flask (Jinja2 + OpenPyXL).
Menegakkan RBAC 2 Role:
- Role 1 (Operator Data - Tekpram & Giat Ops): Data Mentah & Konversi Kriteria (Tanpa akses AHP/SAW/Sensitivitas/Shortlist)
- Role 2 (Tim Formatur / BPH): Read-Only Data Mentah/Kriteria, Atur & Kunci AHP -> Hitung SAW -> Audit Excel -> Sensitivitas -> 8 Besar Final
"""

from copy import deepcopy
from functools import wraps
import os
from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for

from app_data_preview import (
    AHP_FRIENDLY_SLIDERS,
    CRITERIA_METADATA,
    DATASET_META,
    EXCEL_GLOBAL_MAX,
    OPERATOR_CANDIDATES,
    SENSITIVITY_SCENARIOS,
    build_candidate_from_raw,
    format_comma,
)
from spk_engine import (
    PRESTASI_ORDINAL_MAP,
    build_pairwise_from_sliders,
    compute_ahp_matrix,
    compute_saw_pipeline,
    generate_open_recap_xlsx,
    generate_raw_template_xlsx,
)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "spk-pramuka-upnvjt-dev-2026")

# State CRUD dalam memori pratinjau aplikasi
CANDIDATE_STORE = deepcopy(OPERATOR_CANDIDATES)

ROLE_META = {
    "operator_data": {
        "key": "operator_data",
        "title": "Role 1: Operator Data (Tekpram & Giat Ops)",
        "short": "Operator Data",
        "username": "giatops.admin@racana",
        "desc": "Input, ubah, dan hapus data mentah (absensi, proker, delegasi 5 tingkat, prestasi, SKU), lalu lihat hasil konversi kriteria C1-C5. Tanpa akses hasil AHP/SAW.",
    },
    "tim_formatur": {
        "key": "tim_formatur",
        "title": "Role 2: Tim Formatur / BPH",
        "short": "Tim Formatur",
        "username": "formatur.ketua@racana",
        "desc": "Read-only data mentah & kriteria, atur lalu kunci bobot AHP, hitung peringkat SAW, cek Audit Excel, uji sensitivitas, dan pilih 8 Besar Final.",
    },
}


def get_current_role():
    role = session.get("role", "tim_formatur")
    return role if role in ROLE_META else "tim_formatur"


def login_required_preview(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def formatur_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        if get_current_role() != "tim_formatur":
            return render_template("rbac_locked.html", active_nav="", reason="formatur_only"), 403
        return view(*args, **kwargs)

    return wrapped


def operator_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        if get_current_role() != "operator_data":
            flash("Wewenang perubahan data mentah khusus untuk Role 1 (Operator Data: Tekpram & Giat Ops).", "error")
            return redirect(url_for("data_candidates")), 403
        return view(*args, **kwargs)

    return wrapped


def get_session_ahp_sliders():
    default = {"c1_c2": 2.0, "c1_c3": 3.0, "c1_c4": 3.0, "c2_c5": 1.0}
    saved = session.get("ahp_sliders")
    if isinstance(saved, dict) and all(k in saved for k in default):
        return saved
    return default


def get_active_ahp_bundle():
    sl = get_session_ahp_sliders()
    mat = build_pairwise_from_sliders(sl["c1_c2"], sl["c1_c3"], sl["c1_c4"], sl["c2_c5"])
    ahp_res = compute_ahp_matrix(mat)
    # Bentuk struktur siap render + metadata kriteria
    weight_cards = []
    for idx, meta in enumerate(CRITERIA_METADATA):
        w = ahp_res["weights"][idx]
        weight_cards.append({
            "code": meta["code"],
            "name": meta["name"],
            "category": meta["category"],
            "scale": meta["scale"],
            "scale_short": meta["raw_rule"],
            "weight": w,
            "weight_str": f"{w:.4f}".replace(".", ","),
            "pct": f"{w * 100:.2f}%".replace(".", ","),
            "pct_short": f"{w * 100:.1f}%".replace(".", ","),
            "bar_color": meta["bar_color"],
            "bar_pct": min(100, int(round((w / 0.5) * 100))),
        })

    # Urutan tampil prioritas menurun (atau urutan C1..C5 di tabel audit)
    weight_cards_sorted = sorted(weight_cards, key=lambda x: x["weight"], reverse=True)
    return {
        "sliders": sl,
        "res": ahp_res,
        "weight_cards": weight_cards,
        "weight_cards_sorted": weight_cards_sorted,
        "cr_pct": f"{ahp_res['cr'] * 100:.2f}%".replace(".", ","),
        "cr_str": f"{ahp_res['cr']:.4f}".replace(".", ","),
        "ci_str": f"{ahp_res['ci']:.4f}".replace(".", ","),
        "lambda_str": f"{ahp_res['lambda_max']:.4f}".replace(".", ","),
        "ri_str": f"{ahp_res['ri']:.2f}".replace(".", ","),
    }


def build_saw_view_rows(ahp_bundle, mask_anon=False):
    saw_res = compute_saw_pipeline(CANDIDATE_STORE, ahp_bundle["res"]["weights"], EXCEL_GLOBAL_MAX)
    weights = ahp_bundle["res"]["weights"]
    max_vals = saw_res["max_vals"]
    view_rows = []
    for r in saw_res["rows"]:
        display_name = f"Kandidat {r['code']}" if mask_anon else r["name"]
        bd_items = []
        for idx, meta in enumerate(CRITERIA_METADATA):
            pt = r["wr"][idx] * 100.0
            r_disp = f"{r['r'][idx]:.4f}".replace(".", ",")
            w_pct = f"{weights[idx] * 100:.2f}%".replace(".", ",")
            raw_str = [
                f"{format_comma(r['c1'])}% ({r['raw_hadir']}/16x)",
                f"{format_comma(r['c2'])}% ({r['raw_proker']}/12)",
                f"{r['c3']} Poin ({r['raw_delegasi']['summary']})",
                f"Ordinal {r['c4']} ({r['raw_prestasi']})",
                f"{format_comma(r['c5'])}% ({r['raw_sku']}/24)",
            ][idx]
            bd_items.append({
                "label": f"{meta['code']} • {meta['name']}",
                "raw": raw_str,
                "r_disp": r_disp,
                "wr_disp": f"{r['wr'][idx]:.4f}".replace(".", ","),
                "math": f"R={r_disp} × {w_pct}",
                "pt": f"+{pt:.2f}".replace(".", ","),
                "pct": min(100, int(round(r["r"][idx] * 100))),
                "color": meta["bar_color"],
            })
        formula_sum = " + ".join(f"{r['wr'][i]*100:.2f}".replace(".", ",") for i in range(5)) + f" = {r['score_100']} ({r['vi_str']})"
        view_rows.append({
            **r,
            "rank": r["computed_rank"],
            "name": display_name,
            "real_name": r["name"],
            "vi": r["vi_str"],
            "breakdown": sorted(bd_items, key=lambda x: float(x["pt"].replace("+", "").replace(",", ".")), reverse=True),
            "formula_sum": formula_sum,
        })
    return {"max_vals": max_vals, "rows": view_rows}


@app.context_processor
def inject_ui_context():
    role_key = get_current_role()
    return {
        "current_role": role_key,
        "role_info": ROLE_META[role_key],
        "meta": DATASET_META,
        "privacy_anon": bool(session.get("privacy_anon", False)),
        "privacy_hide_npm": bool(session.get("privacy_hide_npm", False)),
        "ahp_locked": bool(session.get("ahp_locked", False)),
        "saw_computed": bool(session.get("saw_computed", False)),
    }


@app.route("/")
def index():
    if session.get("logged_in"):
        if get_current_role() == "operator_data":
            return redirect(url_for("data_candidates"))
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        selected_role = request.form.get("role", "tim_formatur")
        if selected_role not in ROLE_META:
            selected_role = "tim_formatur"
        session["logged_in"] = True
        session["role"] = selected_role
        # Reset gate AHP/SAW pada sesi login baru Tim Formatur
        session.setdefault("ahp_locked", False)
        session.setdefault("saw_computed", False)
        if selected_role == "operator_data":
            return redirect(url_for("data_candidates"))
        return redirect(url_for("dashboard"))

    return render_template("login.html", roles=ROLE_META)


@app.route("/switch-role/<role_key>")
def switch_role(role_key):
    if role_key in ROLE_META:
        session["logged_in"] = True
        session["role"] = role_key
    target = "data_candidates" if role_key == "operator_data" else "dashboard"
    return redirect(url_for(target))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/panduan")
@login_required_preview
def guide():
    return render_template("guide.html", active_nav="guide")


@app.route("/dashboard")
@formatur_required
def dashboard():
    ahp_bundle = get_active_ahp_bundle()
    saw_computed = bool(session.get("saw_computed", False))
    ahp_locked = bool(session.get("ahp_locked", False))
    anon = bool(session.get("privacy_anon", False))
    top_candidates = build_saw_view_rows(ahp_bundle, mask_anon=anon)["rows"][:5] if saw_computed else []

    return render_template(
        "dashboard.html",
        active_nav="dashboard",
        ahp=ahp_bundle,
        top_candidates=top_candidates,
        ahp_locked=ahp_locked,
        saw_computed=saw_computed,
    )


def parse_raw_candidate_form(form, existing_code=None):
    """Validasi input MENTAH Tekpram & Giat Ops lalu konversi ke C1-C5 via spk_engine."""
    code = (existing_code or form.get("code", "")).strip().upper()
    name = form.get("name", "").strip()
    npm = form.get("npm", "").strip()
    angkatan = form.get("angkatan", "2024").strip()
    unit = form.get("unit", "Putra").strip()
    status = form.get("status", "Sah & Lengkap").strip()
    prestasi_label = form.get("raw_prestasi", "Tidak Ada / Peserta").strip()

    if not code or not name or not npm:
        return None, "Kode kandidat, nama lengkap, dan NPM wajib diisi."
    if unit not in ("Putra", "Putri"):
        return None, "Satuan harus Putra atau Putri."
    if prestasi_label not in PRESTASI_ORDINAL_MAP:
        return None, "Kategori prestasi tidak valid."

    try:
        ang_int = int(angkatan)
        raw_hadir = int(form.get("raw_hadir", 0))
        raw_proker = int(form.get("raw_proker", 0))
        del_int = int(form.get("del_internal", 0))
        del_univ = int(form.get("del_univ", 0))
        del_kwc = int(form.get("del_kwarcab", 0))
        del_kwd = int(form.get("del_kwarda", 0))
        del_kwn = int(form.get("del_kwarnas", 0))
        raw_sku = int(form.get("raw_sku", 0))
    except ValueError:
        return None, "Seluruh input jumlah mentah harus berupa bilangan bulat yang valid."

    if not (0 <= raw_hadir <= 16):
        return None, "Jumlah kehadiran latihan harus antara 0 s.d. 16 kali pertemuan."
    if not (0 <= raw_proker <= 12):
        return None, "Jumlah partisipasi program kerja harus antara 0 s.d. 12 SK proker."
    if any(x < 0 for x in (del_int, del_univ, del_kwc, del_kwd, del_kwn)):
        return None, "Jumlah penugasan delegasi tidak boleh bernilai negatif."
    if not (0 <= raw_sku <= 24):
        return None, "Poin pemenuhan SKU Pandega harus antara 0 s.d. 24 poin."

    rec = build_candidate_from_raw(
        code, name, npm, ang_int, unit,
        raw_hadir, raw_proker, del_int, del_univ, del_kwc, del_kwd, del_kwn,
        prestasi_label, raw_sku, status=status
    )
    return rec, None


@app.route("/data")
@login_required_preview
def data_candidates():
    issue_count = sum(1 for c in CANDIDATE_STORE if c["status_tone"] in ("danger", "warning"))
    anon = bool(session.get("privacy_anon", False))
    hide_npm = bool(session.get("privacy_hide_npm", False))
    view_list = deepcopy(CANDIDATE_STORE)
    for c in view_list:
        if anon:
            c["name"] = f"Kandidat {c['code']}"
        if hide_npm:
            c["npm"] = "Tersembunyi"
    return render_template(
        "data_candidates.html",
        active_nav="data",
        candidates=view_list,
        issue_count=issue_count,
        prestasi_options=list(PRESTASI_ORDINAL_MAP.keys()),
    )


@app.route("/data/template.xlsx")
@login_required_preview
def download_raw_template():
    bio = generate_raw_template_xlsx(CANDIDATE_STORE[:7])
    return send_file(
        bio,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="Template_Data_Mentah_Tekpram_GiatOps.xlsx",
    )


@app.route("/data/create", methods=["POST"])
@operator_required
def data_create():
    rec, err = parse_raw_candidate_form(request.form)
    if err:
        flash(err, "error")
        return redirect(url_for("data_candidates"))
    if any(c["code"] == rec["code"] for c in CANDIDATE_STORE):
        flash(f"Kode {rec['code']} sudah terdaftar. Gunakan kode unik lain.", "error")
        return redirect(url_for("data_candidates"))

    CANDIDATE_STORE.insert(0, rec)
    flash(
        f"Data mentah {rec['code']} ({rec['name']}) disimpan & dikonversi ke C1={rec['c1_display']}, C3={rec['c3']} poin, C4={rec['c4']}.",
        "success",
    )
    return redirect(url_for("data_candidates"))


@app.route("/data/<code>/edit", methods=["POST"])
@operator_required
def data_edit(code):
    idx = next((i for i, c in enumerate(CANDIDATE_STORE) if c["code"] == code.upper()), None)
    if idx is None:
        flash(f"Kandidat {code} tidak ditemukan.", "error")
        return redirect(url_for("data_candidates"))

    form_data = request.form.to_dict()
    if session.get("privacy_anon") and form_data.get("name", "").startswith("Kandidat "):
        form_data["name"] = CANDIDATE_STORE[idx]["name"]
    if session.get("privacy_hide_npm") and form_data.get("npm") == "Tersembunyi":
        form_data["npm"] = CANDIDATE_STORE[idx]["npm"]

    rec, err = parse_raw_candidate_form(form_data, existing_code=code)
    if err:
        flash(err, "error")
        return redirect(url_for("data_candidates"))

    CANDIDATE_STORE[idx] = rec
    flash(f"Data mentah {rec['code']} diperbarui & nilai kriteria dihitung ulang.", "success")
    return redirect(url_for("data_candidates"))


@app.route("/data/<code>/delete", methods=["POST"])
@operator_required
def data_delete(code):
    idx = next((i for i, c in enumerate(CANDIDATE_STORE) if c["code"] == code.upper()), None)
    if idx is not None:
        removed = CANDIDATE_STORE.pop(idx)
        flash(f"Kandidat {removed['code']} ({removed['name']}) telah dihapus.", "success")
    return redirect(url_for("data_candidates"))


def _slider_pos_to_ratio(pos):
    v = int(pos)
    if v == 8:
        return 1.0
    if v < 8:
        return float(9 - v)
    return 1.0 / float(v - 7)


@app.route("/ahp")
@formatur_required
def ahp_priority():
    ahp_bundle = get_active_ahp_bundle()
    sl = ahp_bundle["sliders"]
    # Bangun slider UI selaras nilai sesi
    ui_sliders = deepcopy(AHP_FRIENDLY_SLIDERS)
    ratios = [sl["c1_c2"], sl["c1_c3"], sl["c1_c4"], sl["c2_c5"]]
    labels = ["Latihan", "Latihan", "Latihan", "Proker"]
    rights = ["Proker", "Delegasi", "Prestasi", "SKU"]
    for idx, val in enumerate(ratios):
        if abs(val - 1.0) < 1e-6:
            pos = 8
            badge = "Seimbang (Sama Penting 1:1)"
        elif val > 1.0:
            mult = int(round(val))
            pos = 9 - mult
            badge = f"{labels[idx]} {mult}× Lebih Penting"
        else:
            mult = int(round(1.0 / val))
            pos = 7 + mult
            badge = f"{rights[idx]} {mult}× Lebih Penting"
        ui_sliders[idx]["slider_pos"] = pos
        ui_sliders[idx]["fill_pct"] = round((pos / 16.0) * 100)
        ui_sliders[idx]["badge"] = badge

    return render_template(
        "ahp_priority.html",
        active_nav="ahp",
        ahp=ahp_bundle,
        sliders=ui_sliders,
    )


@app.route("/ahp/lock", methods=["POST"])
@formatur_required
def ahp_lock():
    sliders = {
        "c1_c2": _slider_pos_to_ratio(request.form.get("pair_c1_c2", 7)),
        "c1_c3": _slider_pos_to_ratio(request.form.get("pair_c1_c3", 6)),
        "c1_c4": _slider_pos_to_ratio(request.form.get("pair_c1_c4", 6)),
        "c2_c5": _slider_pos_to_ratio(request.form.get("pair_c2_c5", 8)),
    }
    session["ahp_sliders"] = sliders
    bundle = get_active_ahp_bundle()
    if not bundle["res"]["is_consistent"]:
        session["ahp_locked"] = False
        session["saw_computed"] = False
        flash(f"Bobot belum dapat dikunci karena CR = {bundle['cr_pct']} melebihi batas 10%.", "error")
        return redirect(url_for("ahp_priority"))

    session["ahp_locked"] = True
    session["saw_computed"] = False  # Memastikan user menekan Hitung SAW setelah bobot baru dikunci
    flash(f"Bobot AHP sah (CR = {bundle['cr_pct']}) & berhasil dikunci. Silakan jalankan perhitungan SAW.", "success")
    return redirect(url_for("ahp_priority"))


@app.route("/ahp/unlock", methods=["POST"])
@formatur_required
def ahp_unlock():
    session["ahp_locked"] = False
    session["saw_computed"] = False
    flash("Kunci bobot AHP dibuka untuk penyesuaian ulang. Hitung ulang SAW setelah mengunci kembali.", "success")
    return redirect(url_for("ahp_priority"))


@app.route("/ahp/reset", methods=["POST"])
@formatur_required
def ahp_reset():
    session["ahp_sliders"] = {"c1_c2": 2.0, "c1_c3": 3.0, "c1_c4": 3.0, "c2_c5": 1.0}
    session["ahp_locked"] = False
    session["saw_computed"] = False
    flash("Perbandingan AHP dikembalikan ke acuan awal Excel kelompok.", "success")
    return redirect(url_for("ahp_priority"))


@app.route("/saw")
@formatur_required
def saw_ranking():
    ahp_bundle = get_active_ahp_bundle()
    ahp_locked = bool(session.get("ahp_locked", False))
    saw_computed = bool(session.get("saw_computed", False))
    anon = bool(session.get("privacy_anon", False))

    view_candidates = []
    selected_candidate = None
    if ahp_locked and saw_computed:
        saw_pack = build_saw_view_rows(ahp_bundle, mask_anon=anon)
        view_candidates = saw_pack["rows"]
        selected_code = request.args.get("breakdown", view_candidates[0]["code"] if view_candidates else "A001")
        selected_candidate = next(
            (c for c in view_candidates if c["code"] == selected_code),
            view_candidates[0] if view_candidates else None,
        )

    return render_template(
        "saw_ranking.html",
        active_nav="saw",
        ahp=ahp_bundle,
        candidates=view_candidates,
        selected=selected_candidate,
        ahp_locked=ahp_locked,
        saw_computed=saw_computed,
    )


@app.route("/saw/compute", methods=["POST"])
@formatur_required
def saw_compute():
    if not session.get("ahp_locked", False):
        flash("Kunci bobot AHP terlebih dahulu sebelum menghitung peringkat SAW.", "error")
        return redirect(url_for("ahp_priority"))
    session["saw_computed"] = True
    flash("Perhitungan SAW selesai diproses menggunakan bobot AHP terkunci.", "success")
    return redirect(url_for("saw_ranking"))


@app.route("/audit")
@formatur_required
def audit_formula():
    ahp_bundle = get_active_ahp_bundle()
    ahp_locked = bool(session.get("ahp_locked", False))
    saw_computed = bool(session.get("saw_computed", False))
    anon = bool(session.get("privacy_anon", False))

    saw_pack = build_saw_view_rows(ahp_bundle, mask_anon=anon) if (ahp_locked and saw_computed) else {"max_vals": [0, 0, 0, 0, 0], "rows": []}
    return render_template(
        "audit_formula.html",
        active_nav="audit",
        ahp=ahp_bundle,
        criteria_meta=CRITERIA_METADATA,
        saw_pack=saw_pack,
        ahp_locked=ahp_locked,
        saw_computed=saw_computed,
    )


@app.route("/sensitivity")
@formatur_required
def sensitivity():
    anon = bool(session.get("privacy_anon", False))
    scen_list = deepcopy(SENSITIVITY_SCENARIOS)
    if anon:
        for sc in scen_list:
            code_only = sc["rank1"].split()[0]
            sc["rank1"] = f"{code_only} (Kandidat Anonim)"
            for full_nm in ("Aditya Dwi Ferdianto", "Saskya Habibah", "Iman Lintang Waluyo", "Aditya"):
                sc["alert"] = sc["alert"].replace(full_nm, "Kandidat Anonim")
    return render_template(
        "sensitivity.html",
        active_nav="sens",
        scenarios=scen_list,
    )


@app.route("/plotting")
@formatur_required
def plotting():
    ahp_bundle = get_active_ahp_bundle()
    ahp_locked = bool(session.get("ahp_locked", False))
    saw_computed = bool(session.get("saw_computed", False))
    anon = bool(session.get("privacy_anon", False))

    merged_rows = build_saw_view_rows(ahp_bundle, mask_anon=anon)["rows"] if (ahp_locked and saw_computed) else []
    for idx, r in enumerate(merged_rows, start=1):
        r["is_top8"] = idx <= 8

    return render_template(
        "plotting.html",
        active_nav="plot",
        candidates=merged_rows,
        ahp_locked=ahp_locked,
        saw_computed=saw_computed,
    )


@app.route("/privacy")
@formatur_required
def privacy_export():
    ahp_bundle = get_active_ahp_bundle()
    anon = bool(session.get("privacy_anon", False))
    top5 = build_saw_view_rows(ahp_bundle, mask_anon=anon)["rows"][:5]
    return render_template(
        "privacy_export.html",
        active_nav="privacy",
        ahp=ahp_bundle,
        top5=top5,
    )


@app.route("/privacy/toggle", methods=["POST"])
@formatur_required
def privacy_toggle():
    anon = request.form.get("privacy_anon") == "on"
    hide_npm = request.form.get("privacy_hide_npm") == "on"
    session["privacy_anon"] = anon
    session["privacy_hide_npm"] = hide_npm
    status_lbl = "AKTIF di semua halaman" if anon else "DINONAKTIFKAN (nama asli tampil)"
    flash(f"Mode Privasi Global sekarang {status_lbl}.", "success")
    return redirect(url_for("privacy_export"))


@app.route("/privacy/export.xlsx")
@formatur_required
def export_open_xlsx():
    """Selalu mengekspor data TERBUKA (nama & NPM asli tidak disamarkan) untuk arsip resmi."""
    ahp_bundle = get_active_ahp_bundle()
    saw_rows = build_saw_view_rows(ahp_bundle, mask_anon=False)["rows"]
    bio = generate_open_recap_xlsx(ahp_bundle["res"], saw_rows)
    return send_file(
        bio,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="Rekap_Terbuka_SPK_AHP_SAW_UKM_Pramuka.xlsx",
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
