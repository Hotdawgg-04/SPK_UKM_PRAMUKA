"""
Model ORM SQLAlchemy (SQLite: spk_pramuka.db) sesuai PRD Versi 3.0 Bab 6:
- users (RBAC 2 Role: operator_data vs tim_formatur, Flask-Login + Werkzeug Security)
- criteria (5 Kriteria Tetap C1..C5)
- alternatives (106 anggota aktif + input mentah Tekpram/Giops + konversi C1..C5)
- ahp_sessions & ahp_comparisons (Sesi pembobotan, status lock AHP, & status compute SAW)
- sensitivity_scenarios & candidate_shortlists (Simulasi S0..S10 & Shortlist 8 Besar Final)
- privacy_settings (Status Mode Privasi Global oleh Role 1 Semi-Admin & status verifikasi data)
"""

from datetime import datetime, timezone
from typing import Any
from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class _KwargsInitMixin:
    """Menyediakan signature __init__(**kwargs) eksplisit bagi static type checker (Pyrefly/Pyright)."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_comma_ui(val):
    v = round(float(val), 2)
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v))},0"
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


class User(_KwargsInitMixin, UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(40), nullable=False)  # 'operator_data' | 'tim_formatur'
    unit_label = db.Column(db.String(120), nullable=False, default="")
    created_at = db.Column(db.DateTime, default=_utcnow)

    def set_password(self, raw_password: str):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)


class Criterion(_KwargsInitMixin, db.Model):
    __tablename__ = "criteria"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False)  # C1..C5
    name = db.Column(db.String(120), nullable=False)
    type = db.Column(db.String(20), nullable=False, default="Benefit")
    scale_label = db.Column(db.String(80), nullable=False)
    raw_rule = db.Column(db.String(120), nullable=False, default="")
    bar_color = db.Column(db.String(20), nullable=False, default="#7C441E")
    default_weight = db.Column(db.Float, nullable=False)


class Alternative(_KwargsInitMixin, db.Model):
    __tablename__ = "alternatives"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)  # A001..A106+
    npm = db.Column(db.String(40), nullable=False)
    name = db.Column(db.String(160), nullable=False)
    angkatan = db.Column(db.Integer, nullable=False, default=2024)
    pangkalan = db.Column(db.String(80), nullable=False, default="PANGLIMA SUDIRMAN")
    gender_group = db.Column(db.String(20), nullable=False, default="Putra")  # Putra | Putri
    jurusan = db.Column(db.String(120), nullable=False, default="")
    fakultas = db.Column(db.String(120), nullable=False, default="")
    jabatan_group = db.Column(db.String(40), nullable=False, default="Anggota Biasa")
    is_ska_active = db.Column(db.Boolean, nullable=False, default=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(50), nullable=False, default="Sah & Lengkap")
    highlight = db.Column(db.String(160), nullable=False, default="")

    # Data Mentah Lapangan (Tekpram & Giat Ops)
    raw_hadir = db.Column(db.Integer, nullable=False, default=0)     # 0..16
    raw_proker = db.Column(db.Integer, nullable=False, default=0)    # 0..12
    del_internal = db.Column(db.Integer, nullable=False, default=0)  # x1
    del_univ = db.Column(db.Integer, nullable=False, default=0)      # x2
    del_kwarcab = db.Column(db.Integer, nullable=False, default=0)   # x3
    del_kwarda = db.Column(db.Integer, nullable=False, default=0)    # x4
    del_kwarnas = db.Column(db.Integer, nullable=False, default=0)   # x5
    raw_prestasi = db.Column(db.String(80), nullable=False, default="Tidak Ada / Peserta")
    raw_sku = db.Column(db.Integer, nullable=False, default=0)       # 0..24

    # Nilai Kriteria Hasil Konversi Otomatis (Presisi Penuh Floating-Point)
    c1 = db.Column(db.Float, nullable=False, default=0.0)
    c2 = db.Column(db.Float, nullable=False, default=0.0)
    c3 = db.Column(db.Integer, nullable=False, default=0)
    c4 = db.Column(db.Integer, nullable=False, default=1)
    c5 = db.Column(db.Float, nullable=False, default=0.0)

    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    def build_delegasi_summary(self) -> str:
        parts = []
        if self.del_internal:
            parts.append(f"Int:{self.del_internal}")
        if self.del_univ:
            parts.append(f"Univ:{self.del_univ}")
        if self.del_kwarcab:
            parts.append(f"Kwc:{self.del_kwarcab}")
        if self.del_kwarda:
            parts.append(f"Kwd:{self.del_kwarda}")
        if self.del_kwarnas:
            parts.append(f"Kwn:{self.del_kwarnas}")
        return ", ".join(parts) if parts else "0 Tugas"

    def compute_auto_highlight(self) -> str:
        if self.highlight:
            return self.highlight
        tags = []
        if self.c4 >= 4:
            tags.append(self.raw_prestasi)
        if self.c1 >= 85.0:
            tags.append(f"Latihan {format_comma_ui(self.c1)}%")
        if self.c2 >= 83.0:
            tags.append(f"Proker {format_comma_ui(self.c2)}%")
        if self.c3 >= 10:
            tags.append(f"Delegasi {self.c3}")
        if len(tags) < 2:
            tags.append(f"SKU {format_comma_ui(self.c5)}%")
        if len(tags) < 2:
            tags.insert(0, f"Latihan {format_comma_ui(self.c1)}%")
        return " • ".join(tags[:2])

    def to_view_dict(self, anon: bool = False, hide_npm: bool = False) -> dict:
        tone_map = {
            "Sah & Lengkap": "success",
            "Perlu Verifikasi": "warning",
        }
        unit = "Putra" if self.gender_group == "Putra" else "Putri"
        disp_name = f"Kandidat {self.code}" if anon else self.name
        disp_npm = "Tersembunyi" if hide_npm else self.npm

        return {
            "id": self.id,
            "code": self.code,
            "name": disp_name,
            "real_name": disp_name if anon else self.name,
            "npm": disp_npm,
            "real_npm": disp_npm if hide_npm else self.npm,
            "angkatan": self.angkatan,
            "unit": unit,
            "unit_key": "putra" if unit == "Putra" else "putri",
            "pangkalan": self.pangkalan,
            "jurusan": self.jurusan,
            "fakultas": self.fakultas,
            "jabatan_group": self.jabatan_group,
            "highlight": self.compute_auto_highlight(),
            "raw_hadir": self.raw_hadir,
            "raw_proker": self.raw_proker,
            "raw_delegasi": {
                "internal": self.del_internal,
                "univ": self.del_univ,
                "kwarcab": self.del_kwarcab,
                "kwarda": self.del_kwarda,
                "kwarnas": self.del_kwarnas,
                "summary": self.build_delegasi_summary(),
            },
            "raw_prestasi": self.raw_prestasi,
            "raw_sku": self.raw_sku,
            "c1": self.c1,
            "c2": self.c2,
            "c3": self.c3,
            "c4": self.c4,
            "c5": self.c5,
            "c1_display": f"{format_comma_ui(self.c1)}%",
            "c2_display": f"{format_comma_ui(self.c2)}%",
            "c3_display": f"{self.c3} Poin",
            "c4_display": f"Ordinal {self.c4}",
            "c5_display": f"{format_comma_ui(self.c5)}%",
            "status": self.status,
            "status_tone": tone_map.get(self.status, "warning"),
        }


class AhpSession(_KwargsInitMixin, db.Model):
    __tablename__ = "ahp_sessions"

    id = db.Column(db.Integer, primary_key=True)
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    respondent_name = db.Column(db.String(150), nullable=False, default="Tim Formatur MUSDEGA 2026")
    slider_c1_c2 = db.Column(db.Float, nullable=False, default=2.0)
    slider_c1_c3 = db.Column(db.Float, nullable=False, default=3.0)
    slider_c1_c4 = db.Column(db.Float, nullable=False, default=3.0)
    slider_c2_c5 = db.Column(db.Float, nullable=False, default=1.0)
    lambda_max = db.Column(db.Float, nullable=False, default=5.013256)
    ci = db.Column(db.Float, nullable=False, default=0.003314)
    cr = db.Column(db.Float, nullable=False, default=0.002959)
    is_consistent = db.Column(db.Boolean, nullable=False, default=True)
    is_locked = db.Column(db.Boolean, nullable=False, default=False)
    saw_computed = db.Column(db.Boolean, nullable=False, default=False)
    saw_computed_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)

    comparisons = db.relationship(
        "AhpComparison",
        backref="session",
        cascade="all, delete-orphan",
        lazy=True,
    )


class AhpComparison(_KwargsInitMixin, db.Model):
    __tablename__ = "ahp_comparisons"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("ahp_sessions.id"), nullable=False, index=True)
    row_criterion_id = db.Column(db.Integer, db.ForeignKey("criteria.id"), nullable=False)
    col_criterion_id = db.Column(db.Integer, db.ForeignKey("criteria.id"), nullable=False)
    value = db.Column(db.Float, nullable=False)


class SensitivityScenario(_KwargsInitMixin, db.Model):
    __tablename__ = "sensitivity_scenarios"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("ahp_sessions.id"), nullable=False, index=True)
    target_criterion_id = db.Column(db.Integer, db.ForeignKey("criteria.id"), nullable=True)
    scenario_code = db.Column(db.String(20), nullable=False)  # S0..S10
    delta_weight = db.Column(db.Float, nullable=False, default=0.0)
    top1_code = db.Column(db.String(20), nullable=False)
    top3_same = db.Column(db.Integer, nullable=False, default=3)
    top10_overlap = db.Column(db.Integer, nullable=False, default=10)


class CandidateShortlist(_KwargsInitMixin, db.Model):
    __tablename__ = "candidate_shortlists"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("ahp_sessions.id"), nullable=False, index=True)
    alternative_id = db.Column(db.Integer, db.ForeignKey("alternatives.id"), nullable=False)
    decided_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    rank_position = db.Column(db.Integer, nullable=False)
    vi_score = db.Column(db.Float, nullable=False)
    stage = db.Column(db.String(30), nullable=False, default="top8_final")
    gender_group = db.Column(db.String(20), nullable=False, default="Putra")
    notes = db.Column(db.String(200), nullable=False, default="Lolos Shortlist 8 Besar Final")
    created_at = db.Column(db.DateTime, default=_utcnow)

    alternative = db.relationship("Alternative", lazy="joined")


class PrivacySetting(_KwargsInitMixin, db.Model):
    __tablename__ = "privacy_settings"

    id = db.Column(db.Integer, primary_key=True)
    anon_global = db.Column(db.Boolean, nullable=False, default=False)
    hide_npm = db.Column(db.Boolean, nullable=False, default=False)
    dataset_verified = db.Column(db.Boolean, nullable=False, default=False)
    data_modified_at = db.Column(db.DateTime, nullable=True)
    updated_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_at = db.Column(db.DateTime, default=_utcnow, onupdate=_utcnow)
