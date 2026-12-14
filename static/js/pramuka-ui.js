// Interaksi Frontend SPK UKM Pramuka (Selaras Design System Coklat Pramuka Heritage)

function toggleMobileSidebar() {
  const sb = document.getElementById('app-sidebar');
  if (!sb) return;
  sb.classList.toggle('hidden');
  sb.classList.toggle('flex');
}

function togglePasswordVisibility(inputId, btnEl) {
  const inp = document.getElementById(inputId);
  if (!inp) return;
  const isHidden = inp.type === 'password';
  inp.type = isHidden ? 'text' : 'password';
  if (btnEl) {
    const openIcon = btnEl.querySelector('[data-eye-open]');
    const closedIcon = btnEl.querySelector('[data-eye-closed]');
    if (openIcon) openIcon.classList.toggle('hidden', isHidden);
    if (closedIcon) closedIcon.classList.toggle('hidden', !isHidden);
  }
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
  document.querySelectorAll('tbody.data-searchable-tbody, #data-table-body').forEach((tbody) => {
    tbody.querySelectorAll(':scope > tr').forEach((tr) => {
      const hay = (tr.getAttribute('data-search') || tr.textContent || '').toLowerCase();
      const matched = hay.includes(q);
      tr.dataset.filterMatch = matched ? '1' : '0';
      tr.style.display = '';
      if (!matched) {
        const cb = tr.querySelector('.raw-row-checkbox');
        if (cb && cb.checked) {
          cb.checked = false;
        }
      }
    });
    if (tbody.id) refreshTablePagination(tbody.id, true);
  });
  syncRawSelectAllState();
}

function getVisibleRawCheckboxes() {
  return Array.from(document.querySelectorAll('#raw-tbody > tr:not(.hidden) .raw-row-checkbox'));
}

function getSelectedRawCheckboxes() {
  return Array.from(document.querySelectorAll('#raw-tbody .raw-row-checkbox:checked'));
}

function syncRawSelectAllState() {
  const headerCb = document.getElementById('raw-select-all');
  const bulkBar = document.getElementById('raw-bulk-bar');
  const selCountEl = document.getElementById('raw-selected-count');
  const selCountBtnEl = document.getElementById('raw-selected-count-btn');

  // Sorot lembut baris yang terpilih
  document.querySelectorAll('#raw-tbody > tr').forEach((tr) => {
    const cb = tr.querySelector('.raw-row-checkbox');
    if (cb) {
      tr.style.backgroundColor = cb.checked ? 'rgba(254, 243, 199, 0.55)' : '';
    }
  });

  const visibleCbs = getVisibleRawCheckboxes();
  const visibleChecked = visibleCbs.filter((cb) => cb.checked).length;
  if (headerCb) {
    headerCb.checked = visibleCbs.length > 0 && visibleChecked === visibleCbs.length;
    headerCb.indeterminate = visibleChecked > 0 && visibleChecked < visibleCbs.length;
  }

  const selectedCount = getSelectedRawCheckboxes().length;

  if (selCountEl) selCountEl.textContent = String(selectedCount);
  if (selCountBtnEl) selCountBtnEl.textContent = String(selectedCount);

  if (bulkBar) {
    if (selectedCount > 0) {
      bulkBar.classList.remove('hidden');
      bulkBar.classList.add('flex');
    } else {
      bulkBar.classList.add('hidden');
      bulkBar.classList.remove('flex');
    }
  }
}

function toggleRawSelectAll(headerCb) {
  const checked = Boolean(headerCb && headerCb.checked);
  getVisibleRawCheckboxes().forEach((cb) => {
    cb.checked = checked;
  });
  syncRawSelectAllState();
}

function onRawRowSelectChange() {
  syncRawSelectAllState();
}

function openBulkDeleteModal() {
  const selected = getSelectedRawCheckboxes();
  if (selected.length === 0) {
    showToast('Pilih minimal satu baris kandidat terlebih dahulu.');
    return;
  }
  const modal = document.getElementById('candidate-bulk-delete-modal');
  const desc = document.getElementById('bulk-delete-modal-desc');
  const container = document.getElementById('bulk-delete-inputs');
  if (!modal || !container) return;

  const codes = selected.map((cb) => cb.value);
  container.innerHTML = '';
  codes.forEach((code) => {
    const inp = document.createElement('input');
    inp.type = 'hidden';
    inp.name = 'codes';
    inp.value = code;
    container.appendChild(inp);
  });

  if (desc) {
    const sample = codes.slice(0, 5).join(', ');
    const more = codes.length > 5 ? `, +${codes.length - 5} lainnya` : '';
    desc.textContent = `Hapus ${codes.length} kandidat terpilih (${sample}${more}) dari daftar data sistem?`;
  }
  modal.classList.remove('hidden');
}

