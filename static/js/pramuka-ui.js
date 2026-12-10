// Interaksi Frontend SPK UKM Pramuka (Selaras Design System Coklat Pramuka Heritage)

function toggleMobileSidebar() {
  const sb = document.getElementById('app-sidebar');
  if (!sb) return;
  sb.classList.toggle('hidden');
  sb.classList.toggle('flex');
}

function showToast(msg) {
  const toast = document.getElementById('ui-toast');
  const txt = document.getElementById('ui-toast-msg');
  if (!toast || !txt) return;
  txt.textContent = msg;
  toast.classList.remove('hidden');
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => {
    toast.classList.add('hidden');
  }, 3200);
}

// =====================================================================
// SCREEN DATA KANDIDAT: DUAL TABLES (RAW + CONVERTED) & RAW CRUD MODAL
// =====================================================================
function switchDataTableView(mode, btnEl) {
  const rawSec = document.getElementById('section-raw-table');
  const critSec = document.getElementById('section-criteria-table');
  if (rawSec && critSec) {
    if (mode === 'raw') {
      rawSec.classList.remove('hidden');
      critSec.classList.add('hidden');
    } else if (mode === 'crit') {
      rawSec.classList.add('hidden');
      critSec.classList.remove('hidden');
    } else {
      rawSec.classList.remove('hidden');
      critSec.classList.remove('hidden');
    }
  }

  document.querySelectorAll('.data-view-tab').forEach((btn) => {
    const isTarget = btnEl ? btn === btnEl : btn.id === `data-tab-${mode}`;
    btn.className = isTarget
      ? 'data-view-tab px-[12px] py-[6px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer transition-colors'
      : 'data-view-tab px-[12px] py-[6px] rounded-full bg-[#F4EDE4] text-[#5E4D40] text-[12px] cursor-pointer hover:bg-[#EDE2D5] transition-colors';
  });
}

function filterDataRows() {
  const input = document.getElementById('data-search-input');
  if (!input) return;
  const q = input.value.trim().toLowerCase();
  const rows = document.querySelectorAll('tbody.data-searchable-tbody tr, #data-table-body tr');
  rows.forEach((tr) => {
    const hay = (tr.getAttribute('data-search') || tr.textContent || '').toLowerCase();
    tr.style.display = hay.includes(q) ? '' : 'none';
  });
}

function _clampNum(val, min, max, fallback) {
  const n = Number(val);
  if (Number.isNaN(n)) return fallback;
  return Math.min(max, Math.max(min, n));
}

const PRESTASI_ORDINAL_MAP = {
  'Tidak Ada / Peserta': 1,
  'Juara Harapan / Finalis 10 Besar': 2,
  'Juara 3': 3,
  'Juara 2': 4,
  'Juara 1': 5,
};

function updateRawConversionPreview() {
  const pill = document.getElementById('raw-preview-pill');
  if (!pill) return;

  const hadir = _clampNum(document.getElementById('crud-raw-hadir')?.value, 0, 16, 0);
  const proker = _clampNum(document.getElementById('crud-raw-proker')?.value, 0, 12, 0);
  const dInt = Math.max(0, Math.round(Number(document.getElementById('crud-del-int')?.value || 0)));
  const dUniv = Math.max(0, Math.round(Number(document.getElementById('crud-del-univ')?.value || 0)));
  const dKwc = Math.max(0, Math.round(Number(document.getElementById('crud-del-kwc')?.value || 0)));
  const dKwd = Math.max(0, Math.round(Number(document.getElementById('crud-del-kwd')?.value || 0)));
  const dKwn = Math.max(0, Math.round(Number(document.getElementById('crud-del-kwn')?.value || 0)));
  const prestRaw = document.getElementById('crud-raw-prestasi')?.value || 'Tidak Ada / Peserta';
  const prestasi = PRESTASI_ORDINAL_MAP[prestRaw] || _clampNum(prestRaw, 1, 5, 1);
  const sku = _clampNum(document.getElementById('crud-raw-sku')?.value, 0, 24, 0);

  const c1 = (hadir / 16) * 100;
  const c2 = (proker / 12) * 100;
  const c3 = dInt * 1 + dUniv * 2 + dKwc * 3 + dKwd * 4 + dKwn * 5;
  const c4 = prestasi;
  const c5 = (sku / 24) * 100;

  pill.textContent = `C1: ${c1.toFixed(2)}% • C2: ${c2.toFixed(2)}% • C3: ${c3} • C4: ${c4} • C5: ${c5.toFixed(2)}%`;
}

