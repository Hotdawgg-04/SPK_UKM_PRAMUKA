// Interaksi Frontend SPK UKM Pramuka (Selaras Design System Coklat Pramuka Heritage)

function toggleMobileSidebar() {
  const sb = document.getElementById('app-sidebar');
  if (!sb) return;
  sb.classList.toggle('hidden');
  sb.classList.toggle('flex');
}

function _escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function closeNotificationMenu() {
  const dd = document.getElementById('notif-dropdown');
  const btn = document.getElementById('notif-bell-btn');
  if (dd) dd.classList.add('hidden');
  if (btn) btn.setAttribute('aria-expanded', 'false');
}

function toggleNotificationMenu(evt) {
  if (evt) evt.stopPropagation();
  const dd = document.getElementById('notif-dropdown');
  const btn = document.getElementById('notif-bell-btn');
  if (!dd || !btn) return;
  const willOpen = dd.classList.contains('hidden');
  dd.classList.toggle('hidden', !willOpen);
  btn.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
}

function _renderNotificationDropdown(items) {
  const list = Array.isArray(items) ? items : [];
  const count = list.length;
  const badge = document.getElementById('notif-badge');
  const pill = document.getElementById('notif-header-pill');
  const container = document.getElementById('notif-list');

  if (badge) {
    badge.textContent = String(count);
    badge.classList.toggle('hidden', count === 0);
  }
  if (pill) {
    pill.textContent = count > 0 ? `${count} perlu perhatian` : 'Semua siap';
    pill.className = count > 0
      ? 'px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#FEF3C7] text-[#9A3412]'
      : 'px-2 py-0.5 rounded-full text-[10px] font-semibold bg-[#DCFCE7] text-[#166534]';
  }
  if (!container) return;

  if (count === 0) {
    container.innerHTML = `
      <div class="p-4 flex items-center gap-2.5 bg-[#DCFCE7]/40 text-[#166534] text-[12px]">
        <img alt="" class="size-[16px] shrink-0" src="/static/icons/5ff9f.svg" />
        <span>Tidak ada peringatan aktif. Semua status siap.</span>
      </div>`;
    return;
  }

  container.innerHTML = list.map((n) => {
    const dotCls = n.level === 'danger' ? 'bg-[#DC2626]' : n.level === 'warning' ? 'bg-[#D97706]' : 'bg-[#7C441E]';
    const chipCls = n.level === 'danger'
      ? 'bg-[#FEE2E2] text-[#991B1B] hover:bg-[#FECACA]'
      : n.level === 'warning'
        ? 'bg-[#FEF3C7] text-[#9A3412] hover:bg-[#FDE68A]'
        : 'bg-[#FBF2E8] text-[#7C441E] hover:bg-[#EDE2D5]';
    return `
      <div class="p-3.5 hover:bg-[#FAF6F0]/70 transition-colors flex flex-col gap-1.5">
        <div class="flex items-start gap-2">
          <span class="size-[8px] rounded-full shrink-0 mt-[5px] ${dotCls}"></span>
          <div class="min-w-0 flex-1">
            <p class="text-[12px] font-semibold text-[#221811] leading-[16px]">${_escapeHtml(n.title)}</p>
            <p class="text-[11px] text-[#5E4D40] leading-[15px] mt-0.5">${_escapeHtml(n.detail)}</p>
          </div>
        </div>
        <div class="pl-[16px]">
          <a href="${_escapeHtml(n.href)}"
            class="inline-flex items-center gap-1 px-2.5 py-1 rounded-[7px] text-[11px] font-medium transition-colors ${chipCls}">
            <span>${_escapeHtml(n.action_label)} -&gt;</span>
          </a>
        </div>
      </div>`;
  }).join('');
}

document.addEventListener('click', (evt) => {
  const wrapper = document.getElementById('notif-wrapper');
  if (wrapper && !wrapper.contains(evt.target)) {
    closeNotificationMenu();
  }
});