function closeBulkDeleteModal() {
  const modal = document.getElementById('candidate-bulk-delete-modal');
  if (modal) modal.classList.add('hidden');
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
  modal.classList.remove('hidden');
}

function openCandidateEditFromBtn(btn) {
  if (!btn) return;
  try {
    const raw = btn.getAttribute('data-candidate');
    if (raw) openCandidateEditModal(JSON.parse(raw));
  } catch (err) {
    console.error('Gagal membaca data kandidat:', err);
  }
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
  _setVal('crud-status', cand.status === 'Sah & Lengkap' ? 'Sah & Lengkap' : 'Perlu Verifikasi');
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

function openExcelImportModal() {
  const modal = document.getElementById('excel-import-modal');
  if (modal) modal.classList.remove('hidden');
}

function closeExcelImportModal() {
  const modal = document.getElementById('excel-import-modal');
  if (modal) modal.classList.add('hidden');
}

function markDataVerified() {
  const banner = document.getElementById('validation-banner');
  const text = document.getElementById('validation-banner-text');
  const btn = document.getElementById('verify-btn-label');
  fetch('/data/verify', {
    method: 'POST',
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  })
    .then((res) => (res.ok ? res.json() : Promise.reject(res)))
    .then(() => {
      if (banner && text && btn) {
        banner.className = 'bg-[#DCFCE7] border border-[#86EFAC] rounded-[12px] px-[16px] py-[12px] flex flex-col md:flex-row md:items-center md:justify-between gap-3';
        text.className = 'text-[12px] leading-[17px] text-[#166534]';
        text.textContent = 'Terverifikasi di SQLite: Operator Data telah memeriksa data mentah dan konversi C1–C5 agar siap diolah Tim Formatur.';
        btn.textContent = 'Sudah Diverifikasi';
      }
      showToast('Status verifikasi dataset disimpan ke SQLite.');
    })
    .catch(() => {
      showToast('Gagal menyimpan status verifikasi.');
    });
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
    tr.dataset.filterMatch = show ? '1' : '0';
    tr.style.display = '';
    if (show) visible += 1;
  });

  const badge = document.getElementById('saw-count-badge');
  if (badge) badge.textContent = `${visible} calon`;
  refreshTablePagination('saw-tbody', true);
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
    const wasHidden = tr.classList.contains('hidden');
    tr.className = `saw-row cursor-pointer transition-colors ${isSel ? 'bg-[#FBF2E8]' : idx % 2 === 1 ? 'bg-[#FAF6F0]' : 'bg-white'} hover:bg-[#FBF2E8]/80${wasHidden ? ' hidden' : ''}`;
  });
  refreshTablePagination('saw-tbody', false);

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
    const wasHidden = tr.classList.contains('hidden');
    tr.className = `cursor-pointer transition-colors ${isAct ? 'bg-[#FFEDD5]' : idx % 2 === 1 ? 'bg-[#FAF6F0]' : 'bg-white'} hover:bg-[#FBF2E8]${wasHidden ? ' hidden' : ''}`;
  });
  const activeRow = document.querySelector(`#sens-table-body tr[data-scen-row="${scenId}"]`);
  if (activeRow && window.__tablePaginators['sens-table-body']) {
    jumpPaginatorToRow('sens-table-body', activeRow);
  }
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

  document.querySelectorAll('#plotting-tbody tr.plotting-row, #plotting-table tbody tr.plotting-row').forEach((tr) => {
    const isTop8 = tr.getAttribute('data-top8') === 'true';
    const match = stage === 'all' || isTop8;
    tr.dataset.filterMatch = match ? '1' : '0';
  });
  refreshTablePagination('plotting-tbody', true);
}

function lockTop8Shortlist() {
  const banner = document.getElementById('plotting-lock-banner');
  fetch('/plotting/confirm', {
    method: 'POST',
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  })
    .then((res) => (res.ok ? res.json() : Promise.reject(res)))
    .then(() => {
      if (banner) {
        banner.classList.remove('hidden');
        banner.classList.add('flex');
      }
      showToast('Shortlist 8 Besar Final berhasil dikonfirmasi & disimpan ke SQLite.');
    })
    .catch(() => {
      showToast('Gagal menyimpan Shortlist 8 Besar Final.');
    });
}

// =====================================================================
// PAGINATION TERPADU UNTUK SELURUH TABEL PANJANG
// =====================================================================
window.__tablePaginators = {};