function _setVal(id, value) {
  const el = document.getElementById(id);
  if (el && value !== undefined && value !== null) {
    el.value = String(value);
  }
}

function openCandidateCreateModal() {
  const modal = document.getElementById('candidate-crud-modal');
  const form = document.getElementById('candidate-crud-form');
  const title = document.getElementById('crud-modal-title');
  const submitBtn = document.getElementById('crud-submit-btn');
  const codeInp = document.getElementById('crud-code');
  if (!modal || !form) return;

  form.action = '/data/create';
  if (title) title.textContent = 'Tambah Kandidat Baru (Input Data Mentah)';
  if (submitBtn) submitBtn.textContent = 'Simpan & Konversi Data';
  if (codeInp) {
    codeInp.readOnly = false;
    codeInp.classList.remove('opacity-70');
    codeInp.value = 'A107';
  }
  _setVal('crud-npm', '');
  _setVal('crud-name', '');
  _setVal('crud-angkatan', '2024');
  _setVal('crud-unit', 'Putra');
  _setVal('crud-status', 'Sah & Lengkap');
  _setVal('crud-raw-hadir', '12');
  _setVal('crud-raw-proker', '9');
  _setVal('crud-del-int', '2');
  _setVal('crud-del-univ', '1');
  _setVal('crud-del-kwc', '0');
  _setVal('crud-del-kwd', '0');
  _setVal('crud-del-kwn', '0');
  _setVal('crud-raw-prestasi', 'Juara 3');
  _setVal('crud-raw-sku', '20');
  updateRawConversionPreview();
  modal.classList.remove('hidden');
}

function openCandidateEditModal(cand) {
  const modal = document.getElementById('candidate-crud-modal');
  const form = document.getElementById('candidate-crud-form');
  const title = document.getElementById('crud-modal-title');
  const submitBtn = document.getElementById('crud-submit-btn');
  const codeInp = document.getElementById('crud-code');
  if (!modal || !form || !cand) return;

  form.action = `/data/${cand.code}/edit`;
  if (title) title.textContent = `Edit Data Mentah Kandidat ${cand.code}`;
  if (submitBtn) submitBtn.textContent = 'Perbarui & Konversi Data';
  if (codeInp) {
    codeInp.value = cand.code || '';
    codeInp.readOnly = true;
    codeInp.classList.add('opacity-70');
  }
  _setVal('crud-npm', cand.npm ?? '');
  _setVal('crud-name', cand.real_name ?? cand.name ?? '');
  _setVal('crud-angkatan', cand.angkatan ?? '2024');
  _setVal('crud-unit', cand.unit ?? 'Putra');
  _setVal('crud-status', cand.status ?? 'Sah & Lengkap');
  const del = cand.raw_delegasi || {};
  _setVal('crud-raw-hadir', cand.raw_hadir ?? 0);
  _setVal('crud-raw-proker', cand.raw_proker ?? 0);
  _setVal('crud-del-int', del.internal ?? cand.del_internal ?? cand.del_int ?? 0);
  _setVal('crud-del-univ', del.univ ?? cand.del_univ ?? 0);
  _setVal('crud-del-kwc', del.kwarcab ?? cand.del_kwarcab ?? cand.del_kwc ?? 0);
  _setVal('crud-del-kwd', del.kwarda ?? cand.del_kwarda ?? cand.del_kwd ?? 0);
  _setVal('crud-del-kwn', del.kwarnas ?? cand.del_kwarnas ?? cand.del_kwn ?? 0);
  _setVal('crud-raw-prestasi', cand.raw_prestasi ?? 'Tidak Ada / Peserta');
  _setVal('crud-raw-sku', cand.raw_sku ?? 0);
  updateRawConversionPreview();
  modal.classList.remove('hidden');
}

