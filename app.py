"""
SPK Pemilihan Ketua UKM Pramuka (AHP-SAW) - Frontend Web Shell (Python Flask + Jinja2)
Mengimplementasikan desain Hi-Fi Figma (Coklat Pramuka Heritage + Progressive Disclosure).
"""

import os
from copy import deepcopy
from functools import wraps
from flask import Flask, flash, redirect, render_template, request, session, url_for

from app_data_preview import (
    AHP_BENCHMARK,
    AHP_FRIENDLY_SLIDERS,
    AHP_MATRIX_ROWS,
    DATASET_META,
    OPERATOR_CANDIDATES,
    PLOTTING_PUTRA,
    PLOTTING_PUTRI,
    SAW_AUDIT_TRACE,
    SAW_RANKED_CANDIDATES,
    SENSITIVITY_SCENARIOS,
    build_candidate_record,
)

# State CRUD dalam memori pratinjau Frontend (disiapkan sebelum fase Backend SQLite)
CANDIDATE_STORE = deepcopy(OPERATOR_CANDIDATES)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "spk-pramuka-upnvjt-dev-2026")

ROLE_META = {
    "operator_data": {
        "key": "operator_data",
        "title": "Role 1: Operator Data (Giat Ops)",
        "short": "Operator Data",
        "username": "giatops.admin@racana",
        "desc": "Kelola impor Excel (.xlsx), validasi data C1-C5, deteksi anomali NPM/angkatan, dan tinjau status konsistensi bobot AHP (read-only).",
    },
    "tim_formatur": {
        "key": "tim_formatur",
        "title": "Role 2: Tim Formatur / BPH",
        "short": "Tim Formatur",
        "username": "formatur.ketua@racana",
        "desc": "Atur prioritas AHP, tinjau peringkat SAW & Breakdown per kandidat, uji sensitivitas, plotting 10/4 Pa-Pi, dan buka Menu Audit Rumus.",
    },
}


def get_current_role():
    role = session.get("role", "tim_formatur")
    return role if role in ROLE_META else "tim_formatur"


def formatur_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        if get_current_role() != "tim_formatur":
            return render_template("rbac_locked.html", active_nav="plot"), 403
        return view(*args, **kwargs)

    return wrapped


