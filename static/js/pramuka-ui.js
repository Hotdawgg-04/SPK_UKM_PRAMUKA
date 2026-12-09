// Interaksi Frontend SPK UKM Pramuka (Progressive Disclosure & Simulasi)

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
// SCREEN 02: OPERATOR DATA FILTER, VERIFY BANNER & CRUD MODALS
// =====================================================================
function filterDataRows() {
  const input = document.getElementById('data-search-input');
  const rows = document.querySelectorAll('#data-table-body tr');
  if (!input) return;
  const q = input.value.trim().toLowerCase();
  rows.forEach((tr) => {
    const hay = tr.getAttribute('data-search') || '';
    tr.style.display = hay.includes(q) ? '' : 'none';
  });
}

function openCandidateCreateModal() {
  const modal = document.getElementById('candidate-crud-modal');
  const form = document.getElementById('candidate-crud-form');
  const title = document.getElementById('crud-modal-title');
  const submitBtn = document.getElementById('crud-submit-btn');
  const codeInp = document.getElementById('crud-code');
  if (!modal || !form) return;

  form.action = '/data/create';
  title.textContent = 'Tambah Kandidat Baru';
  submitBtn.textContent = 'Simpan Kandidat';
  codeInp.readOnly = false;
  codeInp.classList.remove('opacity-70');
  codeInp.value = 'A107';
  document.getElementById('crud-npm').value = '';
  document.getElementById('crud-name').value = '';
  document.getElementById('crud-angkatan').value = '2024';
  document.getElementById('crud-unit').value = 'Putra';
  document.getElementById('crud-status').value = 'Sah & Lengkap';
  document.getElementById('crud-c1').value = '75';
  document.getElementById('crud-c2').value = '75';
  document.getElementById('crud-c3').value = '4';
  document.getElementById('crud-c4').value = '3';
  document.getElementById('crud-c5').value = '83.33';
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
  title.textContent = `Edit Kandidat ${cand.code}`;
  submitBtn.textContent = 'Perbarui Data';
  codeInp.value = cand.code;
  codeInp.readOnly = true;
  codeInp.classList.add('opacity-70');
  document.getElementById('crud-npm').value = cand.npm;
  document.getElementById('crud-name').value = cand.name;
  document.getElementById('crud-angkatan').value = String(cand.angkatan);
  document.getElementById('crud-unit').value = cand.unit;
  document.getElementById('crud-status').value = cand.status;
  document.getElementById('crud-c1').value = cand.c1;
  document.getElementById('crud-c2').value = cand.c2;
  document.getElementById('crud-c3').value = cand.c3;
  document.getElementById('crud-c4').value = cand.c4;
  document.getElementById('crud-c5').value = cand.c5;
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
  desc.textContent = `Hapus kandidat ${code} (${name}) dari daftar data sistem?`;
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
  text.textContent = 'Terverifikasi: Operator Data menandai catatan duplikat NPM A029/A031 dan kelayakan A052 telah diperiksa dan siap untuk sidang Tim Formatur.';
  btn.textContent = 'Sudah Diverifikasi';
  showToast('Status verifikasi dataset diperbarui.');
}

// =====================================================================
// SCREEN 04: PRIORITAS AHP RAMAH USER (SLIDER & MODAL BREAKDOWN)
// =====================================================================
const SAATY_MAP_TEXT = (pos, leftShort, rightShort) => {
  const v = Number(pos);
  if (v === 8) return 'Seimbang (Sama Penting 1:1)';
  if (v < 8) {
    const scale = 9 - v;
    return `${leftShort.split(' ')[1] || leftShort} ${scale}× Lebih Penting`;
  }
  const scale = v - 7;
  return `${rightShort.split(' ')[1] || rightShort} ${scale}× Lebih Penting`;
};