function closeCandidateCrudModal() {
  const modal = document.getElementById('candidate-crud-modal');
  if (modal) modal.classList.add('hidden');
}

function openCandidateDeleteModal(code, name) {
  const modal = document.getElementById('candidate-delete-modal');
  const form = document.getElementById('candidate-delete-form');
  const desc = document.getElementById('delete-modal-desc');
  if (!modal || !form) return;
  form.action = `/data/${code}/delete`;
  if (desc) desc.textContent = `Hapus kandidat ${code} (${name}) dari daftar data sistem?`;
  modal.classList.remove('hidden');
}

function closeCandidateDeleteModal() {
  const modal = document.getElementById('candidate-delete-modal');
  if (modal) modal.classList.add('hidden');
}

function markDataVerified() {
  const banner = document.getElementById('validation-banner');
  const text = document.getElementById('validation-banner-text');
  const btn = document.getElementById('verify-btn-label');
  if (!banner || !text || !btn) return;
  banner.className = 'bg-[#DCFCE7] border border-[#86EFAC] rounded-[12px] px-[16px] py-[12px] flex flex-col md:flex-row md:items-center md:justify-between gap-3';
  text.className = 'text-[12px] leading-[17px] text-[#166534]';
  text.textContent = 'Terverifikasi: Operator Data telah memeriksa data mentah dan konversi C1–C5 agar siap diolah Tim Formatur.';
  btn.textContent = 'Sudah Diverifikasi';
  showToast('Status verifikasi dataset diperbarui.');
}

// =====================================================================
// SCREEN PRIORITAS AHP (5 KRITERIA TETAP + LOCK GATE)
// =====================================================================
function updateFriendlyAhpSlider(el) {
  if (!el) return;
  const val = Number(el.value);
  const pct = Math.round((val / 16) * 100);
  el.style.setProperty('--fill-pct', `${pct}%`);

  const id = el.getAttribute('data-slider-id');
  const rightShort = el.getAttribute('data-right-short') || 'Kanan';
  const badge = document.getElementById(`badge-${id}`);

  if (badge) {
    if (val === 8) {
      badge.textContent = 'Seimbang (Sama Penting 1:1)';
    } else if (val < 8) {
      const mult = 9 - val;
      const shortWord = id && id.includes('c1') ? 'Latihan' : 'Proker';
      badge.textContent = `${shortWord} ${mult}× Lebih Penting`;
    } else {
      const mult = val - 7;
      badge.textContent = `${rightShort} ${mult}× Lebih Penting`;
    }
  }

  const sC1C2 = document.querySelector('[data-slider-id="pair_c1_c2"]');
  const sC1C3 = document.querySelector('[data-slider-id="pair_c1_c3"]');
  const sC1C4 = document.querySelector('[data-slider-id="pair_c1_c4"]');
  const sC2C5 = document.querySelector('[data-slider-id="pair_c2_c5"]');
  if (sC1C2 && sC1C3 && sC1C4 && sC2C5) {
    const defaultCheck =
      Number(sC1C2.value) === 7 &&
      Number(sC1C3.value) === 6 &&
      Number(sC1C4.value) === 6 &&
      Number(sC2C5.value) === 8;

    if (defaultCheck) {
      updateWeightPctLabels([36.83, 20.64, 10.94, 10.94, 20.64]);
    } else {
      const ratio = (pos) => (pos === 8 ? 1 : pos < 8 ? 9 - pos : 1 / (pos - 7));
      const c1Boost = (ratio(Number(sC1C2.value)) + ratio(Number(sC1C3.value)) + ratio(Number(sC1C4.value))) / 3;
      const c5Ratio = 1 / ratio(Number(sC2C5.value));
      const raw = [
        2.0 * c1Boost,
        1.5,
        1.5 / Math.max(0.25, ratio(Number(sC1C3.value))),
        1.5 / Math.max(0.25, ratio(Number(sC1C4.value))),
        1.5 * Math.min(3, Math.max(0.3, c5Ratio)),
      ];
      const total = raw.reduce((a, b) => a + b, 0);
      const pcts = raw.map((x) => (x / total) * 100);
      updateWeightPctLabels(pcts);
    }
  }
}

