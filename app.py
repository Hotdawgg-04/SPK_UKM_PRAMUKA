"""
SPK Pemilihan Ketua UKM Pramuka (AHP-SAW) — Backend Terintegrasi Penuh:
Python Flask + SQLite (Flask-SQLAlchemy) + Flask-Login + Werkzeug Security + OpenPyXL.

Menegakkan RBAC 2 Role Ketat sesuai PRD Versi 3.0:
- Role 1 (operator_data — Tekpram & Giat Ops / Semi-Admin Privasi):
  CRUD & Impor Excel Data Mentah -> Konversi Otomatis C1..C5, Template .xlsx Raw,
  serta Kontrol Mode Privasi Global (berdampak ke Role 1 & Role 2). Tanpa akses AHP/SAW/Ekspor hasil .xlsx.
- Role 2 (tim_formatur — Tim Formatur / BPH):
  Read-Only Data Mentah/Kriteria & Privasi, Atur & Kunci 5 Kriteria Tetap AHP -> Tombol Hitung SAW ->
  Audit Rumus Excel -> Uji Sensitivitas Dinamis -> Shortlist 8 Besar Final -> Ekspor .xlsx Terbuka.
"""

from datetime import datetime, timezone
from functools import wraps
import os
from flask import (
    Flask,
    flash,
    jsonify,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_user,
    logout_user,
)

from app_data_preview import CRITERIA_METADATA
from excel_service import (
    import_excel_file_to_db,
    seed_database_if_empty,
    sync_ahp_comparisons,
)
from models import (
    AhpComparison,
    AhpSession,
    Alternative,
    CandidateShortlist,
    Criterion,
    PrivacySetting,
    SensitivityScenario,
    User,
    db,
    format_comma_ui,
)
from spk_engine import (
    CRITERIA_SHORT_NAMES,
    MATRIX_UPPER_KEYS,
    PRESTASI_ORDINAL_MAP,
    SAATY_DROPDOWN_OPTIONS,
    build_pairwise_from_matrix_form,
    build_pairwise_from_sliders,
    compute_ahp_matrix,
    compute_next_candidate_code,
    compute_saw_pipeline,
    compute_sensitivity_analysis,
    convert_raw_to_criteria,
    format_saaty_token,
    generate_open_recap_xlsx,
    generate_raw_template_xlsx,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "spk_pramuka.db")

ROLE_META = {
    "operator_data": {
        "key": "operator_data",
        "title": "Role 1: Operator Data & Privasi (Tekpram & Giat Ops)",
        "short": "Operator Data",
        "username": "giatops.admin@racana",
        "desc": "Input/ubah/hapus & impor Excel data mentah, konversi otomatis C1-C5, serta kelola Mode Privasi Global untuk Role 1 & 2. Tanpa akses AHP/SAW/Ekspor hasil .xlsx.",
    },
    "tim_formatur": {
        "key": "tim_formatur",
        "title": "Role 2: Tim Formatur / BPH",
        "short": "Tim Formatur",
        "username": "formatur.ketua@racana",
        "desc": "Read-only data & kontrol privasi (diatur Role 1), atur & kunci bobot AHP, hitung SAW, Audit Excel, uji sensitivitas, 8 Besar Final, & Ekspor .xlsx.",
    },
}

USERNAME_ALIASES = {
    "operator": "giatops.admin@racana",
    "giatops": "giatops.admin@racana",
    "tekpram": "giatops.admin@racana",
    "formatur": "formatur.ketua@racana",
    "bph": "formatur.ketua@racana",
}

login_manager = LoginManager()
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (TypeError, ValueError):
        return None


def get_current_role() -> str:
    if current_user.is_authenticated and current_user.role in ROLE_META:
        return current_user.role
    return "tim_formatur"


def get_privacy_setting() -> PrivacySetting:
    priv = PrivacySetting.query.first()
    if priv is None:
        priv = PrivacySetting(anon_global=False, hide_npm=False, dataset_verified=False)
        db.session.add(priv)
        db.session.commit()
    return priv


def get_active_ahp_session() -> AhpSession:
    sess = AhpSession.query.filter_by(is_active=True).order_by(AhpSession.id.desc()).first()
    if sess is None:
        mat = build_pairwise_from_sliders(2.0, 3.0, 3.0, 1.0)
        res = compute_ahp_matrix(mat)
        sess = AhpSession(
            respondent_name="Tim Formatur MUSDEGA 2026",
            slider_c1_c2=2.0,
            slider_c1_c3=3.0,
            slider_c1_c4=3.0,
            slider_c2_c5=1.0,
            lambda_max=res["lambda_max"],
            ci=res["ci"],
            cr=res["cr"],
            is_consistent=res["is_consistent"],
            is_locked=False,
            saw_computed=False,
            is_active=True,
        )
        db.session.add(sess)
        db.session.flush()
        sync_ahp_comparisons(sess, mat)
        db.session.commit()
    return sess


def _load_pairwise_from_session(sess: AhpSession):
    """Ambil matriks perbandingan 5x5 persis dari tabel ahp_comparisons SQLite (fallback ke nilai sesi)."""
    criteria = Criterion.query.order_by(Criterion.id.asc()).all()
    if len(criteria) == 5:
        idx_map = {c.id: idx for idx, c in enumerate(criteria)}
        rows = AhpComparison.query.filter_by(session_id=sess.id).all()
        if len(rows) == 25:
            mat = [[1.0 if r == c else 0.0 for c in range(5)] for r in range(5)]
            valid = True
            for comp in rows:
                r_i = idx_map.get(comp.row_criterion_id)
                c_i = idx_map.get(comp.col_criterion_id)
                if r_i is None or c_i is None or float(comp.value) <= 0:
                    valid = False
                    break
                mat[r_i][c_i] = float(comp.value)
            if valid:
                return mat
    return build_pairwise_from_sliders(
        sess.slider_c1_c2,
        sess.slider_c1_c3,
        sess.slider_c1_c4,
        sess.slider_c2_c5,
    )