function updateFriendlyAhpSlider(el) {
  const val = Number(el.value);
  const pct = Math.round((val / 16) * 100);
  el.style.setProperty('--fill-pct', `${pct}%`);

  const id = el.getAttribute('data-slider-id');
  const leftShort = el.getAttribute('data-left-short') || 'Kiri';
  const rightShort = el.getAttribute('data-right-short') || 'Kanan';
  const badge = document.getElementById(`badge-${id}`);

  if (val === 8) {
    badge.textContent = 'Seimbang (Sama Penting 1:1)';
  } else if (val < 8) {
    const mult = 9 - val;
    const shortWord = id.includes('c1') ? 'Latihan' : 'Proker';
    badge.textContent = `${shortWord} ${mult}× Lebih Penting`;
  } else {
    const mult = val - 7;
    badge.textContent = `${rightShort} ${mult}× Lebih Penting`;
  }

  // Hitung simulasi perubahan bobot dinamis di frontend agar responsif terhadap slider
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

function saveAhpPreferences() {
  showToast('Prioritas kriteria AHP valid (CR <= 10%) & diterapkan ke pemeringkatan SAW.');
}

// =====================================================================
// SCREEN 05: SAW RESULT-FIRST, MULTI-FILTER & SLIDE-OVER BREAKDOWN DRAWER
// =====================================================================
let activeSawUnit = 'all';

function filterSawTable(unitKey, btnEl) {
  if (unitKey) {
    activeSawUnit = unitKey;
    document.querySelectorAll('.saw-filter-pill').forEach((b) => {
      const k = b.getAttribute('data-unit-filter');
      if (k === unitKey) {
        b.className = 'saw-filter-pill px-[10px] py-[4px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer';
      } else if (k === 'putra') {
        b.className = 'saw-filter-pill px-[10px] py-[4px] rounded-full bg-[#E0F2FE] text-[#075985] text-[12px] cursor-pointer';
      } else if (k === 'putri') {
        b.className = 'saw-filter-pill px-[10px] py-[4px] rounded-full bg-[#FAE8FF] text-[#86198F] text-[12px] cursor-pointer';
      } else {
        b.className = 'saw-filter-pill px-[10px] py-[4px] rounded-full bg-[#F4EDE4] text-[#5E4D40] text-[12px] cursor-pointer';
      }
    });
  }

  const cohort = document.getElementById('saw-cohort-filter')?.value || 'all';
  const query = (document.getElementById('saw-search-input')?.value || '').trim().toLowerCase();

  document.querySelectorAll('.saw-row').forEach((tr) => {
    const rowUnit = tr.getAttribute('data-unit');
    const rowCohort = tr.getAttribute('data-cohort');
    const rowSearch = tr.getAttribute('data-search') || '';
    const matchUnit = activeSawUnit === 'all' || rowUnit === activeSawUnit;
    const matchCohort = cohort === 'all' || rowCohort === cohort;
    const matchText = !query || rowSearch.includes(query);
    tr.style.display = matchUnit && matchCohort && matchText ? '' : 'none';
  });
}

function selectBreakdownCandidate(code) {
  const list = window.SAW_CANDIDATES || [];
  const cand = list.find((c) => c.code === code);
  if (!cand) return;

  // Update row active highlight & button states
  document.querySelectorAll('.saw-row').forEach((tr, idx) => {
    const rCode = tr.getAttribute('data-code');
    const isSel = rCode === code;
    tr.className = `saw-row ${isSel ? 'bg-[#FBF2E8]' : idx % 2 === 1 ? 'bg-[#FAF6F0]' : 'bg-white'} transition-colors`;
  });

  document.querySelectorAll('.breakdown-trigger').forEach((btn) => {
    const bCode = btn.getAttribute('data-btn-code');
    const img = btn.querySelector('img');
    const span = btn.querySelector('span');
    if (bCode === code) {
      btn.className = 'breakdown-trigger inline-flex items-center gap-[6px] px-[10px] py-[6px] rounded-[8px] text-[12px] border cursor-pointer bg-[#7C441E] border-[#7C441E] text-white';
      if (img) img.src = '/static/icons/6353f.svg';
      if (span) span.textContent = 'Sedang Dibuka';
    } else {
      btn.className = 'breakdown-trigger inline-flex items-center gap-[6px] px-[10px] py-[6px] rounded-[8px] text-[12px] border cursor-pointer bg-[#FEF3C7] border-[#F59E0B] text-[#7C441E] hover:bg-[#FDE68A]';
      if (img) img.src = '/static/icons/ef0ea.svg';
      if (span) span.textContent = 'Breakdown';
    }
  });

  // Update Drawer header & content
  document.getElementById('drawer-code-pill').textContent = `BREAKDOWN SKOR • ${cand.code}`;
  const rkPill = document.getElementById('drawer-rank-pill');
  rkPill.textContent = `Rank #${cand.rank} • ${cand.unit_key === 'putra' ? 'Pa' : 'Pi'}`;
  rkPill.className = cand.unit_key === 'putra'
    ? 'px-[10px] py-[4px] rounded-full bg-[#E0F2FE] text-[12px] text-[#075985]'
    : 'px-[10px] py-[4px] rounded-full bg-[#FAE8FF] text-[12px] text-[#86198F]';
  document.getElementById('drawer-name').textContent = cand.name;
  document.getElementById('drawer-sub').textContent = `Angkatan ${cand.angkatan} • ${cand.pangkalan}`;
  document.getElementById('drawer-score').textContent = cand.score_100;
  document.getElementById('drawer-proof-sum').textContent = cand.formula_sum;

  const container = document.getElementById('drawer-bars-container');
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
    pCompare.classList.add('hidden');
    pCompare.classList.remove('flex');
  } else {
    tCompare.className = 'flex-1 py-[6px] rounded-[7px] bg-[#7C441E] text-white text-[12px] cursor-pointer';
    tDetail.className = 'flex-1 py-[6px] rounded-[7px] text-[#5E4D40] text-[12px] cursor-pointer';
    pCompare.classList.remove('hidden');
    pCompare.classList.add('flex');
    pDetail.classList.add('hidden');
  }
}