function updateWeightPctLabels(arr) {
  const codes = ['C1', 'C2', 'C3', 'C4', 'C5'];
  codes.forEach((c, idx) => {
    const node = document.getElementById(`weight-pct-${c}`);
    if (node) node.textContent = `${arr[idx].toFixed(2).replace('.', ',')}%`;
  });
}

function openAhpBreakdownModal() {
  const m = document.getElementById('ahp-breakdown-modal');
  if (m) m.classList.remove('hidden');
}

function closeAhpBreakdownModal() {
  const m = document.getElementById('ahp-breakdown-modal');
  if (m) m.classList.add('hidden');
}

// =====================================================================
// SCREEN SAW RANKING: PILL FILTERS & FIGMA BREAKDOWN DRAWER
// =====================================================================
let activeSawUnit = 'all';

function filterSawTable(unitKey, btnEl) {
  if (unitKey) {
    activeSawUnit = unitKey;
    document.querySelectorAll('.saw-filter-pill').forEach((b) => {
      const k = b.getAttribute('data-unit-filter');
      if (k === unitKey) {
        b.className = 'saw-filter-pill px-[11px] py-[5px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer transition-colors';
      } else if (k === 'putra') {
        b.className = 'saw-filter-pill px-[11px] py-[5px] rounded-full bg-[#E0F2FE] text-[#075985] text-[12px] cursor-pointer transition-colors';
      } else if (k === 'putri') {
        b.className = 'saw-filter-pill px-[11px] py-[5px] rounded-full bg-[#FAE8FF] text-[#86198F] text-[12px] cursor-pointer transition-colors';
      } else {
        b.className = 'saw-filter-pill px-[11px] py-[5px] rounded-full bg-[#F4EDE4] text-[#5E4D40] text-[12px] cursor-pointer transition-colors';
      }
    });
  }

  const cohort = document.getElementById('saw-angkatan-filter')?.value || 'all';
  const query = (document.getElementById('saw-search-input')?.value || '').trim().toLowerCase();
  const rows = document.querySelectorAll('#saw-tbody tr.saw-row');

  let visible = 0;
  rows.forEach((tr) => {
    const rowUnit = tr.getAttribute('data-unit');
    const rowCohort = tr.getAttribute('data-cohort');
    const rowSearch = tr.getAttribute('data-search') || '';
    const matchUnit = activeSawUnit === 'all' || rowUnit === activeSawUnit;
    const matchCohort = cohort === 'all' || rowCohort === cohort;
    const matchText = !query || rowSearch.includes(query);
    const show = matchUnit && matchCohort && matchText;
    tr.style.display = show ? '' : 'none';
    if (show) visible += 1;
  });

  const badge = document.getElementById('saw-count-badge');
  if (badge) badge.textContent = `${visible} calon`;
}