document.addEventListener('keydown', (evt) => {
  if (evt.key === 'Escape') closeNotificationMenu();
});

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
  const autoCodeInp = document.getElementById('crud-auto-code');
  const codeHint = document.getElementById('crud-code-hint');
  if (!modal || !form) return;

  form.action = '/data/create';
  if (title) title.textContent = 'Tambah Kandidat Baru (Input Data Mentah)';
  if (submitBtn) submitBtn.textContent = 'Simpan & Konversi Data';
  if (autoCodeInp) autoCodeInp.value = '1';
  if (codeInp) {
    codeInp.readOnly = true;
    codeInp.value = modal.getAttribute('data-next-code') || 'A107';
    codeInp.className = 'w-full bg-[#F4EDE4] border border-[#D5C3B0] rounded-[9px] px-3 py-2 text-[13px] font-semibold text-[#7C441E] cursor-not-allowed';
  }
  if (codeHint) codeHint.textContent = 'Otomatis berurutan dari database';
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
  const autoCodeInp = document.getElementById('crud-auto-code');
  const codeHint = document.getElementById('crud-code-hint');
  if (!modal || !form || !cand) return;

  form.action = `/data/${cand.code}/edit`;
  if (title) title.textContent = `Edit Data Mentah Kandidat ${cand.code}`;
  if (submitBtn) submitBtn.textContent = 'Perbarui & Konversi Data';
  if (autoCodeInp) autoCodeInp.value = '0';
  if (codeInp) {
    codeInp.value = cand.code || '';
    codeInp.readOnly = true;
    codeInp.className = 'w-full bg-[#F4EDE4] border border-[#D5C3B0] rounded-[9px] px-3 py-2 text-[13px] font-semibold text-[#5E4D40] opacity-80 cursor-not-allowed';
  }
  if (codeHint) codeHint.textContent = 'Kode kandidat tetap saat edit';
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
  const icon = document.getElementById('validation-banner-icon');
  const text = document.getElementById('validation-banner-text');
  const btn = document.getElementById('verify-btn-label');
  fetch('/data/verify', {
    method: 'POST',
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  })
    .then((res) => (res.ok ? res.json() : Promise.reject(res)))
    .then((data) => {
      const issueCount = Number(data?.issue_count || 0);
      if (banner && text && btn) {
        if (issueCount === 0) {
          banner.className = 'bg-[#DCFCE7] border-[#86EFAC] border rounded-[12px] px-[16px] py-[12px] flex flex-col md:flex-row md:items-center md:justify-between gap-3';
          if (icon) icon.src = '/static/icons/5ff9f.svg';
          text.className = 'text-[12px] leading-[17px] text-[#166534]';
          text.textContent = 'Terverifikasi di SQLite: Operator Data telah memeriksa data mentah dan konversi C1–C5 agar siap diolah Tim Formatur.';
        } else {
          banner.className = 'bg-[#FFEDD5] border-[#FDBA74] border rounded-[12px] px-[16px] py-[12px] flex flex-col md:flex-row md:items-center md:justify-between gap-3';
          if (icon) icon.src = '/static/icons/4d1c7.svg';
          text.className = 'text-[12px] leading-[17px] text-[#9A3412]';
          text.textContent = `Dataset sudah ditandai selesai, namun masih terdapat ${issueCount} kandidat berstatus Perlu Verifikasi. Tinjau kembali agar data benar-benar bersih.`;
        }
        btn.textContent = 'Sudah Diverifikasi';
      }
      if (Array.isArray(data?.notifications)) {
        _renderNotificationDropdown(data.notifications);
      }
      showToast('Status verifikasi dataset disimpan ke SQLite.');
    })
    .catch(() => {
      showToast('Gagal menyimpan status verifikasi.');
    });
}

// =====================================================================
// SCREEN PRIORITAS AHP (MATRIKS SAATY 5x5 DROPDOWN + AUTO-DRAFT + LOCK GATE)
// =====================================================================
function parseSaatyTokenJs(tok) {
  const s = String(tok || '1').trim();
  if (s.includes('/')) {
    const [num, den] = s.split('/', 2).map(Number);
    return den ? num / den : 1;
  }
  const n = Number(s);
  return Number.isFinite(n) && n > 0 ? n : 1;
}

function reciprocalSaatyToken(tok) {
  const s = String(tok || '1').trim();
  if (s === '1') return '1';
  if (/^1\/[1-9]$/.test(s)) return s.slice(2);
  if (/^[2-9]$/.test(s)) return `1/${s}`;
  const num = parseSaatyTokenJs(s.replace(',', '.'));
  if (!num || num <= 0) return '1';
  const inv = 1 / num;
  if (Math.abs(inv - Math.round(inv)) < 1e-3 && inv >= 1 && inv <= 9) {
    return String(Math.round(inv));
  }
  const den = Math.round(num);
  if (Math.abs(num - den) < 1e-3 && den >= 2 && den <= 9) {
    return `1/${den}`;
  }
  return inv.toFixed(2).replace(/\.?0+$/, '').replace('.', ',');
}

function _fmtComma(val, digits) {
  return Number(val).toFixed(digits).replace('.', ',');
}