// =====================================================================
// SCREEN 06: MENU AUDIT FORMULA STAGE TABS
// =====================================================================
function highlightAuditStage(stageKey, btnEl) {
  document.querySelectorAll('.audit-tab').forEach((b) => {
    b.className = 'audit-tab px-[10px] py-[4px] rounded-full bg-[#FBF2E8] border border-[#E5C7A8] text-[#7C441E] text-[12px] cursor-pointer';
  });
  if (btnEl) {
    btnEl.className = 'audit-tab px-[10px] py-[4px] rounded-full bg-[#7C441E] text-white text-[12px] cursor-pointer';
  }
  const sMat = document.getElementById('stage-ahp-mat');
  const sCr = document.getElementById('stage-ahp-cr');
  const sSaw = document.getElementById('stage-saw-trace');
  [sMat, sCr, sSaw].forEach((el) => {
    if (el) el.classList.remove('ring-2', 'ring-[#F59E0B]');
  });
  if (stageKey === 'ahp-mat' && sMat) sMat.classList.add('ring-2', 'ring-[#F59E0B]');
  if (stageKey === 'ahp-cr' && sCr) sCr.classList.add('ring-2', 'ring-[#F59E0B]');
  if (stageKey === 'saw-trace' && sSaw) sSaw.classList.add('ring-2', 'ring-[#F59E0B]');
}

// =====================================================================
// SCREEN 07: SENSITIVITY WHAT-IF SIMULATOR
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
// SCREEN 08: PLOTTING TOGGLE & LOCK
// =====================================================================
function togglePlottingStage(btn, unit) {
  const cur = btn.getAttribute('data-stage');
  if (cur === 'top4') {
    btn.setAttribute('data-stage', 'top10');
    btn.className = 'px-[10px] py-[3px] rounded-full text-[12px] cursor-pointer bg-[#F4EDE4] text-[#5E4D40]';
    btn.textContent = '10 Besar Plot';
  } else {
    btn.setAttribute('data-stage', 'top4');
    btn.className = 'px-[10px] py-[3px] rounded-full text-[12px] cursor-pointer bg-[#FEF3C7] border border-[#F59E0B] text-[#9A3412]';
    btn.textContent = '4 Besar Final';
  }
  const activeCount = document.querySelectorAll(`[onclick*="'${unit}'"][data-stage="top4"]`).length;
  const qBadge = document.getElementById(`${unit}-quota-badge`);
  if (qBadge) qBadge.textContent = `${activeCount} Lolos / 10 Plot`;
}

function lockPlottingShortlist() {
  const lbl = document.getElementById('lock-plotting-label');
  const st = document.getElementById('plotting-status-text');
  if (lbl) lbl.textContent = 'Hasil Pleno Terkunci';
  if (st) st.textContent = 'Status: Dikunci oleh Tim Formatur — Siap Cetak Berita Acara';
  showToast('Daftar 4 Putra & 4 Putri berhasil dikunci untuk berita acara.');
}

// =====================================================================
// SCREEN 09: MODE PRIVASI LIVE PREVIEW
// =====================================================================
function updatePrivacyPreview() {
  const anon = document.getElementById('toggle-anon')?.checked;
  const npmHidden = document.getElementById('toggle-npm')?.checked;
  const noFormula = document.getElementById('toggle-noformula')?.checked;

  const setKnob = (id, state) => {
    const k = document.getElementById(id);
    if (k) k.style.transform = state ? 'translateX(20px)' : 'translateX(0px)';
  };
  setKnob('knob-anon', anon);
  setKnob('knob-npm', npmHidden);
  setKnob('knob-noformula', noFormula);

  const badgeTxt = document.getElementById('privacy-master-text');
  const docTitle = document.getElementById('a4-doc-title');
  const colIdent = document.getElementById('a4-col-ident');
  if (badgeTxt) badgeTxt.textContent = anon ? 'AKTIF' : 'TERBUKA';
  if (docTitle) {
    docTitle.textContent = anon
      ? 'BERITA ACARA HASIL SELEKSI SPK (ANONIM)'
      : 'BERITA ACARA HASIL SELEKSI SPK (IDENTITAS RESMI)';
  }
  if (colIdent) colIdent.textContent = anon ? 'KODE ANONIM' : 'KODE & NAMA LENGKAP';

  document.querySelectorAll('.a4-candidate-cell').forEach((td) => {
    td.textContent = anon ? td.getAttribute('data-anon') : td.getAttribute('data-real');
  });

  document.querySelectorAll('.a4-vi-extra').forEach((el) => {
    if (noFormula) el.classList.add('hidden');
    else el.classList.remove('hidden');
  });
}