function selectBreakdownCandidate(codeOrIdx) {
  const list = window.SAW_CANDIDATES || [];
  let cand = null;
  if (typeof codeOrIdx === 'number') {
    cand = list[codeOrIdx] || null;
  } else {
    cand = list.find((c) => c.code === codeOrIdx) || null;
  }
  if (!cand) return;

  document.querySelectorAll('#saw-tbody tr.saw-row').forEach((tr, idx) => {
    const rCode = tr.getAttribute('data-code');
    const isSel = rCode === cand.code;
    tr.className = `saw-row cursor-pointer transition-colors ${isSel ? 'bg-[#FBF2E8]' : idx % 2 === 1 ? 'bg-[#FAF6F0]' : 'bg-white'} hover:bg-[#FBF2E8]/80`;
  });

  document.querySelectorAll('.breakdown-trigger').forEach((btn) => {
    const bCode = btn.getAttribute('data-btn-code');
    const img = btn.querySelector('img');
    const span = btn.querySelector('span');
    if (bCode === cand.code) {
      btn.className = 'breakdown-trigger inline-flex items-center gap-[5px] px-[9px] py-[5px] rounded-[8px] text-[11px] font-medium border cursor-pointer transition-colors bg-[#7C441E] border-[#7C441E] text-white';
      if (img) img.src = '/static/icons/6353f.svg';
      if (span) span.textContent = 'Sedang Dibuka';
    } else {
      btn.className = 'breakdown-trigger inline-flex items-center gap-[5px] px-[9px] py-[5px] rounded-[8px] text-[11px] font-medium border cursor-pointer transition-colors bg-[#FEF3C7] border-[#F59E0B] text-[#7C441E] hover:bg-[#FDE68A]';
      if (img) img.src = '/static/icons/ef0ea.svg';
      if (span) span.textContent = 'Breakdown';
    }
  });

  const codePill = document.getElementById('drawer-code-pill');
  const rkPill = document.getElementById('drawer-rank-pill');
  const nameEl = document.getElementById('drawer-name');
  const subEl = document.getElementById('drawer-sub');
  const scoreEl = document.getElementById('drawer-score');
  const proofEl = document.getElementById('drawer-proof-sum');
  const container = document.getElementById('drawer-bars-container');

  if (codePill) codePill.textContent = `BREAKDOWN SKOR • ${cand.code}`;
  if (rkPill) {
    rkPill.textContent = `Rank #${cand.rank} • ${cand.unit_key === 'putra' ? 'Pa' : 'Pi'}`;
    rkPill.className = cand.unit_key === 'putra'
      ? 'px-[10px] py-[3px] rounded-full text-[11px] font-semibold bg-[#E0F2FE] text-[#075985]'
      : 'px-[10px] py-[3px] rounded-full text-[11px] font-semibold bg-[#FAE8FF] text-[#86198F]';
  }
  if (nameEl) nameEl.textContent = cand.name;
  if (subEl) {
    const hideNpm = subEl.getAttribute('data-hide-npm') === '1';
    const npmPart = !hideNpm && cand.npm ? ` • NPM ${cand.npm}` : '';
    subEl.textContent = `Angkatan ${cand.angkatan} • ${cand.pangkalan}${npmPart}`;
  }
  if (scoreEl) scoreEl.textContent = cand.score_100;
  if (proofEl) proofEl.textContent = cand.formula_sum;

  if (container && Array.isArray(cand.breakdown)) {
    container.innerHTML = cand.breakdown
      .map(
        (b) => `
        <div class="bg-[#FAF6F0] border border-[#E8DDD0] rounded-[10px] px-[12px] py-[9px] flex flex-col gap-[5px]">
          <div class="flex items-center justify-between text-[13px]">
            <span class="font-medium text-[#221811]">${b.label}</span>
            <span class="font-semibold text-[#7C441E]">${b.pt} pt</span>
          </div>
          <div class="w-full h-[7px] rounded-full bg-[#E8DDD0] overflow-hidden">
            <div class="h-full rounded-full" style="width: ${b.pct}%; background-color: ${b.color};"></div>
          </div>
          <div class="flex items-center justify-between text-[11px] text-[#5E4D40]">
            <span>Data: ${b.raw}</span>
            <span class="text-[#8C7A6B]">${b.math}</span>
          </div>
        </div>`
      )
      .join('');
  }

  switchDrawerTab('detail');
}