def build_ahp_bundle(sess: AhpSession = None) -> dict:
    sess = sess or get_active_ahp_session()
    mat = _load_pairwise_from_session(sess)
    res = compute_ahp_matrix(mat)
    matrix_tokens = [
        ["1" if r == c else format_saaty_token(mat[r][c]) for c in range(5)]
        for r in range(5)
    ]

    max_w = max(res["weights"]) if res["weights"] else 1.0
    cards = []
    for idx, meta in enumerate(CRITERIA_METADATA):
        w = res["weights"][idx]
        cards.append({
            "code": meta["code"],
            "short": CRITERIA_SHORT_NAMES[idx],
            "name": meta["name"],
            "category": meta["category"],
            "scale": meta["scale"],
            "scale_short": meta["raw_rule"],
            "weight": w,
            "weight_str": f"{w:.4f}".replace(".", ","),
            "pct": f"{w * 100:.2f}%".replace(".", ","),
            "pct_short": f"{w * 100:.1f}%".replace(".", ","),
            "bar_color": meta["bar_color"],
            "bar_pct": max(4, int(round((w / max_w) * 100))),
        })

    return {
        "session_id": sess.id,
        "res": res,
        "matrix_tokens": matrix_tokens,
        "saaty_token_set": {opt["token"] for opt in SAATY_DROPDOWN_OPTIONS},
        "weight_cards": cards,
        "weight_cards_sorted": sorted(cards, key=lambda x: x["weight"], reverse=True),
        "cr_pct": f"{res['cr'] * 100:.2f}%".replace(".", ","),
        "cr_str": f"{res['cr']:.4f}".replace(".", ","),
        "ci_str": f"{res['ci']:.4f}".replace(".", ","),
        "lambda_str": f"{res['lambda_max']:.4f}".replace(".", ","),
        "ri_str": f"{res['ri']:.2f}".replace(".", ","),
    }


def query_all_candidate_dicts(anon: bool = False, hide_npm: bool = False) -> list:
    alts = Alternative.query.order_by(Alternative.code.asc()).all()
    return [a.to_view_dict(anon=anon, hide_npm=hide_npm) for a in alts]