function _buildPageItems(current, totalPages) {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }
  const items = [1];
  const left = Math.max(2, current - 1);
  const right = Math.min(totalPages - 1, current + 1);
  if (left > 2) items.push('...');
  for (let p = left; p <= right; p += 1) items.push(p);
  if (right < totalPages - 1) items.push('...');
  items.push(totalPages);
  return items;
}

function createTablePaginator(tbody, pagerId, defaultSize) {
  const pagerEl = document.getElementById(pagerId);
  const state = { page: 1, pageSize: defaultSize };

  function getMatchingRows() {
    return Array.from(tbody.querySelectorAll(':scope > tr')).filter((tr) => tr.dataset.filterMatch !== '0');
  }

  function render() {
    const allRows = Array.from(tbody.querySelectorAll(':scope > tr'));
    const matching = allRows.filter((tr) => tr.dataset.filterMatch !== '0');
    const total = matching.length;
    const effSize = state.pageSize > 0 ? state.pageSize : Math.max(1, total);
    const totalPages = Math.max(1, Math.ceil(total / effSize));
    if (state.page > totalPages) state.page = totalPages;
    if (state.page < 1) state.page = 1;

    const startIdx = (state.page - 1) * effSize;
    const endIdx = Math.min(total, startIdx + effSize);

    allRows.forEach((tr) => {
      tr.classList.add('hidden');
      tr.style.display = '';
    });
    matching.slice(startIdx, endIdx).forEach((tr) => {
      tr.classList.remove('hidden');
    });

    if (!pagerEl) return;

    const baseOpts = defaultSize === 6 ? [6, 10] : [10, 25, 50];
    const sizeSelectOpts = baseOpts
      .map((sz) => `<option value="${sz}" ${state.pageSize === sz ? 'selected' : ''}>${sz} / hal</option>`)
      .concat(`<option value="0" ${state.pageSize === 0 ? 'selected' : ''}>Semua (${total})</option>`)
      .join('');

    const infoText = total === 0
      ? 'Tidak ada data yang cocok'
      : `Menampilkan <strong class="text-[#221811]">${startIdx + 1}–${endIdx}</strong> dari <strong class="text-[#221811]">${total}</strong> data`;

    const pagesHtml = _buildPageItems(state.page, totalPages)
      .map((item) => {
        if (item === '...') {
          return '<span class="px-1.5 text-[#8C7A6B]">…</span>';
        }
        const active = item === state.page;
        return `<button type="button" data-page-num="${item}" class="min-w-[30px] h-[30px] px-2 rounded-[8px] border text-[12px] font-medium cursor-pointer transition-colors ${active ? 'bg-[#7C441E] border-[#7C441E] text-white' : 'bg-white border-[#D5C3B0] text-[#5E4D40] hover:bg-[#FBF2E8] hover:text-[#7C441E]'}">${item}</button>`;
      })
      .join('');

    pagerEl.innerHTML = `
      <div class="flex flex-wrap items-center gap-2 text-[#5E4D40]">
        <span>${infoText}</span>
        <span class="text-[#D5C3B0]">•</span>
        <label class="inline-flex items-center gap-1.5">
          <span class="text-[#8C7A6B]">Tampil:</span>
          <select data-pager-size class="bg-white border border-[#D5C3B0] rounded-[7px] px-2 py-1 text-[11px] text-[#221811] cursor-pointer focus:outline-none focus:border-[#7C441E]">
            ${sizeSelectOpts}
          </select>
        </label>
      </div>
      <div class="flex items-center gap-1 flex-wrap">
        <button type="button" data-page-nav="prev" ${state.page <= 1 ? 'disabled' : ''}
          class="h-[30px] px-2.5 rounded-[8px] border border-[#D5C3B0] bg-white text-[12px] font-medium text-[#5E4D40] transition-colors ${state.page <= 1 ? 'opacity-45 cursor-not-allowed' : 'hover:bg-[#FBF2E8] hover:text-[#7C441E] cursor-pointer'}">
          &lsaquo; Sebelumnya
        </button>
        ${pagesHtml}
        <button type="button" data-page-nav="next" ${state.page >= totalPages ? 'disabled' : ''}
          class="h-[30px] px-2.5 rounded-[8px] border border-[#D5C3B0] bg-white text-[12px] font-medium text-[#5E4D40] transition-colors ${state.page >= totalPages ? 'opacity-45 cursor-not-allowed' : 'hover:bg-[#FBF2E8] hover:text-[#7C441E] cursor-pointer'}">
          Berikutnya &rsaquo;
        </button>
      </div>
    `;

    const sel = pagerEl.querySelector('[data-pager-size]');
    if (sel) {
      sel.onchange = () => {
        state.pageSize = Number(sel.value);
        state.page = 1;
        render();
      };
    }

    pagerEl.querySelectorAll('[data-page-num]').forEach((btn) => {
      btn.onclick = () => {
        state.page = Number(btn.getAttribute('data-page-num')) || 1;
        render();
      };
    });

    const prevBtn = pagerEl.querySelector('[data-page-nav="prev"]');
    if (prevBtn) {
      prevBtn.onclick = () => {
        if (state.page > 1) {
          state.page -= 1;
          render();
        }
      };
    }
    const nextBtn = pagerEl.querySelector('[data-page-nav="next"]');
    if (nextBtn) {
      nextBtn.onclick = () => {
        if (state.page < totalPages) {
          state.page += 1;
          render();
        }
      };
    }

    if (tbody.id === 'raw-tbody' && typeof syncRawSelectAllState === 'function') {
      syncRawSelectAllState();
    }
  }

  render();
  return {
    refresh(resetPage = false) {
      if (resetPage) state.page = 1;
      render();
    },
    jumpToRow(targetRow) {
      const matching = getMatchingRows();
      const idx = matching.indexOf(targetRow);
      if (idx >= 0) {
        const effSize = state.pageSize > 0 ? state.pageSize : Math.max(1, matching.length);
        state.page = Math.floor(idx / effSize) + 1;
        render();
      }
    },
  };
}