function computeAhpMatrixJs(mat) {
  const n = 5;
  const colTotals = Array.from({ length: n }, (_, c) =>
    mat.reduce((sum, row) => sum + row[c], 0)
  );
  const norm = mat.map((row) => row.map((v, c) => v / colTotals[c]));
  const weights = norm.map((row) => row.reduce((sum, v) => sum + v, 0) / n);
  const weightedSums = mat.map((row) => row.reduce((sum, v, c) => sum + v * weights[c], 0));
  const cv = weightedSums.map((ws, r) => ws / weights[r]);
  const lambdaMax = cv.reduce((sum, v) => sum + v, 0) / n;
  const ci = (lambdaMax - n) / (n - 1);
  const cr = ci / 1.12;
  return { norm, weights, lambdaMax, ci, cr, isConsistent: cr <= 0.10 };
}

function _saveAhpDraftDebounced(form) {
  const draftUrl = form.getAttribute('data-draft-url');
  const statusEl = document.getElementById('ahp-autosave-status');
  if (!draftUrl || form.getAttribute('data-locked') === '1') return;
  if (statusEl) statusEl.textContent = 'Menyimpan draf perubahan...';

  clearTimeout(window.__ahpDraftTimer);
  window.__ahpDraftTimer = setTimeout(() => {
    const fd = new FormData(form);
    fetch(draftUrl, {
      method: 'POST',
      body: fd,
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
      .then((res) => res.json().then((data) => ({ ok: res.ok, data })))
      .then(({ ok, data }) => {
        if (!statusEl) return;
        if (ok && data.ok) {
          statusEl.textContent = data.is_consistent
            ? 'Draf tersimpan otomatis. Siap dikunci.'
            : `Draf tersimpan (CR ${data.cr_pct} > 10%, perlu revisi).`;
        } else {
          statusEl.textContent = data.error || 'Gagal menyimpan draf otomatis.';
        }
      })
      .catch(() => {
        if (statusEl) statusEl.textContent = 'Gagal menyimpan draf otomatis.';
      });
  }, 250);
}

function onAhpMatrixChange() {
  const form = document.getElementById('ahp-matrix-form');
  if (!form) return;

  const mat = Array.from({ length: 5 }, (_, r) =>
    Array.from({ length: 5 }, (__, c) => (r === c ? 1 : 0))
  );

  for (let r = 1; r <= 5; r += 1) {
    for (let c = r + 1; c <= 5; c += 1) {
      const sel = document.getElementById(`ahp-sel-${r}-${c}`);
      if (!sel) continue;
      const tok = sel.value || '1';
      const val = parseSaatyTokenJs(tok);
      mat[r - 1][c - 1] = val;
      mat[c - 1][r - 1] = 1 / val;
      const recipEl = document.getElementById(`ahp-recip-${c}-${r}`);
      if (recipEl) recipEl.textContent = reciprocalSaatyToken(tok);
    }
  }

  const res = computeAhpMatrixJs(mat);
  const maxW = Math.max(...res.weights, 1e-9);
  const crPctStr = `${_fmtComma(res.cr * 100, 2)}%`;
  const crStr = _fmtComma(res.cr, 4);
  const ciStr = _fmtComma(res.ci, 4);
  const lambdaStr = _fmtComma(res.lambdaMax, 4);

  // Perbarui kartu bobot C1-C5 & bar proporsi
  ['C1', 'C2', 'C3', 'C4', 'C5'].forEach((code, idx) => {
    const w = res.weights[idx];
    const pctEl = document.getElementById(`weight-pct-${code}`);
    const decEl = document.getElementById(`weight-dec-${code}`);
    const barEl = document.getElementById(`weight-bar-${code}`);
    if (pctEl) pctEl.textContent = `${_fmtComma(w * 100, 2)}%`;
    if (decEl) decEl.textContent = `w = ${_fmtComma(w, 4)}`;
    if (barEl) barEl.style.width = `${Math.max(4, Math.round((w / maxW) * 100))}%`;
  });

  // Perbarui ringkasan Audit Excel card
  const audLam = document.getElementById('audit-lambda-str');
  const audCi = document.getElementById('audit-ci-str');
  const audCr = document.getElementById('audit-cr-str');
  if (audLam) audLam.textContent = lambdaStr;
  if (audCi) audCi.textContent = ciStr;
  if (audCr) audCr.textContent = crStr;

  // Perbarui status konsistensi & tombol Kunci Bobot AHP
  const vCard = document.getElementById('ahp-validity-card');
  const vIcon = document.getElementById('ahp-validity-icon');
  const vTitle = document.getElementById('ahp-validity-title');
  const vDesc = document.getElementById('ahp-validity-desc');
  const lockBtn = document.getElementById('btn-ahp-lock');

  if (vCard && vTitle && vDesc) {
    if (res.isConsistent) {
      vCard.className = 'rounded-[14px] p-[18px] border flex flex-col gap-[8px] transition-colors bg-[#DCFCE7] border-[#86EFAC]';
      if (vIcon) vIcon.src = '/static/icons/6853e.svg';
      vTitle.className = 'text-[16px] font-semibold text-[#166534]';
      vTitle.textContent = `Rasio Konsistensi Sah (CR ${crPctStr})`;
      vDesc.className = 'text-[12px] leading-[18px] text-[#166534]';
      vDesc.innerHTML = 'Penilaian perbandingan bebas kontradiksi (&le; 10%). Klik <strong>Kunci Bobot AHP</strong> di atas untuk mengunci bobot sebelum menghitung SAW.';
    } else {
      vCard.className = 'rounded-[14px] p-[18px] border flex flex-col gap-[8px] transition-colors bg-[#FEE2E2] border-[#FCA5A5]';
      if (vIcon) vIcon.src = '/static/icons/4d1c7.svg';
      vTitle.className = 'text-[16px] font-semibold text-[#991B1B]';
      vTitle.textContent = `Tidak Konsisten (CR ${crPctStr} > 10%)`;
      vDesc.className = 'text-[12px] leading-[18px] text-[#991B1B]';
      vDesc.innerHTML = 'Terdapat kontradiksi logis antar pasangan kriteria (CR melebihi 10%). Sesuaikan kembali pilihan dropdown agar tombol <strong>Kunci Bobot AHP</strong> aktif.';
    }
  }

  if (lockBtn) {
    lockBtn.disabled = !res.isConsistent;
    lockBtn.className = res.isConsistent
      ? 'rounded-[10px] px-[16px] py-[9px] text-[13px] font-medium flex items-center gap-[8px] transition-colors bg-[#7C441E] hover:bg-[#633516] text-white cursor-pointer'
      : 'rounded-[10px] px-[16px] py-[9px] text-[13px] font-medium flex items-center gap-[8px] transition-colors bg-[#D5C3B0] text-[#5E4D40] cursor-not-allowed';
  }

  // Perbarui isi Modal Breakdown AHP secara langsung
  for (let r = 0; r < 5; r += 1) {
    for (let c = 0; c < 5; c += 1) {
      const cell = document.getElementById(`modal-norm-${r + 1}-${c + 1}`);
      if (cell) cell.textContent = _fmtComma(res.norm[r][c], 4);
    }
    const wCell = document.getElementById(`modal-weight-${r + 1}`);
    if (wCell) wCell.textContent = _fmtComma(res.weights[r], 4);
  }
  const mLam = document.getElementById('modal-lambda');
  const mCi = document.getElementById('modal-ci');
  const mCr = document.getElementById('modal-cr');
  const mCrBox = document.getElementById('modal-cr-box');
  const mCrLbl = document.getElementById('modal-cr-label');
  if (mLam) mLam.textContent = lambdaStr;
  if (mCi) mCi.textContent = ciStr;
  if (mCr) {
    mCr.textContent = `${crStr} (${res.isConsistent ? 'SAH' : 'TIDAK KONSISTEN'})`;
    mCr.className = `text-[15px] font-bold mt-0.5 font-mono tabular-nums ${res.isConsistent ? 'text-[#166534]' : 'text-[#991B1B]'}`;
  }
  if (mCrBox) {
    mCrBox.className = `rounded-[10px] p-3 border ${res.isConsistent ? 'bg-[#DCFCE7] border-[#86EFAC]' : 'bg-[#FEE2E2] border-[#FCA5A5]'}`;
  }
  if (mCrLbl) {
    mCrLbl.className = `text-[10px] font-bold uppercase ${res.isConsistent ? 'text-[#166534]' : 'text-[#991B1B]'}`;
  }

  _saveAhpDraftDebounced(form);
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

  // Sorot kolom skenario aktif pada Tabel 3 (Matriks Bobot Analisis Sensitivitas)
  const matrixTable = document.getElementById('sens-matrix-table');
  if (matrixTable) {
    matrixTable.querySelectorAll('[data-sens-col]').forEach((cell) => {
      const colId = cell.getAttribute('data-sens-col');
      cell.classList.toggle('ring-1', colId === scenId);
      cell.classList.toggle('ring-inset', colId === scenId);
      cell.classList.toggle('ring-[#F59E0B]', colId === scenId);
    });
    matrixTable.querySelectorAll('thead tr:first-child th[data-sens-col]').forEach((th) => {
      const isAct = th.getAttribute('data-sens-col') === scenId;
      th.classList.toggle('bg-[#FFEDD5]', isAct);
      th.classList.toggle('text-[#7C441E]', isAct);
    });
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
  // Hydrate dynamic progress bars (tanpa Jinja di dalam inline style CSS)
  document.querySelectorAll('[data-bar-width]').forEach((el) => {
    const w = el.getAttribute('data-bar-width');
    const bg = el.getAttribute('data-bar-color');
    if (w) el.style.width = w;
    if (bg) el.style.backgroundColor = bg;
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