def login_required_preview(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_ui_context():
    role_key = get_current_role()
    return {
        "current_role": role_key,
        "role_info": ROLE_META[role_key],
        "meta": DATASET_META,
        "privacy_anon": bool(session.get("privacy_anon", False)),
        "privacy_hide_npm": bool(session.get("privacy_hide_npm", False)),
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
@login_required_preview
def dashboard():
    top_putra = [c for c in SAW_RANKED_CANDIDATES if c["unit_key"] == "putra"][:3]
    top_putri = [c for c in SAW_RANKED_CANDIDATES if c["unit_key"] == "putri"][:3]
    return render_template(
        "dashboard.html",
        active_nav="dashboard",
        ahp=AHP_BENCHMARK,
        top_putra=top_putra,
        top_putri=top_putri,
    )


def parse_candidate_form(form, existing_code=None):
    """Validasi terpadu input formulir Tambah/Edit kandidat sesuai rentang PRD."""
    code = (existing_code or form.get("code", "")).strip().upper()
    name = form.get("name", "").strip()
    npm = form.get("npm", "").strip()
    angkatan = form.get("angkatan", "2024").strip()
    unit = form.get("unit", "Putra").strip()
    status = form.get("status", "Sah & Lengkap").strip()

    if not code or not name or not npm:
        return None, "Kode kandidat, nama lengkap, dan NPM wajib diisi."
    if unit not in ("Putra", "Putri"):
        return None, "Satuan harus Putra atau Putri."

    try:
        ang_int = int(angkatan)
        c1 = float(form.get("c1", 0))
        c2 = float(form.get("c2", 0))
        c3 = int(float(form.get("c3", 0)))
        c4 = int(float(form.get("c4", 1)))
        c5 = float(form.get("c5", 0))
    except ValueError:
        return None, "Nilai kriteria dan angkatan harus berupa angka yang valid."

    if not (0 <= c1 <= 100 and 0 <= c2 <= 100 and 0 <= c5 <= 100):
        return None, "Nilai C1, C2, dan C5 harus berada pada rentang 0 sampai 100%."
    if c3 < 0:
        return None, "Nilai C3 (Penugasan Delegasi) tidak boleh negatif."
    if not (1 <= c4 <= 5):
        return None, "Nilai C4 (Prestasi Kejuaraan) harus antara 1 sampai 5."

    return build_candidate_record(code, name, npm, ang_int, unit, c1, c2, c3, c4, c5, status), None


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
    )


@app.route("/data/create", methods=["POST"])
@login_required_preview
def data_create():
    rec, err = parse_candidate_form(request.form)
    if err:
        flash(err, "error")
        return redirect(url_for("data_candidates"))
    if any(c["code"] == rec["code"] for c in CANDIDATE_STORE):
        flash(f"Kode {rec['code']} sudah terdaftar. Gunakan kode unik lain.", "error")
        return redirect(url_for("data_candidates"))

    CANDIDATE_STORE.insert(0, rec)
    flash(f"Kandidat {rec['code']} ({rec['name']}) berhasil ditambahkan ke daftar.", "success")
    return redirect(url_for("data_candidates"))


@app.route("/data/<code>/edit", methods=["POST"])
@login_required_preview
def data_edit(code):
    idx = next((i for i, c in enumerate(CANDIDATE_STORE) if c["code"] == code.upper()), None)
    if idx is None:
        flash(f"Kandidat {code} tidak ditemukan.", "error")
        return redirect(url_for("data_candidates"))

    # Jika Mode Privasi aktif saat edit, pertahankan nama/NPM asli agar tidak tertimpa mask "Kandidat Axxx"
    form_data = request.form.to_dict()
    if session.get("privacy_anon") and form_data.get("name", "").startswith("Kandidat "):
        form_data["name"] = CANDIDATE_STORE[idx]["name"]
    if session.get("privacy_hide_npm") and form_data.get("npm") == "Tersembunyi":
        form_data["npm"] = CANDIDATE_STORE[idx]["npm"]

    rec, err = parse_candidate_form(form_data, existing_code=code)
    if err:
        flash(err, "error")
        return redirect(url_for("data_candidates"))

    CANDIDATE_STORE[idx] = rec
    flash(f"Data kandidat {rec['code']} ({rec['name']}) berhasil diperbarui.", "success")
    return redirect(url_for("data_candidates"))


@app.route("/data/<code>/delete", methods=["POST"])
@login_required_preview
def data_delete(code):
    if get_current_role() != "operator_data":
        flash("Hanya Role 1 (Operator Data) yang diizinkan menghapus kandidat.", "error")
        return redirect(url_for("data_candidates")), 403

    idx = next((i for i, c in enumerate(CANDIDATE_STORE) if c["code"] == code.upper()), None)
    if idx is not None:
        removed = CANDIDATE_STORE.pop(idx)
        flash(f"Kandidat {removed['code']} ({removed['name']}) telah dihapus.", "success")
    return redirect(url_for("data_candidates"))


@app.route("/ahp")
@login_required_preview
def ahp_priority():
    return render_template(
        "ahp_priority.html",
        active_nav="ahp",
        ahp=AHP_BENCHMARK,
        sliders=AHP_FRIENDLY_SLIDERS,
        matrix_rows=AHP_MATRIX_ROWS,
    )


@app.route("/saw")
@login_required_preview
def saw_ranking():
    selected_code = request.args.get("breakdown", "A001")
    anon = bool(session.get("privacy_anon", False))
    view_candidates = deepcopy(SAW_RANKED_CANDIDATES)
    if anon:
        for c in view_candidates:
            c["name"] = f"Kandidat {c['code']}"

    selected_candidate = next(
        (c for c in view_candidates if c["code"] == selected_code),
        view_candidates[0],
    )
    return render_template(
        "saw_ranking.html",
        active_nav="saw",
        candidates=view_candidates,
        selected=selected_candidate,
    )


@app.route("/audit")
@login_required_preview
def audit_formula():
    anon = bool(session.get("privacy_anon", False))
    trace_rows = deepcopy(SAW_AUDIT_TRACE)
    if anon:
        for r in trace_rows:
            code_only = r["code"].split("•")[0].strip()
            r["code"] = f"{code_only} • Kandidat Anonim"
    return render_template(
        "audit_formula.html",
        active_nav="audit",
        ahp=AHP_BENCHMARK,
        matrix_rows=AHP_MATRIX_ROWS,
        saw_rows=trace_rows,
    )


@app.route("/sensitivity")
@login_required_preview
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
    return render_template(
        "plotting.html",
        active_nav="plot",
        putra=PLOTTING_PUTRA,
        putri=PLOTTING_PUTRI,
    )


@app.route("/privacy")
@login_required_preview
def privacy_export():
    return render_template(
        "privacy_export.html",
        active_nav="privacy",
        ahp=AHP_BENCHMARK,
        top5=SAW_RANKED_CANDIDATES[:5],
    )


@app.route("/privacy/toggle", methods=["POST"])
@login_required_preview
def privacy_toggle():
    anon = request.form.get("privacy_anon") == "on"
    hide_npm = request.form.get("privacy_hide_npm") == "on"
    session["privacy_anon"] = anon
    session["privacy_hide_npm"] = hide_npm
    status_lbl = "AKTIF di semua halaman" if anon else "DINONAKTIFKAN (nama asli tampil)"
    flash(f"Mode Privasi Global sekarang {status_lbl}.", "success")
    return redirect(url_for("privacy_export"))


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