function switchDrawerTab(tab) {
  const tDetail = document.getElementById('drawer-tab-detail');
  const tCompare = document.getElementById('drawer-tab-compare');
  const pDetail = document.getElementById('drawer-panel-detail');
  const pCompare = document.getElementById('drawer-panel-compare');
  if (!tDetail || !tCompare || !pDetail || !pCompare) return;

  if (tab === 'detail') {
    tDetail.className = 'flex-1 py-[6px] rounded-[7px] bg-[#7C441E] text-white text-[12px] cursor-pointer';
    tCompare.className = 'flex-1 py-[6px] rounded-[7px] text-[#5E4D40] text-[12px] cursor-pointer';
    pDetail.classList.remove('hidden');
    pDetail.classList.add('flex');
    pCompare.classList.add('hidden');
    pCompare.classList.remove('flex');
  } else {
    tCompare.className = 'flex-1 py-[6px] rounded-[7px] bg-[#7C441E] text-white text-[12px] cursor-pointer';
    tDetail.className = 'flex-1 py-[6px] rounded-[7px] text-[#5E4D40] text-[12px] cursor-pointer';
    pCompare.classList.remove('hidden');
    pCompare.classList.add('flex');
    pDetail.classList.add('hidden');
    pDetail.classList.remove('flex');
  }
}