function initTablePaginators() {
  document.querySelectorAll('tbody[data-paginate-tbody]').forEach((tbody) => {
    const tbodyId = tbody.id;
    const pagerId = tbody.getAttribute('data-pager-id');
    const defaultSize = Number(tbody.getAttribute('data-page-size')) || 10;
    if (!tbodyId || !pagerId) return;
    window.__tablePaginators[tbodyId] = createTablePaginator(tbody, pagerId, defaultSize);
  });
}

function refreshTablePagination(tbodyId, resetPage = false) {
  const p = window.__tablePaginators[tbodyId];
  if (p) p.refresh(resetPage);
}

function jumpPaginatorToRow(tbodyId, rowEl) {
  const p = window.__tablePaginators[tbodyId];
  if (p && rowEl) p.jumpToRow(rowEl);
}

document.addEventListener('DOMContentLoaded', () => {
  // Hydrate dynamic progress bars & AHP sliders (tanpa Jinja di dalam inline style CSS)
  document.querySelectorAll('[data-bar-width]').forEach((el) => {
    const w = el.getAttribute('data-bar-width');
    const bg = el.getAttribute('data-bar-color');
    if (w) el.style.width = w;
    if (bg) el.style.backgroundColor = bg;
  });
  document.querySelectorAll('[data-fill-pct]').forEach((el) => {
    const pct = el.getAttribute('data-fill-pct');
    if (pct) el.style.setProperty('--fill-pct', pct);
  });

  // Muat payload JSON standar HTML5 (<script type="application/json">)
  const sawJsonEl = document.getElementById('saw-candidates-json');
  if (sawJsonEl && sawJsonEl.textContent) {
    try {
      window.SAW_CANDIDATES = JSON.parse(sawJsonEl.textContent);
    } catch (err) {
      console.error('Gagal parse SAW_CANDIDATES:', err);
    }
  }
  const sensJsonEl = document.getElementById('sensitivity-scenarios-json');
  if (sensJsonEl && sensJsonEl.textContent) {
    try {
      window.SENSITIVITY_SCENARIOS = JSON.parse(sensJsonEl.textContent);
    } catch (err) {
      console.error('Gagal parse SENSITIVITY_SCENARIOS:', err);
    }
  }

  // Tampilkan flash message dari atribut data-flash-msg
  const toastEl = document.getElementById('ui-toast');
  const flashMsg = toastEl?.getAttribute('data-flash-msg');
  if (flashMsg) {
    showToast(flashMsg);
  }

  // Inisialisasi pagination seluruh tabel panjang
  initTablePaginators();
  syncRawSelectAllState();

  // Jika pengguna membuka /saw?breakdown=KODE dari Dashboard, lompat ke halaman kandidat tersebut
  const breakdownParam = new URLSearchParams(window.location.search).get('breakdown');
  if (breakdownParam) {
    const selRow = document.querySelector(`#saw-tbody tr[data-code="${breakdownParam}"]`);
    if (selRow) jumpPaginatorToRow('saw-tbody', selRow);
  }
});