def build_saw_view_rows(ahp_bundle: dict, mask_anon: bool = False, hide_npm: bool = False) -> dict:
    raw_candidates = query_all_candidate_dicts(anon=False, hide_npm=hide_npm)
    saw_res = compute_saw_pipeline(raw_candidates, ahp_bundle["res"]["weights"])
    weights = ahp_bundle["res"]["weights"]
    max_vals = saw_res["max_vals"]

    view_rows = []
    for r in saw_res["rows"]:
        display_name = f"Kandidat {r['code']}" if mask_anon else r["real_name"]
        bd_items = []
        for idx, meta in enumerate(CRITERIA_METADATA):
            pt = r["wr"][idx] * 100.0
            r_disp = f"{r['r'][idx]:.4f}".replace(".", ",")
            w_pct = f"{weights[idx] * 100:.2f}%".replace(".", ",")
            raw_str = [
                f"{format_comma_ui(r['c1'])}% ({r['raw_hadir']}/16x)",
                f"{format_comma_ui(r['c2'])}% ({r['raw_proker']}/12)",
                f"{r['c3']} Poin ({r['raw_delegasi']['summary']})",
                f"Ordinal {r['c4']} ({r['raw_prestasi']})",
                f"{format_comma_ui(r['c5'])}% ({r['raw_sku']}/24)",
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

        formula_sum = (
            " + ".join(f"{r['wr'][i] * 100:.2f}".replace(".", ",") for i in range(5))
            + f" = {r['score_100']} ({r['vi_str']})"
        )
        view_rows.append({
            **r,
            "rank": r["computed_rank"],
            "name": display_name,
            "vi": r["vi_str"],
            "breakdown": sorted(
                bd_items,
                key=lambda x: float(x["pt"].replace("+", "").replace(",", ".")),
                reverse=True,
            ),
            "formula_sum": formula_sum,
        })
    return {"max_vals": max_vals, "rows": view_rows}


def persist_sensitivity_scenarios(ahp_session: AhpSession, sens_result: dict):
    """Sinkronkan hasil analisis sensitivitas S0..S10 ke tabel sensitivity_scenarios SQLite."""
    criteria_by_idx = {
        idx: c.id
        for idx, c in enumerate(Criterion.query.order_by(Criterion.id.asc()).all())
    }
    SensitivityScenario.query.filter_by(session_id=ahp_session.id).delete()
    for sc in sens_result["scenarios"]:
        c_idx = sc.get("criterion_idx")
        db.session.add(
            SensitivityScenario(
                session_id=ahp_session.id,
                target_criterion_id=criteria_by_idx.get(c_idx) if c_idx is not None else None,
                scenario_code=sc["id"],
                delta_weight=float(sc.get("delta", 0.0)),
                top1_code=sc["rank1_code"],
                top3_same=int(sc.get("top3_count", 3)),
                top10_overlap=int(sc.get("top10_count", 10)),
            )
        )


def parse_raw_candidate_form(form, existing_code=None):
    """Validasi input MENTAH Tekpram & Giat Ops lalu konversi presisi penuh ke C1-C5."""
    code = (existing_code or form.get("code", "")).strip().upper()
    name = form.get("name", "").strip()
    npm = form.get("npm", "").strip()
    angkatan = form.get("angkatan", "2024").strip()
    unit = form.get("unit", "Putra").strip()
    status = form.get("status", "Sah & Lengkap").strip()
    prestasi_label = form.get("raw_prestasi", "Tidak Ada / Peserta").strip()

    if not code or not code.startswith("A") or not code[1:].isdigit():
        return None, "Kode kandidat wajib diawali huruf 'A' diikuti angka (contoh: A107)."
    if not name or not npm:
        return None, "Nama lengkap dan NPM tidak boleh kosong."
    if unit not in ("Putra", "Putri"):
        return None, "Satuan harus Putra atau Putri."
    if status not in ("Sah & Lengkap", "Perlu Verifikasi"):
        return None, "Status validasi hanya boleh 'Sah & Lengkap' atau 'Perlu Verifikasi'."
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
        return None, "Seluruh input kehadiran, proker, delegasi, dan SKU harus berupa bilangan bulat."

    if not (0 <= raw_hadir <= 16):
        return None, "Jumlah kehadiran latihan harus antara 0 s.d. 16 kali pertemuan."
    if not (0 <= raw_proker <= 12):
        return None, "Jumlah partisipasi program kerja harus antara 0 s.d. 12 SK proker."
    if any(x < 0 for x in (del_int, del_univ, del_kwc, del_kwd, del_kwn)):
        return None, "Jumlah penugasan delegasi tidak boleh bernilai negatif."
    if not (0 <= raw_sku <= 24):
        return None, "Poin pemenuhan SKU Pandega harus antara 0 s.d. 24 poin."

    conv = convert_raw_to_criteria(
        raw_hadir, raw_proker, del_int, del_univ, del_kwc, del_kwd, del_kwn, prestasi_label, raw_sku
    )
    return {
        "code": code,
        "name": name,
        "npm": npm,
        "angkatan": ang_int,
        "gender_group": unit,
        "pangkalan": "PANGLIMA SUDIRMAN" if unit == "Putra" else "RA KARTINI",
        "jabatan_group": "Pengurus" if raw_proker >= 6 else "Anggota Biasa",
        "status": status,
        "raw_hadir": raw_hadir,
        "raw_proker": raw_proker,
        "del_internal": del_int,
        "del_univ": del_univ,
        "del_kwarcab": del_kwc,
        "del_kwarda": del_kwd,
        "del_kwarnas": del_kwn,
        "raw_prestasi": prestasi_label,
        "raw_sku": raw_sku,
        "c1": conv["c1"],
        "c2": conv["c2"],
        "c3": conv["c3"],
        "c4": conv["c4"],
        "c5": conv["c5"],
    }, None


def _save_matrix_to_session(ahp_sess: AhpSession, mat, res):
    """Sinkronkan matriks 5x5 ke ahp_comparisons sekaligus ringkasan metrik di ahp_sessions."""
    ahp_sess.slider_c1_c2 = float(mat[0][1])
    ahp_sess.slider_c1_c3 = float(mat[0][2])
    ahp_sess.slider_c1_c4 = float(mat[0][3])
    ahp_sess.slider_c2_c5 = float(mat[1][4])
    ahp_sess.lambda_max = res["lambda_max"]
    ahp_sess.ci = res["ci"]
    ahp_sess.cr = res["cr"]
    ahp_sess.is_consistent = res["is_consistent"]
    sync_ahp_comparisons(ahp_sess, mat)


def login_required_db(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def formatur_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        if get_current_role() != "tim_formatur":
            return render_template("rbac_locked.html", active_nav="", reason="formatur_only"), 403
        return view(*args, **kwargs)

    return wrapped


def operator_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("login"))
        if get_current_role() != "operator_data":
            return render_template("rbac_locked.html", active_nav="", reason="operator_only"), 403
        return view(*args, **kwargs)

    return wrapped


def _utcnow_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _compute_saw_is_stale(priv: PrivacySetting, ahp_sess: AhpSession) -> bool:
    if not ahp_sess.saw_computed or not priv.data_modified_at:
        return False
    if ahp_sess.saw_computed_at is None:
        return True
    return priv.data_modified_at > ahp_sess.saw_computed_at


def _build_notifications(
    role_key: str,
    priv: PrivacySetting,
    ahp_sess: AhpSession,
    issue_count: int,
    shortlist_count: int,
) -> list:
    """Bangun daftar notifikasi live dari state SQLite sesuai peran (tanpa tabel log terpisah)."""
    items = []
    saw_is_stale = _compute_saw_is_stale(priv, ahp_sess)

    if role_key == "operator_data":
        if issue_count > 0:
            items.append({
                "level": "warning",
                "title": f"{issue_count} data kandidat perlu verifikasi",
                "detail": "Periksa kandidat berstatus Perlu Verifikasi sebelum data disahkan.",
                "href": url_for("data_candidates"),
                "action_label": "Tinjau Data",
            })
        if not priv.dataset_verified:
            items.append({
                "level": "warning" if issue_count == 0 else "info",
                "title": "Dataset belum ditandai terverifikasi",
                "detail": "Klik Tandai Terverifikasi di halaman Data Mentah agar Tim Formatur tahu data sudah final.",
                "href": url_for("data_candidates"),
                "action_label": "Buka Data Mentah",
            })
        return items

    # Role 2 (Tim Formatur / BPH): Status Verifikasi Data + 3 Poin Kesiapan & Sinkronisasi Keputusan
    if issue_count > 0:
        items.append({
            "level": "warning",
            "title": f"{issue_count} data kandidat belum terverifikasi",
            "detail": "Operator Data masih memiliki kandidat berstatus Perlu Verifikasi. Tinjau sebelum penetapan akhir.",
            "href": url_for("data_candidates"),
            "action_label": "Lihat Data",
        })
    elif not priv.dataset_verified:
        items.append({
            "level": "warning",
            "title": "Dataset belum disahkan Operator Data",
            "detail": "Ada pembaruan atau data belum ditandai terverifikasi oleh Role 1 (Tekpram & Giat Ops).",
            "href": url_for("data_candidates"),
            "action_label": "Cek Data",
        })

    # A.1 — Data berubah setelah Hitung SAW terakhir
    if saw_is_stale:
        items.append({
            "level": "danger",
            "title": "Data berubah setelah Hitung SAW",
            "detail": "Data kandidat diperbarui pasca-perhitungan terakhir. Hitung ulang SAW & perbarui Shortlist 8 Besar.",
            "href": url_for("saw_ranking"),
            "action_label": "Hitung Ulang SAW",
        })

    # A.2 — Gate tahapan AHP & SAW
    if not ahp_sess.is_locked and not ahp_sess.is_consistent:
        cr_pct_disp = f"{ahp_sess.cr * 100:.2f}%".replace(".", ",")
        items.append({
            "level": "danger",
            "title": f"Matriks AHP tidak konsisten (CR {cr_pct_disp})",
            "detail": "CR melebihi batas 10%. Perbaiki perbandingan kriteria sebelum mengunci bobot AHP.",
            "href": url_for("ahp_priority"),
            "action_label": "Perbaiki AHP",
        })
    elif not ahp_sess.is_locked:
        items.append({
            "level": "warning",
            "title": "Bobot AHP belum dikunci",
            "detail": "Kunci bobot kriteria AHP (CR ≤ 10%) terlebih dahulu untuk membuka perhitungan SAW.",
            "href": url_for("ahp_priority"),
            "action_label": "Kunci AHP",
        })
    elif not ahp_sess.saw_computed:
        items.append({
            "level": "info",
            "title": "SAW belum dihitung",
            "detail": "Bobot AHP sudah terkunci sah. Tekan Hitung Peringkat SAW Sekarang untuk memperoleh klasemen.",
            "href": url_for("saw_ranking"),
            "action_label": "Hitung SAW",
        })

    # A.3 — Shortlist 8 Besar Final belum dikonfirmasi
    if ahp_sess.is_locked and ahp_sess.saw_computed and shortlist_count == 0:
        items.append({
            "level": "info",
            "title": "Shortlist 8 Besar belum dikonfirmasi",
            "detail": "Hasil SAW sudah tersedia, namun daftar 8 Besar Final belum disimpan ke database.",
            "href": url_for("plotting"),
            "action_label": "Konfirmasi 8 Besar",
        })

    return items


def register_routes(flask_app: Flask):
    @flask_app.context_processor
    def inject_ui_context():
        role_key = get_current_role()
        priv = get_privacy_setting()
        ahp_sess = get_active_ahp_session()

        total_cands = Alternative.query.count()
        pa_count = Alternative.query.filter_by(gender_group="Putra").count()
        pi_count = Alternative.query.filter_by(gender_group="Putri").count()
        c2024 = Alternative.query.filter_by(angkatan=2024).count()
        c2025 = Alternative.query.filter_by(angkatan=2025).count()
        c2023 = Alternative.query.filter(Alternative.angkatan <= 2023).count()
        issue_count = Alternative.query.filter_by(status="Perlu Verifikasi").count()
        shortlist_count = CandidateShortlist.query.filter_by(
            session_id=ahp_sess.id, stage="top8_final"
        ).count()
        saw_is_stale = _compute_saw_is_stale(priv, ahp_sess)
        notifications = (
            _build_notifications(role_key, priv, ahp_sess, issue_count, shortlist_count)
            if current_user.is_authenticated
            else []
        )

        live_meta = {
            "total_candidates": total_cands,
            "putra_count": pa_count,
            "putri_count": pi_count,
            "cohort_2024": c2024,
            "cohort_2025": c2025,
            "cohort_2023": c2023,
        }
        return {
            "current_role": role_key,
            "role_info": ROLE_META[role_key],
            "meta": live_meta,
            "privacy_anon": bool(priv.anon_global),
            "privacy_hide_npm": bool(priv.hide_npm),
            "dataset_verified": bool(priv.dataset_verified),
            "issue_count_global": issue_count,
            "saw_is_stale": saw_is_stale,
            "ahp_locked": bool(ahp_sess.is_locked),
            "saw_computed": bool(ahp_sess.saw_computed),
            "notifications": notifications,
            "notif_count": len(notifications),
        }

    @flask_app.route("/")
    def index():
        if current_user.is_authenticated:
            if get_current_role() == "operator_data":
                return redirect(url_for("data_candidates"))
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @flask_app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            selected_role = request.form.get("role", "").strip()
            raw_username = request.form.get("username", "").strip().lower()
            raw_password = request.form.get("password")

            norm_username = USERNAME_ALIASES.get(raw_username, raw_username)
            user = None

            if norm_username:
                user = User.query.filter_by(username=norm_username).first()
            if user is None and selected_role in ROLE_META:
                user = User.query.filter_by(role=selected_role).first()

            if user is None:
                flash("Akun pengguna tidak ditemukan.", "error")
                return render_template("login.html", roles=ROLE_META), 401

            # Jika field password dikirim pada form, verifikasi hash Werkzeug
            if raw_password is not None and not user.check_password(raw_password):
                flash("Kata sandi tidak sesuai. Gunakan kredensial pengurus yang sah.", "error")
                return render_template("login.html", roles=ROLE_META), 401

            login_user(user)
            if user.role == "operator_data":
                return redirect(url_for("data_candidates"))
            return redirect(url_for("dashboard"))

        resp = make_response(render_template("login.html", roles=ROLE_META))
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
        resp.headers["Expires"] = "0"
        return resp

    @flask_app.route("/logout")
    def logout():
        logout_user()
        session.clear()
        resp = make_response(redirect(url_for("login")))
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
        return resp

    @flask_app.route("/ganti-password", methods=["GET", "POST"])
    @login_required_db
    def change_password():
        if request.method == "POST":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if not current_pw or not new_pw or not confirm_pw:
                flash("Seluruh kolom kata sandi wajib diisi.", "error")
                return render_template("change_password.html", active_nav="password"), 400
            if not current_user.check_password(current_pw):
                flash("Kata sandi saat ini tidak sesuai.", "error")
                return render_template("change_password.html", active_nav="password"), 400
            if len(new_pw) < 6:
                flash("Kata sandi baru minimal harus 6 karakter.", "error")
                return render_template("change_password.html", active_nav="password"), 400
            if new_pw == current_pw:
                flash("Kata sandi baru tidak boleh sama dengan kata sandi saat ini.", "error")
                return render_template("change_password.html", active_nav="password"), 400
            if new_pw != confirm_pw:
                flash("Konfirmasi kata sandi baru tidak cocok.", "error")
                return render_template("change_password.html", active_nav="password"), 400

            current_user.set_password(new_pw)
            db.session.commit()
            flash("Kata sandi berhasil diperbarui. Gunakan kata sandi baru saat login berikutnya.", "success")
            return redirect(url_for("change_password"))

        return render_template("change_password.html", active_nav="password")

    @flask_app.route("/panduan")
    @login_required_db
    def guide():
        return render_template("guide.html", active_nav="guide")

    @flask_app.route("/dashboard")
    @formatur_required
    def dashboard():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        priv = get_privacy_setting()
        top_candidates = (
            build_saw_view_rows(ahp_bundle, mask_anon=priv.anon_global, hide_npm=priv.hide_npm)["rows"][:5]
            if (ahp_sess.is_locked and ahp_sess.saw_computed)
            else []
        )
        return render_template(
            "dashboard.html",
            active_nav="dashboard",
            ahp=ahp_bundle,
            top_candidates=top_candidates,
            ahp_locked=ahp_sess.is_locked,
            saw_computed=ahp_sess.saw_computed,
        )

    # =====================================================================
    # ALUR 1: DATA MENTAH, IMPOR EXCEL, VERIFIKASI & KONVERSI KRITERIA
    # =====================================================================
    @flask_app.route("/data")
    @login_required_db
    def data_candidates():
        priv = get_privacy_setting()
        candidates = query_all_candidate_dicts(anon=priv.anon_global, hide_npm=priv.hide_npm)
        issue_count = sum(1 for c in candidates if c["status"] == "Perlu Verifikasi")
        next_candidate_code = compute_next_candidate_code(c["code"] for c in candidates)
        return render_template(
            "data_candidates.html",
            active_nav="data",
            candidates=candidates,
            issue_count=issue_count,
            next_candidate_code=next_candidate_code,
            prestasi_options=list(PRESTASI_ORDINAL_MAP.keys()),
        )

    @flask_app.route("/data/template.xlsx")
    @login_required_db
    def download_raw_template():
        sample = query_all_candidate_dicts(anon=False, hide_npm=False)[:10]
        bio = generate_raw_template_xlsx(sample)
        return send_file(
            bio,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Template_Data_Mentah_Tekpram_GiatOps.xlsx",
        )

    @flask_app.route("/data/import", methods=["POST"])
    @operator_required
    def data_import_excel():
        uploaded = request.files.get("excel_file")
        if uploaded is None or not uploaded.filename:
            flash("Pilih file Excel (.xlsx) terlebih dahulu sebelum mengimpor.", "error")
            return redirect(url_for("data_candidates"))
        if not uploaded.filename.lower().endswith(".xlsx"):
            flash("Hanya file berformat .xlsx yang didukung untuk impor.", "error")
            return redirect(url_for("data_candidates"))

        inserted, updated, err = import_excel_file_to_db(uploaded.stream)
        if err:
            flash(err, "error")
        else:
            flash(
                f"Impor Excel berhasil disimpan ke SQLite: {inserted} kandidat baru, {updated} kandidat diperbarui.",
                "success",
            )
        return redirect(url_for("data_candidates"))

    @flask_app.route("/data/verify", methods=["POST"])
    @operator_required
    def data_verify():
        priv = get_privacy_setting()
        priv.dataset_verified = True
        priv.updated_by = current_user.id
        db.session.commit()
        ahp_sess = get_active_ahp_session()
        issue_count = Alternative.query.filter_by(status="Perlu Verifikasi").count()
        shortlist_count = CandidateShortlist.query.filter_by(
            session_id=ahp_sess.id, stage="top8_final"
        ).count()
        notifs = _build_notifications(get_current_role(), priv, ahp_sess, issue_count, shortlist_count)
        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.accept_mimetypes.best == "application/json":
            return jsonify({
                "ok": True,
                "verified": True,
                "issue_count": issue_count,
                "notif_count": len(notifs),
                "notifications": notifs,
            })
        flash("Status verifikasi dataset berhasil disimpan ke database.", "success")
        return redirect(url_for("data_candidates"))

    @flask_app.route("/data/create", methods=["POST"])
    @operator_required
    def data_create():
        form_data = request.form.to_dict()
        raw_code = form_data.get("code", "").strip().upper()
        if form_data.get("auto_code") == "1" or not raw_code or raw_code == "AUTO":
            existing_codes = [row[0] for row in Alternative.query.with_entities(Alternative.code).all()]
            form_data["code"] = compute_next_candidate_code(existing_codes)

        rec, err = parse_raw_candidate_form(form_data)
        if err:
            flash(err, "error")
            return redirect(url_for("data_candidates"))
        if Alternative.query.filter_by(code=rec["code"]).first():
            flash(f"Kode {rec['code']} sudah terdaftar di database. Gunakan kode unik lain.", "error")
            return redirect(url_for("data_candidates"))

        alt = Alternative(**rec)
        db.session.add(alt)
        priv = get_privacy_setting()
        priv.dataset_verified = False
        priv.data_modified_at = _utcnow_naive()
        db.session.commit()

        flash(
            f"Data mentah {alt.code} ({alt.name}) tersimpan di SQLite -> C1={format_comma_ui(alt.c1)}%, C3={alt.c3} poin, C4={alt.c4}.",
            "success",
        )
        return redirect(url_for("data_candidates"))

    @flask_app.route("/data/<code>/edit", methods=["POST"])
    @operator_required
    def data_edit(code):
        alt = Alternative.query.filter_by(code=code.strip().upper()).first()
        if alt is None:
            flash(f"Kandidat {code} tidak ditemukan.", "error")
            return redirect(url_for("data_candidates"))

        priv = get_privacy_setting()
        form_data = request.form.to_dict()
        if priv.anon_global and form_data.get("name", "").startswith("Kandidat "):
            form_data["name"] = alt.name
        if priv.hide_npm and form_data.get("npm") in ("Tersembunyi", "NPM Tersembunyi", ""):
            form_data["npm"] = alt.npm

        rec, err = parse_raw_candidate_form(form_data, existing_code=alt.code)
        if err:
            flash(err, "error")
            return redirect(url_for("data_candidates"))

        for key, val in rec.items():
            if key != "code":
                setattr(alt, key, val)
        priv.dataset_verified = False
        priv.data_modified_at = _utcnow_naive()
        db.session.commit()

        flash(f"Data mentah {alt.code} diperbarui di SQLite & nilai kriteria dihitung ulang.", "success")
        return redirect(url_for("data_candidates"))

    @flask_app.route("/data/<code>/delete", methods=["POST"])
    @operator_required
    def data_delete(code):
        alt = Alternative.query.filter_by(code=code.strip().upper()).first()
        if alt is not None:
            CandidateShortlist.query.filter_by(alternative_id=alt.id).delete()
            removed_code, removed_name = alt.code, alt.name
            db.session.delete(alt)
            priv = get_privacy_setting()
            priv.dataset_verified = False
            priv.data_modified_at = _utcnow_naive()
            db.session.commit()
            flash(f"Kandidat {removed_code} ({removed_name}) telah dihapus dari database.", "success")
        return redirect(url_for("data_candidates"))

    @flask_app.route("/data/bulk-delete", methods=["POST"])
    @operator_required
    def data_bulk_delete():
        raw_codes = request.form.getlist("codes")
        codes = sorted({c.strip().upper() for c in raw_codes if c.strip()})
        if not codes:
            flash("Tidak ada kandidat yang dipilih untuk dihapus.", "error")
            return redirect(url_for("data_candidates"))

        alts = Alternative.query.filter(Alternative.code.in_(codes)).all()
        if not alts:
            flash("Kandidat yang dipilih tidak ditemukan di database.", "error")
            return redirect(url_for("data_candidates"))

        alt_ids = [a.id for a in alts]
        CandidateShortlist.query.filter(CandidateShortlist.alternative_id.in_(alt_ids)).delete(
            synchronize_session=False
        )
        removed_count = len(alts)
        for a in alts:
            db.session.delete(a)
        priv = get_privacy_setting()
        priv.dataset_verified = False
        priv.data_modified_at = _utcnow_naive()
        db.session.commit()

        flash(f"{removed_count} kandidat terpilih telah dihapus dari database.", "success")
        return redirect(url_for("data_candidates"))

    # =====================================================================
    # ALUR 2: BOBOT AHP (5 KRITERIA TETAP) -> GATE KUNCI -> HITUNG SAW
    # =====================================================================
    @flask_app.route("/ahp")
    @formatur_required
    def ahp_priority():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        return render_template(
            "ahp_priority.html",
            active_nav="ahp",
            ahp=ahp_bundle,
            saaty_options=SAATY_DROPDOWN_OPTIONS,
            criteria_meta=CRITERIA_METADATA,
            criteria_short_names=CRITERIA_SHORT_NAMES,
        )

    @flask_app.route("/ahp/draft", methods=["POST"])
    @formatur_required
    def ahp_draft_save():
        ahp_sess = get_active_ahp_session()
        if ahp_sess.is_locked:
            return jsonify({"ok": False, "error": "Bobot AHP sedang terkunci. Buka kunci terlebih dahulu."}), 409

        mat, err = build_pairwise_from_matrix_form(request.form)
        if err:
            return jsonify({"ok": False, "error": err}), 400

        res = compute_ahp_matrix(mat)
        ahp_sess.created_by = current_user.id
        ahp_sess.saw_computed = False
        ahp_sess.saw_computed_at = None
        _save_matrix_to_session(ahp_sess, mat, res)
        db.session.commit()

        return jsonify({
            "ok": True,
            "is_consistent": res["is_consistent"],
            "cr": res["cr"],
            "cr_pct": f"{res['cr'] * 100:.2f}%".replace(".", ","),
            "lambda_max": res["lambda_max"],
            "ci": res["ci"],
            "weights": res["weights"],
        })

    @flask_app.route("/ahp/lock", methods=["POST"])
    @formatur_required
    def ahp_lock():
        ahp_sess = get_active_ahp_session()
        if any(k in request.form for k in MATRIX_UPPER_KEYS):
            if not all(k in request.form for k in MATRIX_UPPER_KEYS):
                flash("Seluruh 10 sel segitiga atas matriks perbandingan wajib diisi lengkap.", "error")
                return redirect(url_for("ahp_priority"))
            mat, err = build_pairwise_from_matrix_form(request.form)
            if err:
                flash(err, "error")
                return redirect(url_for("ahp_priority"))
        else:
            mat = _load_pairwise_from_session(ahp_sess)

        res = compute_ahp_matrix(mat)
        ahp_sess.created_by = current_user.id
        _save_matrix_to_session(ahp_sess, mat, res)

        if not res["is_consistent"]:
            ahp_sess.is_locked = False
            ahp_sess.saw_computed = False
            ahp_sess.saw_computed_at = None
            CandidateShortlist.query.filter_by(session_id=ahp_sess.id).delete()
            db.session.commit()
            cr_pct_disp = f"{res['cr'] * 100:.2f}%".replace(".", ",")
            flash(
                f"CR = {cr_pct_disp} melebihi batas 10% (Tidak Konsisten). Perbaiki perbandingan sebelum mengunci bobot AHP.",
                "error",
            )
            return redirect(url_for("ahp_priority"))

        ahp_sess.is_locked = True
        ahp_sess.saw_computed = False
        ahp_sess.saw_computed_at = None
        CandidateShortlist.query.filter_by(session_id=ahp_sess.id).delete()
        db.session.commit()
        flash("Bobot AHP berhasil dikunci ke SQLite (CR ≤ 10%). Silakan jalankan perhitungan SAW.", "success")
        return redirect(url_for("ahp_priority"))

    @flask_app.route("/ahp/unlock", methods=["POST"])
    @formatur_required
    def ahp_unlock():
        ahp_sess = get_active_ahp_session()
        ahp_sess.is_locked = False
        ahp_sess.saw_computed = False
        ahp_sess.saw_computed_at = None
        CandidateShortlist.query.filter_by(session_id=ahp_sess.id).delete()
        db.session.commit()
        flash("Kunci bobot AHP dibuka untuk penyesuaian ulang. Hitung ulang SAW setelah mengunci kembali.", "success")
        return redirect(url_for("ahp_priority"))

    @flask_app.route("/ahp/reset", methods=["POST"])
    @formatur_required
    def ahp_reset():
        ahp_sess = get_active_ahp_session()
        mat = build_pairwise_from_sliders(2.0, 3.0, 3.0, 1.0)
        res = compute_ahp_matrix(mat)
        ahp_sess.is_locked = False
        ahp_sess.saw_computed = False
        ahp_sess.saw_computed_at = None
        _save_matrix_to_session(ahp_sess, mat, res)
        CandidateShortlist.query.filter_by(session_id=ahp_sess.id).delete()
        db.session.commit()
        flash("Matriks perbandingan AHP dikembalikan ke acuan awal Excel kelompok.", "success")
        return redirect(url_for("ahp_priority"))

    @flask_app.route("/saw")
    @formatur_required
    def saw_ranking():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        priv = get_privacy_setting()

        view_candidates = []
        selected_candidate = None
        if ahp_sess.is_locked and ahp_sess.saw_computed:
            saw_pack = build_saw_view_rows(
                ahp_bundle,
                mask_anon=priv.anon_global,
                hide_npm=priv.hide_npm,
            )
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
            ahp_locked=ahp_sess.is_locked,
            saw_computed=ahp_sess.saw_computed,
        )

    @flask_app.route("/saw/compute", methods=["POST"])
    @formatur_required
    def saw_compute():
        ahp_sess = get_active_ahp_session()
        if not ahp_sess.is_locked:
            flash("Kunci bobot AHP terlebih dahulu sebelum menghitung peringkat SAW.", "error")
            return redirect(url_for("ahp_priority"))

        ahp_sess.saw_computed = True
        ahp_sess.saw_computed_at = _utcnow_naive()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        all_cands = query_all_candidate_dicts(anon=False, hide_npm=False)
        sens_res = compute_sensitivity_analysis(
            all_cands,
            ahp_bundle["res"]["weights"],
            cr_pct_str=ahp_bundle["cr_pct"],
            mask_anon=False,
        )
        persist_sensitivity_scenarios(ahp_sess, sens_res)
        db.session.commit()

        flash("Perhitungan SAW & skenario sensitivitas selesai diproses dari SQLite.", "success")
        return redirect(url_for("saw_ranking"))

    @flask_app.route("/audit")
    @formatur_required
    def audit_formula():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        priv = get_privacy_setting()

        saw_pack = (
            build_saw_view_rows(ahp_bundle, mask_anon=priv.anon_global, hide_npm=priv.hide_npm)
            if (ahp_sess.is_locked and ahp_sess.saw_computed)
            else {"max_vals": [0, 0, 0, 0, 0], "rows": []}
        )
        return render_template(
            "audit_formula.html",
            active_nav="audit",
            ahp=ahp_bundle,
            criteria_meta=CRITERIA_METADATA,
            saw_pack=saw_pack,
            ahp_locked=ahp_sess.is_locked,
            saw_computed=ahp_sess.saw_computed,
        )

    @flask_app.route("/sensitivity")
    @formatur_required
    def sensitivity():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        priv = get_privacy_setting()
        all_cands = query_all_candidate_dicts(anon=False, hide_npm=priv.hide_npm)
        sens_res = compute_sensitivity_analysis(
            all_cands,
            ahp_bundle["res"]["weights"],
            cr_pct_str=ahp_bundle["cr_pct"],
            mask_anon=priv.anon_global,
        )
        if SensitivityScenario.query.filter_by(session_id=ahp_sess.id).count() == 0:
            persist_sensitivity_scenarios(ahp_sess, sens_res)
            db.session.commit()

        return render_template(
            "sensitivity.html",
            active_nav="sens",
            scenarios=sens_res["scenarios"],
            weight_matrix_rows=sens_res["weight_matrix_rows"],
            cohort_stats=sens_res["cohort_stats"],
            active_scenario=sens_res["active_scenario"],
        )

    @flask_app.route("/plotting")
    @formatur_required
    def plotting():
        ahp_sess = get_active_ahp_session()
        ahp_bundle = build_ahp_bundle(ahp_sess)
        priv = get_privacy_setting()

        merged_rows = (
            build_saw_view_rows(ahp_bundle, mask_anon=priv.anon_global, hide_npm=priv.hide_npm)["rows"]
            if (ahp_sess.is_locked and ahp_sess.saw_computed)
            else []
        )
        for idx, r in enumerate(merged_rows, start=1):
            r["is_top8"] = idx <= 8

        shortlist_confirmed = CandidateShortlist.query.filter_by(
            session_id=ahp_sess.id, stage="top8_final"
        ).count() > 0

        return render_template(
            "plotting.html",
            active_nav="plot",
            candidates=merged_rows,
            ahp_locked=ahp_sess.is_locked,
            saw_computed=ahp_sess.saw_computed,
            shortlist_confirmed=shortlist_confirmed,
        )

    @flask_app.route("/plotting/confirm", methods=["POST"])
    @formatur_required
    def plotting_confirm():
        ahp_sess = get_active_ahp_session()
        if not (ahp_sess.is_locked and ahp_sess.saw_computed):
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"ok": False, "error": "Kunci AHP dan jalankan SAW terlebih dahulu."}), 400
            flash("Kunci bobot AHP dan hitung SAW terlebih dahulu.", "error")
            return redirect(url_for("plotting"))

        ahp_bundle = build_ahp_bundle(ahp_sess)
        saw_rows = build_saw_view_rows(ahp_bundle, mask_anon=False)["rows"][:8]
        CandidateShortlist.query.filter_by(session_id=ahp_sess.id, stage="top8_final").delete()

        for idx, r in enumerate(saw_rows, start=1):
            alt = Alternative.query.filter_by(code=r["code"]).first()
            if alt:
                db.session.add(
                    CandidateShortlist(
                        session_id=ahp_sess.id,
                        alternative_id=alt.id,
                        decided_by=current_user.id,
                        rank_position=idx,
                        vi_score=float(r["vi_val"]),
                        stage="top8_final",
                        gender_group=alt.gender_group,
                        notes="Dikonfirmasi Tim Formatur (Shortlist 8 Besar Final)",
                    )
                )
        db.session.commit()

        if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.accept_mimetypes.best == "application/json":
            return jsonify({"ok": True, "count": len(saw_rows)})

        flash(f"Shortlist 8 Besar Final ({len(saw_rows)} kandidat) berhasil disimpan ke database SQLite.", "success")
        return redirect(url_for("plotting"))

    # =====================================================================
    # SEMI-ADMIN PRIVASI (KHUSUS ROLE 1) & EKSPOR .XLSX TERBUKA (ROLE 2)
    # =====================================================================
    @flask_app.route("/privacy")
    @operator_required
    def privacy_export():
        priv = get_privacy_setting()
        alts = Alternative.query.order_by(Alternative.code.asc()).limit(5).all()
        preview_rows = [
            {
                "code": a.code,
                "name": f"Kandidat {a.code}" if priv.anon_global else a.name,
                "npm_disp": "Tersembunyi" if priv.hide_npm else a.npm,
                "pangkalan": a.pangkalan,
                "unit_key": "putra" if a.gender_group == "Putra" else "putri",
                "status": a.status,
            }
            for a in alts
        ]
        return render_template(
            "privacy_export.html",
            active_nav="privacy",
            preview_rows=preview_rows,
        )

    @flask_app.route("/privacy/toggle", methods=["POST"])
    @operator_required
    def privacy_toggle():
        priv = get_privacy_setting()
        priv.anon_global = request.form.get("privacy_anon") == "on"
        priv.hide_npm = request.form.get("privacy_hide_npm") == "on"
        priv.updated_by = current_user.id
        db.session.commit()

        status_lbl = (
            "AKTIF di seluruh halaman Role 1 & Role 2"
            if priv.anon_global
            else "DINONAKTIFKAN (nama asli tampil)"
        )
        flash(f"Mode Privasi Global sekarang {status_lbl}.", "success")
        return redirect(url_for("privacy_export"))

    @flask_app.route("/privacy/export.xlsx")
    @formatur_required
    def export_open_xlsx():
        """Selalu mengekspor data TERBUKA (nama & NPM asli tidak disamarkan) untuk arsip resmi Role 2."""
        ahp_bundle = build_ahp_bundle()
        saw_rows = build_saw_view_rows(ahp_bundle, mask_anon=False, hide_npm=False)["rows"]
        bio = generate_open_recap_xlsx(ahp_bundle["res"], saw_rows)
        return send_file(
            bio,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="Rekap_Terbuka_SPK_AHP_SAW_UKM_Pramuka.xlsx",
        )


def create_app(test_config=None) -> Flask:
    flask_app = Flask(__name__)
    flask_app.config.update(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "349cefc63a8fbd58d004d895b434469e8e9402e4d26131b6175f90a49ee45425"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        flask_app.config.update(test_config)

    db.init_app(flask_app)
    login_manager.init_app(flask_app)
    register_routes(flask_app)

    with flask_app.app_context():
        seed_database_if_empty()
        legacy_rows = Alternative.query.filter(
            ~Alternative.status.in_(("Sah & Lengkap", "Perlu Verifikasi"))
        ).all()
        if legacy_rows:
            for row in legacy_rows:
                row.status = "Perlu Verifikasi"
            db.session.commit()

    return flask_app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