// =====================================================================
// SCREEN AUDIT FORMULA STAGE TABS
// =====================================================================
function highlightAuditStage(stageKey, btnEl) {
  document.querySelectorAll('.audit-tab').forEach((b) => {
    b.className = 'audit-tab px-[11px] py-[5px] rounded-full bg-[#FBF2E8] border border-[#E5C7A8] text-[#7C441E] text-[12px] cursor-pointer';
  });
  if (btnEl) {
    btnEl.className = 'audit-tab px-[11px] py-[5px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer';
  }
  const map = {
    'ahp-mat': document.getElementById('stage-ahp-mat'),
    'ahp-cr': document.getElementById('stage-ahp-cr'),
    'saw-trace': document.getElementById('stage-saw-trace'),
    'saw-score': document.getElementById('stage-saw-score'),
  };
  Object.values(map).forEach((el) => {
    if (el) el.classList.remove('ring-2', 'ring-[#F59E0B]');
  });
  const target = map[stageKey];
  if (target) {
    target.classList.add('ring-2', 'ring-[#F59E0B]');
    target.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}

// =====================================================================
// SCREEN SENSITIVITY WHAT-IF SIMULATOR
// =====================================================================
function selectSensitivityScenario(scenId) {
  const list = window.SENSITIVITY_SCENARIOS || [];
  const sc = list.find((item) => item.id === scenId);
  if (!sc) return;

  const badge = document.getElementById('sens-active-badge');
  const alertTxt = document.getElementById('sens-alert-text');
  if (badge) badge.textContent = `Skenario Aktif: ${sc.name}`;
  if (alertTxt) alertTxt.textContent = sc.alert;

  document.querySelectorAll('.sens-pill').forEach((p) => {
    const isAct = p.getAttribute('data-scen') === scenId;
    p.className = isAct
      ? 'sens-pill px-[10px] py-[4px] rounded-full text-[12px] bg-[#7C441E] text-white cursor-pointer'
      : 'sens-pill px-[10px] py-[4px] rounded-full text-[12px] bg-[#F4EDE4] text-[#5E4D40] hover:bg-[#EDE2D5] cursor-pointer';
  });

  document.querySelectorAll('[data-scen-row]').forEach((tr, idx) => {
    const isAct = tr.getAttribute('data-scen-row') === scenId;
    tr.className = `cursor-pointer transition-colors ${isAct ? 'bg-[#FFEDD5]' : idx % 2 === 1 ? 'bg-[#FAF6F0]' : 'bg-white'} hover:bg-[#FBF2E8]`;
  });
}

// =====================================================================
// SCREEN PLOTTING 8 BESAR FINAL (UNIFIED PUTRA + PUTRI)
// =====================================================================
function toggleTop8Stage(stage) {
  const btn8 = document.getElementById('btn-stage-8');
  const btnAll = document.getElementById('btn-stage-all');

  if (btn8 && btnAll) {
    if (stage === 'top8') {
      btn8.className = 'stage-btn px-[12px] py-[5px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer transition-colors';
      btnAll.className = 'stage-btn px-[12px] py-[5px] rounded-full bg-[#F4EDE4] text-[#5E4D40] hover:bg-[#EDE2D5] text-[12px] cursor-pointer transition-colors';
    } else {
      btnAll.className = 'stage-btn px-[12px] py-[5px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer transition-colors';
      btn8.className = 'stage-btn px-[12px] py-[5px] rounded-full bg-[#F4EDE4] text-[#5E4D40] hover:bg-[#EDE2D5] text-[12px] cursor-pointer transition-colors';
    }
  }

  document.querySelectorAll('#plotting-table tbody tr.plotting-row').forEach((tr) => {
    const isTop8 = tr.getAttribute('data-top8') === 'true';
    if (stage === 'top8') {
      tr.classList.toggle('hidden', !isTop8);
    } else {
      tr.classList.remove('hidden');
    }
  });
}

function lockTop8Shortlist() {
  const banner = document.getElementById('plotting-lock-banner');
  if (banner) {
    banner.classList.remove('hidden');
    banner.classList.add('flex');
  }
  showToast('Shortlist 8 Besar Final berhasil dikonfirmasi.');
}

// =====================================================================
// SCREEN PANDUAN ROLE SWITCHER
// =====================================================================
function switchGuideRole(roleKey) {
  const t1 = document.getElementById('guide-tab-role1');
  const t2 = document.getElementById('guide-tab-role2');
  const p1 = document.getElementById('guide-panel-role1');
  const p2 = document.getElementById('guide-panel-role2');
  if (!t1 || !t2 || !p1 || !p2) return;

  if (roleKey === 'operator_data') {
    t1.className = 'px-[14px] py-[8px] rounded-[10px] text-[13px] font-medium cursor-pointer transition-colors bg-[#7C441E] text-white';
    t2.className = 'px-[14px] py-[8px] rounded-[10px] text-[13px] font-medium cursor-pointer transition-colors bg-[#F4EDE4] text-[#5E4D40] hover:bg-[#EDE2D5]';
    p1.classList.remove('hidden');
    p2.classList.add('hidden');
  } else {
    t2.className = 'px-[14px] py-[8px] rounded-[10px] text-[13px] font-medium cursor-pointer transition-colors bg-[#7C441E] text-white';
    t1.className = 'px-[14px] py-[8px] rounded-[10px] text-[13px] font-medium cursor-pointer transition-colors bg-[#F4EDE4] text-[#5E4D40] hover:bg-[#EDE2D5]';
    p2.classList.remove('hidden');
    p1.classList.add('hidden');
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const rawInputIds = [
    'crud-raw-hadir',
    'crud-raw-proker',
    'crud-del-int',
    'crud-del-univ',
    'crud-del-kwc',
    'crud-del-kwd',
    'crud-del-kwn',
    'crud-raw-prestasi',
    'crud-raw-sku',
  ];
  rawInputIds.forEach((id) => {
    const el = document.getElementById(id);
    if (el) {
      el.addEventListener('input', updateRawConversionPreview);
      el.addEventListener('change', updateRawConversionPreview);
    }
  });
  updateRawConversionPreview();
});
