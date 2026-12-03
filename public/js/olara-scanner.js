(function (root, factory) {
    if (typeof module === 'object' && module.exports) {
        module.exports = factory();
    } else if (root) {
        root.OlaraScanner = factory();
    }
})(typeof window !== 'undefined' ? window : (typeof globalThis !== 'undefined' ? globalThis : this), function () {
    'use strict';

    const DEFAULT_THRESHOLDS = {
        high: 0.70,
        medium: 0.45,
    };

    const ALLOWED_IMAGE_MIMES = new Set(['image/jpeg', 'image/png', 'image/webp']);
    const ALLOWED_IMAGE_EXTS = new Set(['jpg', 'jpeg', 'png', 'webp']);

    const EXCLUDED_CROP_COCO_CLASSES = new Set([
        'person', 'cat', 'dog', 'bird', 'horse', 'sheep', 'cow', 'elephant',
        'bear', 'zebra', 'giraffe', 'couch', 'bed', 'dining table', 'toilet'
    ]);

    const NON_WASTE_COCO_CLASSES = new Set([
        'person', 'cat', 'dog', 'bird', 'horse', 'sheep', 'cow', 'elephant',
        'bear', 'zebra', 'giraffe', 'laptop', 'tv', 'cell phone', 'keyboard',
        'mouse', 'remote', 'chair', 'couch', 'bed', 'dining table'
    ]);

    const LEGACY_KEYWORD_TO_OFFICIAL_ID = [
        { id: 1,  keywords: ['carton', 'cardboard', 'box', 'crate', 'kardus', 'packaging'] },
        { id: 2,  keywords: ['duplek', 'duplex', 'carton board'] },
        { id: 3,  keywords: ['paper towel', 'envelope', 'notebook', 'comic book', 'binder', 'menu', 'hvs', 'dokumen'] },
        { id: 4,  keywords: ['book', 'buku'] },
        { id: 5,  keywords: ['iron', 'steel', 'screw', 'nail', 'scissors', 'besi'] },
        { id: 6,  keywords: ['scrap', 'rongsok', 'metal scrap'] },
        { id: 7,  keywords: ['tin can', 'can', 'soda can', 'beer can', 'kaleng'] },
        { id: 8,  keywords: ['pot', 'pan', 'panci', 'wajan', 'alma panci'] },
        { id: 9,  keywords: ['alma kaleng', 'aluminum can', 'ubc'] },
        { id: 10, keywords: ['zinc', 'seng'] },
        { id: 13, keywords: ['water bottle', 'pop bottle', 'plastic bottle', 'bottle', 'pet bening'] },
        { id: 11, keywords: ['pet bening mix', 'blues'] },
        { id: 12, keywords: ['pet biru'] },
        { id: 14, keywords: ['pet warna'] },
        { id: 16, keywords: ['bucket', 'tub', 'ember'] },
        { id: 17, keywords: ['cup', 'plastic cup', 'aqua gelas'] },
        { id: 18, keywords: ['gelas pp b'] },
        { id: 20, keywords: ['mountea', 'ale ale'] },
        { id: 22, keywords: ['oil', 'fat', 'jelantah', 'frying oil', 'cooking oil'] },
        { id: 23, keywords: ['multilayer', 'sachet', 'wrapper'] },
        { id: 24, keywords: ['wine bottle', 'beer bottle', 'wine glass', 'goblet', 'vase', 'pitcher', 'glass', 'beling', 'kaca'] },
        { id: 25, keywords: ['plastic bag', 'shopping bag', 'karung pp', 'sack'] },
        { id: 27, keywords: ['infus', 'botol infus', 'ldpe'] },
        { id: 28, keywords: ['jerigen', 'hemodialisa', 'hdpe', 'water jug'] },
        { id: 31, keywords: ['tutup galon', 'bottle cap'] },
        { id: 32, keywords: ['gas tank', 'lpg', 'gas cylinder', 'tabung gas'] },
        { id: 33, keywords: ['tali plastik', 'rafia', 'strapping'] },
        { id: 34, keywords: ['shoe', 'running shoe', 'sneaker', 'sepatu'] },
        { id: 35, keywords: ['safety boot', 'safety shoe', 'boot'] },
        { id: 36, keywords: ['mika', 'plastik mika'] },
        { id: 37, keywords: ['banner', 'spanduk', 'pvc'] },
        { id: 38, keywords: ['straw', 'sedotan'] },
        { id: 39, keywords: ['toy', 'mainan', 'lego'] },
        { id: 40, keywords: ['pcb', 'circuit board', 'television', 'tv', 'motherboard', 'chip'] },
        { id: 41, keywords: ['wire', 'cable', 'kabel', 'electric wire', 'cord'] },
        { id: 42, keywords: ['newspaper', 'koran'] },
        { id: 45, keywords: ['cloth', 'shirt', 'suit', 'jersey', 'jean', 'trench coat', 'sweatshirt', 'baju'] },
        { id: 46, keywords: ['tire', 'wheel', 'ban bekas'] },
        { id: 56, keywords: ['banana', 'apple', 'orange', 'sandwich', 'pizza', 'broccoli', 'cabbage', 'strawberry', 'food', 'sampah campur'] }
    ];

    function applyTemperatureScaling(rawProbs, temperature) {
        if (!Array.isArray(rawProbs) || rawProbs.length === 0) {
            return [];
        }
        const temp = Number.isFinite(temperature) && temperature > 0 ? temperature : 1.0;
        const logits = rawProbs.map((p) => {
            const safeP = Number.isFinite(p) ? Math.max(p, 1e-12) : 1e-12;
            return Math.log(safeP) / temp;
        });
        const maxLogit = Math.max(...logits);
        const exps = logits.map((l) => Math.exp(l - maxLogit));
        const sumExps = exps.reduce((acc, v) => acc + v, 0);
        if (!Number.isFinite(sumExps) || sumExps <= 0) {
            return rawProbs.map(() => 1 / rawProbs.length);
        }
        return exps.map((e) => e / sumExps);
    }

    function classifyConfidenceTier(maxProb, thresholds) {
        const th = Object.assign({}, DEFAULT_THRESHOLDS, thresholds || {});
        const val = Number.isFinite(maxProb) ? maxProb : 0;
        if (val >= th.high) {
            return 'high';
        }
        if (val >= th.medium) {
            return 'medium';
        }
        return 'low';
    }

    function resolveCanonicalClassMapping(calibratedProbs, metadata, thresholds) {
        const classes = (metadata && Array.isArray(metadata.classes)) ? metadata.classes : [];
        if (classes.length === 0 || !Array.isArray(calibratedProbs) || calibratedProbs.length !== classes.length) {
            return {
                tier: 'low',
                decision: 'abstain',
                top1: null,
                ranked: [],
                autoSelectedOfficialId: null,
                requiresUserConfirmation: true,
                candidateOfficialIds: [],
            };
        }

        const ranked = classes
            .map((clsMeta, idx) => Object.assign({}, clsMeta, { confidence: Number(calibratedProbs[idx] || 0) }))
            .sort((a, b) => b.confidence - a.confidence);

        const top1 = ranked[0];
        const tier = classifyConfidenceTier(top1.confidence, thresholds);

        if (tier === 'low') {
            return {
                tier: 'low',
                decision: 'abstain',
                top1: top1,
                ranked: ranked,
                autoSelectedOfficialId: null,
                requiresUserConfirmation: true,
                candidateOfficialIds: [],
            };
        }

        if (tier === 'medium') {
            const mediumIds = [];
            ranked.slice(0, 3).forEach((entry) => {
                (entry.candidate_official_ids || []).forEach((id) => {
                    if (!mediumIds.includes(id)) {
                        mediumIds.push(id);
                    }
                });
            });
            return {
                tier: 'medium',
                decision: 'medium_confirm',
                top1: top1,
                ranked: ranked,
                autoSelectedOfficialId: null,
                requiresUserConfirmation: true,
                candidateOfficialIds: mediumIds,
            };
        }

        if (top1.mapping_type === 'direct' && top1.requires_user_confirmation === false && top1.primary_official_id) {
            return {
                tier: 'high',
                decision: 'high_direct',
                top1: top1,
                ranked: ranked,
                autoSelectedOfficialId: Number(top1.primary_official_id),
                requiresUserConfirmation: false,
                candidateOfficialIds: (top1.candidate_official_ids || []).map(Number),
            };
        }

        if (top1.mapping_type === 'hierarchical_confirm_required') {
            return {
                tier: 'high',
                decision: 'high_hierarchical_confirm',
                top1: top1,
                ranked: ranked,
                autoSelectedOfficialId: null,
                requiresUserConfirmation: true,
                candidateOfficialIds: (top1.candidate_official_ids || []).map(Number),
            };
        }

        return {
            tier: 'high',
            decision: 'high_residual_confirm',
            top1: top1,
            ranked: ranked,
            autoSelectedOfficialId: null,
            requiresUserConfirmation: true,
            candidateOfficialIds: (top1.candidate_official_ids || []).map(Number),
        };
    }

    function filterCocoBoxes(dets, imgW, imgH) {
        const frameArea = Math.max(1, (imgW || 1) * (imgH || 1));
        return (dets || [])
            .filter((d) => {
                if (!d || !Array.isArray(d.bbox) || d.bbox.length < 4 || d.score < 0.35) {
                    return false;
                }
                const cls = String(d.class || '').toLowerCase();
                if (EXCLUDED_CROP_COCO_CLASSES.has(cls)) {
                    return false;
                }
                const bw = Number(d.bbox[2]);
                const bh = Number(d.bbox[3]);
                const areaRatio = (bw * bh) / frameArea;
                return bw >= 24 && bh >= 24 && areaRatio >= 0.05 && areaRatio <= 0.95;
            })
            .sort((a, b) => b.score - a.score);
    }

    function detectNonWasteDominance(cocoDets, imgW, imgH) {
        const frameArea = Math.max(1, (imgW || 1) * (imgH || 1));
        let topNonWaste = null;

        for (const d of (cocoDets || [])) {
            if (!d || !Array.isArray(d.bbox) || d.score < 0.50) {
                continue;
            }
            const cls = String(d.class || '').toLowerCase();
            if (!NON_WASTE_COCO_CLASSES.has(cls)) {
                continue;
            }
            const areaRatio = (Number(d.bbox[2]) * Number(d.bbox[3])) / frameArea;
            if (areaRatio >= 0.25 && (!topNonWaste || d.score > topNonWaste.score)) {
                topNonWaste = {
                    className: cls,
                    score: d.score,
                    areaRatio: areaRatio,
                };
            }
        }

        return {
            hasNonWasteWarning: topNonWaste !== null,
            dominantClass: topNonWaste ? topNonWaste.className : null,
            dominantScore: topNonWaste ? topNonWaste.score : 0,
            areaRatio: topNonWaste ? topNonWaste.areaRatio : 0,
        };
    }

    function validateImageFileHeader(byteArray, mimeType, fileName, fileSize, maxBytes) {
        const limit = Number.isFinite(maxBytes) && maxBytes > 0 ? maxBytes : (10 * 1024 * 1024);
        if (!Number.isFinite(fileSize) || fileSize <= 0) {
            return { valid: false, reason: 'File gambar kosong atau tidak terbaca.' };
        }
        if (fileSize > limit) {
            const mb = (limit / (1024 * 1024)).toFixed(0);
            return { valid: false, reason: `Ukuran file melebihi batas maksimal ${mb} MB.` };
        }

        const ext = String(fileName || '').split('.').pop().toLowerCase();
        if (!ALLOWED_IMAGE_EXTS.has(ext)) {
            return { valid: false, reason: 'Ekstensi file harus JPG, JPEG, PNG, atau WebP.' };
        }

        const mime = String(mimeType || '').toLowerCase();
        if (mime && !ALLOWED_IMAGE_MIMES.has(mime)) {
            return { valid: false, reason: 'Tipe MIME file bukan gambar yang didukung (JPG/PNG/WebP).' };
        }

        if (!byteArray || byteArray.length < 12) {
            return { valid: false, reason: 'Header file gambar rusak atau tidak valid.' };
        }

        const isJpeg = byteArray[0] === 0xFF && byteArray[1] === 0xD8 && byteArray[2] === 0xFF;
        const isPng = byteArray[0] === 0x89 && byteArray[1] === 0x50 && byteArray[2] === 0x4E && byteArray[3] === 0x47
            && byteArray[4] === 0x0D && byteArray[5] === 0x0A && byteArray[6] === 0x1A && byteArray[7] === 0x0A;
        const isWebp = byteArray[0] === 0x52 && byteArray[1] === 0x49 && byteArray[2] === 0x46 && byteArray[3] === 0x46
            && byteArray[8] === 0x57 && byteArray[9] === 0x45 && byteArray[10] === 0x42 && byteArray[11] === 0x50;

        if (!isJpeg && !isPng && !isWebp) {
            return { valid: false, reason: 'Signature biner file tidak cocok dengan JPEG, PNG, atau WebP yang sah.' };
        }

        return { valid: true, reason: null };
    }

    function computeImageQualityMetrics(rgbaPixels, width, height) {
        if (!rgbaPixels || width < 4 || height < 4) {
            return {
                meanBrightness: 0,
                contrastStd: 0,
                edgeScore: 0,
                isTooDark: true,
                isOverexposed: false,
                isTooFlat: true,
                isBlurry: true,
            };
        }

        const strideX = Math.max(1, Math.floor(width / 64));
        const strideY = Math.max(1, Math.floor(height / 64));
        const lums = [];
        let edgeSum = 0;
        let edgeCount = 0;

        for (let y = 0; y < height - strideY; y += strideY) {
            for (let x = 0; x < width - strideX; x += strideX) {
                const idx = (y * width + x) * 4;
                const lum = 0.299 * rgbaPixels[idx] + 0.587 * rgbaPixels[idx + 1] + 0.114 * rgbaPixels[idx + 2];
                lums.push(lum);

                const idxRight = (y * width + (x + strideX)) * 4;
                const lumRight = 0.299 * rgbaPixels[idxRight] + 0.587 * rgbaPixels[idxRight + 1] + 0.114 * rgbaPixels[idxRight + 2];
                const idxDown = ((y + strideY) * width + x) * 4;
                const lumDown = 0.299 * rgbaPixels[idxDown] + 0.587 * rgbaPixels[idxDown + 1] + 0.114 * rgbaPixels[idxDown + 2];
                edgeSum += Math.abs(lum - lumRight) + Math.abs(lum - lumDown);
                edgeCount += 2;
            }
        }

        const n = Math.max(1, lums.length);
        const meanBrightness = lums.reduce((a, b) => a + b, 0) / n;
        const variance = lums.reduce((acc, v) => acc + Math.pow(v - meanBrightness, 2), 0) / n;
        const contrastStd = Math.sqrt(variance);
        const edgeScore = edgeSum / Math.max(1, edgeCount);

        return {
            meanBrightness: Number(meanBrightness.toFixed(2)),
            contrastStd: Number(contrastStd.toFixed(2)),
            edgeScore: Number(edgeScore.toFixed(2)),
            isTooDark: meanBrightness < 42,
            isOverexposed: meanBrightness > 238,
            isTooFlat: contrastStd < 12,
            isBlurry: edgeScore < 4.5,
        };
    }

    function generateSubmissionToken() {
        if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
            return crypto.randomUUID();
        }
        return 'tok_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 12);
    }

    function createBrowserController(options) {
        const officialMaterials = (options && options.officialMaterials) || [];
        const aiConfig = (options && options.aiConfig) || {};
        const materialsMap = new Map();
        officialMaterials.forEach((item) => {
            materialsMap.set(parseInt(item.id, 10), item);
        });

        let customModel = null;
        let customMetadata = null;
        let cocoModel = null;
        let legacyMobilenet = null;
        let activeEngineMode = 'loading'; // custom | legacy | manual
        let cameraStream = null;
        let userCapturedDataUrl = null;
        let isInferring = false;
        let isSubmitting = false;

        const el = (id) => document.getElementById(id);

        function refreshSubmissionToken() {
            const tokenInput = el('formSubmissionToken');
            if (tokenInput) {
                tokenInput.value = generateSubmissionToken();
            }
        }

        function updateLoadingProgress(pct, text) {
            const bar = el('loadingProgressBar');
            const label = el('loadingPercent');
            const title = el('loadingTitle');
            if (bar) bar.style.width = `${pct}%`;
            if (label) label.textContent = `${pct}%`;
            if (title && text) title.textContent = text;
        }

        function setAdvisoryBanner(level, titleText, detailText) {
            const banner = el('aiAdvisoryBanner');
            if (!banner) return;

            banner.textContent = '';
            if (!level) {
                banner.className = 'hidden rounded-2xl p-3.5 text-xs border';
                return;
            }

            const palette = {
                info: 'bg-sky-50 border-sky-200 text-sky-900',
                warning: 'bg-amber-50 border-amber-300 text-amber-950',
                danger: 'bg-rose-50 border-rose-300 text-rose-950',
                success: 'bg-[#EEF9F2] border-[#BFE7D0] text-[#0B4F38]',
            };

            banner.className = `rounded-2xl p-3.5 text-xs border space-y-1 ${palette[level] || palette.info}`;
            const titleEl = document.createElement('p');
            titleEl.className = 'font-bold';
            titleEl.textContent = titleText;
            const detailEl = document.createElement('p');
            detailEl.className = 'leading-relaxed opacity-90';
            detailEl.textContent = detailText;
            banner.appendChild(titleEl);
            banner.appendChild(detailEl);
        }

        function setLoadingStatusBar(mode, messageText, badgeText) {
            const bar = el('modelLoadingBar');
            if (bar) {
                bar.textContent = '';
                const row = document.createElement('div');
                row.className = 'flex items-center justify-between gap-3 text-xs';

                const left = document.createElement('span');
                left.className = mode === 'custom'
                    ? 'font-bold text-[#168A5B]'
                    : (mode === 'legacy' ? 'font-semibold text-amber-700' : 'font-semibold text-rose-700');
                left.textContent = messageText;

                const right = document.createElement('span');
                right.className = 'text-[#66716B] font-mono shrink-0';
                right.textContent = badgeText;

                row.appendChild(left);
                row.appendChild(right);
                bar.appendChild(row);
            }

            const badge = el('modelStatusBadge');
            if (badge) {
                badge.textContent = '';
                const dot = document.createElement('span');
                const txt = document.createElement('span');
                if (mode === 'custom') {
                    dot.className = 'w-2 h-2 rounded-full bg-emerald-500 inline-block';
                    badge.className = 'text-xs text-emerald-600 font-bold flex items-center gap-1';
                    txt.textContent = 'AI Kustom Aktif';
                } else if (mode === 'legacy') {
                    dot.className = 'w-2 h-2 rounded-full bg-amber-400 inline-block';
                    badge.className = 'text-xs text-amber-700 font-semibold flex items-center gap-1';
                    txt.textContent = 'Mode Alternatif (Legacy)';
                } else {
                    dot.className = 'w-2 h-2 rounded-full bg-rose-500 inline-block';
                    badge.className = 'text-xs text-rose-700 font-semibold flex items-center gap-1';
                    txt.textContent = 'Mode Manual';
                }
                badge.appendChild(dot);
                badge.appendChild(txt);
            }
        }

        function resetFormConfirmationState() {
            const ids = ['formMaterialId', 'formMaterialName', 'formCategory', 'formRecommendation'];
            ids.forEach((id) => {
                const node = el(id);
                if (node) node.value = '';
            });
            ['formConfidence', 'formContamination', 'formPricePerKg'].forEach((id) => {
                const node = el(id);
                if (node) node.value = '0';
            });
            refreshSubmissionToken();

            const actions = el('actionButtons');
            if (actions) actions.classList.add('opacity-40', 'pointer-events-none');
            calculateTotalValue();
        }

        function hideSubMaterialPanel() {
            const panel = el('subMaterialConfirmPanel');
            if (panel) panel.classList.add('hidden');
        }

        function showSubMaterialConfirmPanel(title, description, candidateIds, aiConfidencePct, canonicalLabel) {
            const panel = el('subMaterialConfirmPanel');
            const titleEl = el('subMaterialConfirmTitle');
            const descEl = el('subMaterialConfirmDesc');
            const grid = el('subMaterialConfirmGrid');
            if (!panel || !grid) return;

            if (titleEl) titleEl.textContent = title;
            if (descEl) descEl.textContent = description;
            grid.textContent = '';

            candidateIds.forEach((id) => {
                const mat = materialsMap.get(Number(id));
                if (!mat) return;

                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'text-left text-xs px-3 py-2 rounded-xl border border-[#BFE7D0] bg-white hover:bg-[#DDF4E8] text-[#0B4F38] font-semibold transition flex items-center justify-between gap-2';

                const nameSpan = document.createElement('span');
                nameSpan.textContent = mat.name;

                const priceSpan = document.createElement('span');
                priceSpan.className = 'text-[11px] font-mono text-[#168A5B] shrink-0';
                priceSpan.textContent = `Rp ${Number(mat.price_per_kg).toLocaleString('id-ID')}/kg`;

                btn.appendChild(nameSpan);
                btn.appendChild(priceSpan);
                btn.onclick = () => {
                    confirmOfficialMaterial(mat.id, aiConfidencePct, canonicalLabel);
                    grid.querySelectorAll('button').forEach((b) => {
                        b.className = 'text-left text-xs px-3 py-2 rounded-xl border border-[#BFE7D0] bg-white hover:bg-[#DDF4E8] text-[#0B4F38] font-semibold transition flex items-center justify-between gap-2';
                    });
                    btn.className = 'text-left text-xs px-3 py-2 rounded-xl border-2 border-[#168A5B] bg-[#DDF4E8] text-[#0B4F38] font-bold transition flex items-center justify-between gap-2';
                };
                grid.appendChild(btn);
            });

            panel.classList.remove('hidden');
        }

        function setConfidenceBadge(text, styleKey) {
            const badge = el('resultConfidenceBadge');
            if (!badge) return;
            const classes = {
                high: 'inline-flex items-center gap-1 font-bold text-xs text-[#168A5B] bg-[#EEF9F2] px-2.5 py-1 rounded-full border border-[#BFE7D0]',
                medium: 'inline-flex items-center gap-1 font-bold text-xs text-amber-800 bg-amber-50 px-2.5 py-1 rounded-full border border-amber-300',
                low: 'inline-flex items-center gap-1 font-bold text-xs text-rose-800 bg-rose-50 px-2.5 py-1 rounded-full border border-rose-300',
                neutral: 'inline-flex items-center gap-1 font-bold text-xs text-gray-500 bg-gray-100 px-2.5 py-1 rounded-full border border-gray-200',
            };
            badge.className = classes[styleKey] || classes.neutral;
            badge.textContent = text;
        }

        function showPendingConfirmationPanel(mappingResult, qualityInfo, nonWasteInfo) {
            resetFormConfirmationState();
            const select = el('materialSelectInput');
            if (select) select.value = '';

            const top1 = mappingResult.top1;
            const pct = top1 ? Math.round(top1.confidence * 100) : 0;

            if (mappingResult.decision === 'abstain') {
                el('resultMaterialTitle').textContent = 'Belum Teridentifikasi Otomatis';
                el('resultCategoryText').textContent = 'Keyakinan model rendah (< 45%) atau objek berada di luar cakupan 7 kelas AI.';
                setConfidenceBadge(`${pct}% (Rendah — Abstain)`, 'low');
                el('resultContaminationText').textContent = '—';
                el('contaminationBar').style.width = '0%';
                el('resultRecommendation').textContent = 'Ambil foto ulang dengan pencahayaan cukup atau pilih material secara manual dari daftar 54 jenis resmi di bawah.';
                el('resultPricePerKg').textContent = 'Rp — / kg';
                el('hudMaterialTag').textContent = 'Tidak Dikenal / Pilih Manual';
                el('hudConfidence').textContent = `CONF: ${pct}%`;
                el('hudContamination').textContent = 'ABSTAIN';
                el('hudStatusText').textContent = 'PERLU INPUT MANUAL';
                hideSubMaterialPanel();
                setAdvisoryBanner(
                    'danger',
                    'Material Tidak Dapat Dipastikan Secara Otomatis',
                    'AI tidak memaksakan prediksi jika keyakinan < 45%. Jika ini kain/tekstil, elektronik, minyak jelantah, atau objek non-sampah, pilih manual di dropdown atau ambil foto ulang.'
                );
                return;
            }

            if (mappingResult.decision === 'high_hierarchical_confirm') {
                el('resultMaterialTitle').textContent = `Kandidat Famili: ${top1.display_label_id}`;
                el('resultCategoryText').textContent = `Memerlukan konfirmasi sub-material resmi OLARA (${pct}%).`;
                setConfidenceBadge(`${pct}% (Perlu Konfirmasi)`, 'medium');
                el('resultContaminationText').textContent = 'Menunggu Pilihan';
                el('contaminationBar').style.width = '0%';
                el('resultRecommendation').textContent = 'Model v1 mengklasifikasikan famili material ini secara umum. Pilih sub-jenis spesifik di bawah untuk menetapkan harga/kg yang akurat.';
                el('resultPricePerKg').textContent = 'Pilih sub-material';
                el('hudMaterialTag').textContent = top1.display_label_id;
                el('hudConfidence').textContent = `CONF: ${pct}%`;
                el('hudContamination').textContent = 'PILIH SUB-JENIS';
                el('hudStatusText').textContent = 'KONFIRMASI MATERIAL';

                showSubMaterialConfirmPanel(
                    `Konfirmasi Sub-Material (${top1.display_label_id})`,
                    'Pilih jenis material OLARA yang paling sesuai agar estimasi harga dan kontaminasi tepat:',
                    mappingResult.candidateOfficialIds,
                    pct,
                    top1.display_label_id
                );

                setAdvisoryBanner(
                    'warning',
                    'Konfirmasi Diperlukan (Material Hierarkis & Batas OOD)',
                    'Confidence tinggi menandakan kemiripan famili material, bukan jaminan mutlak (mis. tekstil/kertas tebal dapat terlihat mirip). Pastikan sub-material sesuai barang fisik Anda.'
                );
            } else if (mappingResult.decision === 'high_residual_confirm') {
                const isOrganic = top1.canonical_class === 'organic';
                el('resultMaterialTitle').textContent = top1.display_label_id;
                el('resultCategoryText').textContent = isOrganic
                    ? 'Sampah organik tidak memiliki kategori beli terpisah di OLARA (konfirmasi ke Sampah Campur atau pilih manual).'
                    : 'Residu / sampah campur memerlukan konfirmasi sebelum disimpan.';
                setConfidenceBadge(`${pct}% (${isOrganic ? 'Organik' : 'Residu'})`, 'medium');
                el('resultContaminationText').textContent = 'Menunggu Konfirmasi';
                el('contaminationBar').style.width = '0%';
                el('resultRecommendation').textContent = isOrganic
                    ? 'Sampah organik disarankan untuk dikomposkan atau dipilah terpisah agar tidak mengontaminasi material daur ulang kering.'
                    : 'Pisahkan plastik/kertas/logam bernilai jika masih tercampur, atau konfirmasi sebagai Sampah Campur (ID 56).';
                el('resultPricePerKg').textContent = 'Konfirmasi tujuan';
                el('hudMaterialTag').textContent = top1.display_label_id;
                el('hudConfidence').textContent = `CONF: ${pct}%`;
                el('hudContamination').textContent = 'KONFIRMASI';
                el('hudStatusText').textContent = 'KONFIRMASI MATERIAL';

                showSubMaterialConfirmPanel(
                    isOrganic ? 'Konfirmasi Penanganan Organik / Campuran' : 'Konfirmasi Sampah Campur / Residu',
                    'Konfirmasi ke Sampah Campur (ID 56) atau pilih material lain secara manual dari dropdown:',
                    mappingResult.candidateOfficialIds,
                    pct,
                    top1.display_label_id
                );

                setAdvisoryBanner(
                    'warning',
                    isOrganic ? 'Terdeteksi Sampah Organik' : 'Terdeteksi Sampah Campur / Residu',
                    'OLARA AI v1 belum memisahkan komoditas buyback spesifik dari organik/residu. Konfirmasi manual diperlukan sebelum menyimpan.'
                );
            } else {
                // Medium tier (0.45 - 0.699)
                el('resultMaterialTitle').textContent = `Dugaan Awal: ${top1.display_label_id}`;
                el('resultCategoryText').textContent = `Confidence sedang (${pct}%). Harap verifikasi dari opsi di bawah.`;
                setConfidenceBadge(`${pct}% (Sedang — Verifikasi)`, 'medium');
                el('resultContaminationText').textContent = 'Perlu Verifikasi';
                el('contaminationBar').style.width = '0%';
                el('resultRecommendation').textContent = 'Confidence model berada pada rentang sedang (45%–69%). Konfirmasi material yang benar di bawah atau ambil foto ulang lebih dekat.';
                el('resultPricePerKg').textContent = 'Menunggu pilihan';
                el('hudMaterialTag').textContent = `Dugaan: ${top1.display_label_id}`;
                el('hudConfidence').textContent = `CONF: ${pct}%`;
                el('hudContamination').textContent = 'VERIFIKASI';
                el('hudStatusText').textContent = 'PERLU KONFIRMASI';

                showSubMaterialConfirmPanel(
                    'Konfirmasi Prediksi Sedang (45%–69%)',
                    'Pilih kandidat material yang sesuai atau gunakan dropdown 54 material resmi:',
                    mappingResult.candidateOfficialIds,
                    pct,
                    top1.display_label_id
                );

                setAdvisoryBanner(
                    'warning',
                    'Confidence Sedang — Mohon Konfirmasi',
                    'Objek mungkin kurang jelas, tertutup bayangan, atau berbeda sudut dari data latih. Pilih material yang sesuai secara eksplisit.'
                );
            }

            if (nonWasteInfo && nonWasteInfo.hasNonWasteWarning) {
                setAdvisoryBanner(
                    'danger',
                    `Peringatan Objek Non-Sampah (${nonWasteInfo.dominantClass})`,
                    `COCO-SSD mendeteksi objek non-sampah (${nonWasteInfo.dominantClass}, ${Math.round(nonWasteInfo.dominantScore * 100)}%). Pastikan kamera mengarah ke sampah material yang valid.`
                );
            } else if (qualityInfo && (qualityInfo.isTooDark || qualityInfo.isBlurry || qualityInfo.isTooFlat)) {
                const reasons = [];
                if (qualityInfo.isTooDark) reasons.push('pencahayaan gelap');
                if (qualityInfo.isBlurry) reasons.push('gambar tampak blur');
                if (qualityInfo.isTooFlat) reasons.push('kontras rendah');
                setAdvisoryBanner(
                    'warning',
                    'Kualitas Citra Kurang Optimal',
                    `Terdeteksi ${reasons.join(', ')}. Pertimbangkan foto ulang di tempat terang jika kandidat kurang tepat.`
                );
            }
        }

        function updateResultPanel(wasteInfo, confidencePct, metaNote) {
            const confPct = Math.max(0, Math.min(100, Math.round(confidencePct || 0)));
            const contamPct = Number(wasteInfo.contamination || 5);
            const cleanLabel = contamPct <= 5 ? 'Sangat Bersih' : contamPct <= 15 ? 'Cukup Bersih' : contamPct <= 30 ? 'Perlu Pembersihan' : 'Kotor';
            const barColor = contamPct <= 10 ? 'from-emerald-500 to-emerald-400' : contamPct <= 25 ? 'from-yellow-400 to-yellow-300' : 'from-red-500 to-red-400';

            el('hudMaterialTag').textContent = wasteInfo.name;
            el('hudConfidence').textContent = `CONF: ${confPct}%`;
            el('hudContamination').textContent = `KONTAMINASI: ${contamPct}%`;
            el('hudStatusText').textContent = 'TERKONFIRMASI';

            el('resultMaterialTitle').textContent = wasteInfo.name;
            el('resultCategoryText').textContent = `Kategori: ${wasteInfo.category} • Standar Harga Resmi OLARA${metaNote ? ` (${metaNote})` : ''}`;
            setConfidenceBadge(`${confPct}%`, confPct >= 70 ? 'high' : (confPct >= 45 ? 'medium' : 'neutral'));
            el('resultContaminationText').textContent = `${contamPct}% (${cleanLabel})`;
            el('contaminationBar').style.width = `${Math.min(100, Math.max(10, contamPct * 3))}%`;
            el('contaminationBar').className = `h-full rounded-full transition-all duration-500 bg-gradient-to-r ${barColor}`;
            el('resultRecommendation').textContent = wasteInfo.recommendation || 'Pastikan material kering dan bersih sebelum disetor.';

            const priceEl = el('resultPricePerKg');
            priceEl.textContent = '';
            priceEl.appendChild(document.createTextNode(`Rp ${Number(wasteInfo.price_per_kg).toLocaleString('id-ID')} `));
            const unitSpan = document.createElement('span');
            unitSpan.className = 'text-xs font-semibold text-[#168A5B]';
            unitSpan.textContent = `/ ${wasteInfo.unit || 'kg'}`;
            priceEl.appendChild(unitSpan);

            el('formMaterialId').value = wasteInfo.id;
            el('formMaterialName').value = wasteInfo.name;
            el('formCategory').value = wasteInfo.category;
            el('formConfidence').value = confPct;
            el('formContamination').value = contamPct;
            el('formPricePerKg').value = wasteInfo.price_per_kg;
            el('formRecommendation').value = wasteInfo.recommendation || '';
            refreshSubmissionToken();

            calculateTotalValue();
            if (window.lucide) window.lucide.createIcons();
            el('actionButtons').classList.remove('opacity-40', 'pointer-events-none');
        }

        function confirmOfficialMaterial(id, confidencePct, sourceNote) {
            const mat = materialsMap.get(Number(id));
            if (!mat) return;

            const select = el('materialSelectInput');
            if (select) select.value = String(mat.id);
            const searchInput = el('materialSearchInput');
            if (searchInput) searchInput.value = mat.name;

            updateResultPanel(mat, confidencePct, sourceNote);
        }

        function showDetectedCanonicalCandidates(rankedClasses) {
            const panel = el('detectedObjectsList');
            const grid = el('detectedObjectsGrid');
            if (!panel || !grid) return;

            panel.classList.remove('hidden');
            el('detectedCount').textContent = `${Math.min(4, rankedClasses.length)} kandidat kelas AI`;
            grid.textContent = '';

            rankedClasses.slice(0, 4).forEach((entry, idx) => {
                const chip = document.createElement('div');
                chip.className = `text-xs px-3 py-1.5 rounded-xl border ${idx === 0 ? 'border-[#168A5B] bg-[#EEF9F2] text-[#168A5B] font-bold' : 'border-gray-200 bg-gray-50 text-gray-700 font-medium'} flex items-center gap-1.5`;

                const labelSpan = document.createElement('span');
                labelSpan.textContent = entry.display_label_id;
                const pctSpan = document.createElement('span');
                pctSpan.className = 'opacity-70 text-[10px] font-mono';
                pctSpan.textContent = `${Math.round(entry.confidence * 100)}%`;

                chip.appendChild(labelSpan);
                chip.appendChild(pctSpan);
                grid.appendChild(chip);
            });
        }

        function showLegacyCandidateButtons(candidates) {
            const panel = el('detectedObjectsList');
            const grid = el('detectedObjectsGrid');
            if (!panel || !grid) return;

            panel.classList.remove('hidden');
            el('detectedCount').textContent = `${candidates.length} kandidat`;
            grid.textContent = '';

            candidates.slice(0, 6).forEach((item, idx) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = `text-xs px-3 py-1.5 rounded-xl border ${idx === 0 ? 'border-[#168A5B] bg-[#EEF9F2] text-[#168A5B] font-bold' : 'border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700'} transition font-medium flex items-center gap-1.5`;

                const nameSpan = document.createElement('span');
                nameSpan.textContent = item.wasteInfo.name;
                const pctSpan = document.createElement('span');
                pctSpan.className = 'opacity-70 text-[10px] font-mono';
                pctSpan.textContent = `${item.confidence}%`;

                btn.appendChild(nameSpan);
                btn.appendChild(pctSpan);
                btn.onclick = () => selectOfficialMaterialById(item.wasteInfo.id, { currentTarget: btn });
                grid.appendChild(btn);
            });
        }

        function drawBoundingBoxes(canvas, validBoxes, labelText, strokeColor, imgW, imgH) {
            const cont = el('viewfinderContainer');
            if (!canvas || !cont) return;
            canvas.width = cont.offsetWidth || imgW;
            canvas.height = cont.offsetHeight || imgH;
            const ctx = canvas.getContext('2d');
            ctx.clearRect(0, 0, canvas.width, canvas.height);

            const sx = canvas.width / Math.max(1, imgW);
            const sy = canvas.height / Math.max(1, imgH);

            if (validBoxes && validBoxes.length > 0) {
                validBoxes.slice(0, 4).forEach((det, idx) => {
                    const [bx, by, bw, bh] = det.bbox;
                    const x = bx * sx;
                    const y = by * sy;
                    const w = bw * sx;
                    const h = bh * sy;
                    const color = idx === 0 ? (strokeColor || '#10B981') : '#3B82F6';

                    ctx.strokeStyle = color;
                    ctx.lineWidth = 2.5;
                    ctx.strokeRect(x, y, w, h);

                    const text = idx === 0 ? labelText : `${det.class} (${Math.round(det.score * 100)}%)`;
                    ctx.font = 'bold 12px monospace';
                    const lw = ctx.measureText(text).width + 12;
                    ctx.fillStyle = 'rgba(0,0,0,0.8)';
                    ctx.fillRect(x, Math.max(0, y - 24), lw, 24);
                    ctx.fillStyle = color;
                    ctx.fillText(text, x + 6, Math.max(16, y - 7));
                });
            } else {
                const padX = canvas.width * 0.15;
                const padY = canvas.height * 0.15;
                const w = canvas.width - padX * 2;
                const h = canvas.height - padY * 2;
                ctx.strokeStyle = strokeColor || '#10B981';
                ctx.lineWidth = 1.5;
                ctx.setLineDash([6, 6]);
                ctx.strokeRect(padX, padY, w, h);
                ctx.setLineDash([]);

                ctx.font = 'bold 12px monospace';
                const lw = ctx.measureText(labelText).width + 14;
                ctx.fillStyle = 'rgba(0,0,0,0.85)';
                ctx.fillRect(padX, Math.max(0, padY - 26), lw, 26);
                ctx.fillStyle = strokeColor || '#10B981';
                ctx.fillText(labelText, padX + 7, Math.max(18, padY - 8));
            }
        }

        function classifyCanvasWithCustomModel(canvas) {
            const [, inputH, inputW] = customMetadata.input_shape || [1, 224, 224, 3];
            const rawProbs = window.tf.tidy(() => {
                const raw = window.tf.browser.fromPixels(canvas);
                const resized = window.tf.image.resizeBilinear(raw, [inputH, inputW]);
                const normalized = resized.toFloat().div(127.5).sub(1.0).expandDims(0);
                const output = customModel.predict(normalized);
                return Array.from(output.dataSync());
            });
            const temp = (customMetadata.calibration && customMetadata.calibration.temperature) || 0.8623;
            return applyTemperatureScaling(rawProbs, temp);
        }

        function cropCanvasBox(srcCanvas, bbox, padRatio) {
            const pad = Number.isFinite(padRatio) ? padRatio : 0.08;
            const [bx, by, bw, bh] = bbox;
            const px = bw * pad;
            const py = bh * pad;
            const x = Math.max(0, Math.floor(bx - px));
            const y = Math.max(0, Math.floor(by - py));
            const x2 = Math.min(srcCanvas.width, Math.ceil(bx + bw + px));
            const y2 = Math.min(srcCanvas.height, Math.ceil(by + bh + py));
            const cw = Math.max(1, x2 - x);
            const ch = Math.max(1, y2 - y);
            const out = document.createElement('canvas');
            out.width = cw;
            out.height = ch;
            out.getContext('2d').drawImage(srcCanvas, x, y, cw, ch, 0, 0, cw, ch);
            return out;
        }

        async function loadAiModels() {
            const activeVersion = aiConfig.active_version || 'olara-waste-v1.0.0-option-a';
            const modelCfg = aiConfig.model || {};
            const pill = el('modelVersionPill');
            if (pill) pill.textContent = activeVersion;

            try {
                updateLoadingProgress(15, 'Memeriksa TensorFlow.js runtime...');
                if (typeof window.tf === 'undefined') {
                    throw new Error('TensorFlow.js tidak dapat dimuat.');
                }

                if (modelCfg.type === 'legacy_cdn') {
                    await loadLegacyFallbackModels('Rollback konfigurasi aktif ke mode Legacy MobileNet v2 + COCO-SSD.');
                    return;
                }

                updateLoadingProgress(35, 'Memuat metadata model kustom OLARA...');
                const metaRes = await fetch(modelCfg.metadata_url || '/models/olara-waste-model/metadata.json', { cache: 'no-cache' });
                if (!metaRes.ok) {
                    throw new Error(`HTTP ${metaRes.status} saat memuat metadata.json`);
                }
                customMetadata = await metaRes.json();

                updateLoadingProgress(65, 'Memuat MobileNetV3-Small OLARA GraphModel...');
                customModel = await window.tf.loadGraphModel(modelCfg.model_url || '/models/olara-waste-model/model.json');

                // Warmup once inside tidy to compile WebGL shaders without leaking tensors
                window.tf.tidy(() => {
                    const shape = customMetadata.input_shape || [1, 224, 224, 3];
                    const dummy = window.tf.zeros(shape);
                    const out = customModel.predict(dummy);
                    out.dataSync();
                });

                updateLoadingProgress(85, 'Memuat COCO-SSD (deteksi multi-objek & non-sampah)...');
                if (typeof window.cocoSsd !== 'undefined') {
                    try {
                        cocoModel = await window.cocoSsd.load({ base: 'mobilenet_v2' });
                    } catch (cocoErr) {
                        console.warn('COCO-SSD opsional gagal dimuat, lanjut dengan model kustom saja:', cocoErr);
                    }
                }

                updateLoadingProgress(100, 'Model AI Kustom Siap');
                activeEngineMode = 'custom';
                setLoadingStatusBar(
                    'custom',
                    `Model Kustom Aktif (${customMetadata.model_version}) — 7 famili sampah (3 langsung + 13 konfirmasi)`,
                    `TFJS ${window.tf.getBackend ? window.tf.getBackend() : 'webgl'}`
                );
            } catch (err) {
                console.warn('Gagal memuat model kustom OLARA:', err);
                if (aiConfig.fallback_enabled !== false) {
                    await loadLegacyFallbackModels(`Model kustom gagal dimuat (${err.message}). Menggunakan metode alternatif Legacy.`);
                } else {
                    activeEngineMode = 'manual';
                    setLoadingStatusBar('manual', `Model kustom gagal dimuat (${err.message}). Gunakan pemilih manual 54 material.`, 'Manual Only');
                    setAdvisoryBanner('danger', 'Model AI Tidak Tersedia', `${err.message}. Silakan pilih jenis barang secara manual di daftar 54 material resmi.`);
                }
            }
        }

        async function loadLegacyFallbackModels(reasonMsg) {
            try {
                updateLoadingProgress(55, 'Memuat model alternatif Legacy...');
                if (typeof window.mobilenet !== 'undefined') {
                    legacyMobilenet = await window.mobilenet.load({ version: 2, alpha: 1.0 });
                }
                if (typeof window.cocoSsd !== 'undefined' && !cocoModel) {
                    cocoModel = await window.cocoSsd.load({ base: 'mobilenet_v2' });
                }
                updateLoadingProgress(100, 'Mode Alternatif Siap');
                activeEngineMode = (legacyMobilenet || cocoModel) ? 'legacy' : 'manual';
                setLoadingStatusBar(
                    activeEngineMode,
                    reasonMsg,
                    activeEngineMode === 'legacy' ? 'Legacy Fallback' : 'Manual Only'
                );
                setAdvisoryBanner('warning', 'Menggunakan Metode Alternatif (Legacy)', reasonMsg);
            } catch (legacyErr) {
                activeEngineMode = 'manual';
                setLoadingStatusBar('manual', 'Model AI tidak tersedia. Silakan pilih material secara manual dari 54 jenis resmi.', 'Manual Only');
                setAdvisoryBanner('danger', 'AI Offline / Tidak Tersedia', 'Sistem tidak dapat memuat model neural network. Silakan pilih material secara manual.');
            }
        }

        async function runDetection(imageCanvas, imgW, imgH) {
            if (isInferring) return;
            isInferring = true;

            try {
                const qualitySampleCanvas = document.createElement('canvas');
                qualitySampleCanvas.width = Math.min(160, imageCanvas.width);
                qualitySampleCanvas.height = Math.min(120, imageCanvas.height);
                const qCtx = qualitySampleCanvas.getContext('2d');
                qCtx.drawImage(imageCanvas, 0, 0, qualitySampleCanvas.width, qualitySampleCanvas.height);
                const qPixels = qCtx.getImageData(0, 0, qualitySampleCanvas.width, qualitySampleCanvas.height).data;
                const qualityInfo = computeImageQualityMetrics(qPixels, qualitySampleCanvas.width, qualitySampleCanvas.height);

                let rawCocoDets = [];
                if (cocoModel) {
                    try {
                        rawCocoDets = await cocoModel.detect(imageCanvas);
                    } catch (e) {
                        console.warn('COCO-SSD detect warning:', e);
                    }
                }
                const validBoxes = filterCocoBoxes(rawCocoDets, imgW, imgH);
                const nonWasteInfo = detectNonWasteDominance(rawCocoDets, imgW, imgH);

                if (activeEngineMode === 'custom' && customModel && customMetadata) {
                    const thresholds = aiConfig.thresholds || DEFAULT_THRESHOLDS;
                    const strategy = aiConfig.coco_crop_strategy || 'hybrid_multi_crop';

                    // Empirical benchmark (coco_crop_benchmark.json): direct full-frame is primary (91.43% vs 85.71% crop).
                    let calibratedProbs = classifyCanvasWithCustomModel(imageCanvas);

                    // If >= 2 valid COCO boxes exist under hybrid_multi_crop, evaluate each cropped object too
                    if (strategy === 'hybrid_multi_crop' && validBoxes.length >= 2) {
                        const cropResults = validBoxes.slice(0, 4).map((box) => {
                            const crop = cropCanvasBox(imageCanvas, box.bbox, 0.08);
                            const probs = classifyCanvasWithCustomModel(crop);
                            return { probs, maxP: Math.max(...probs) };
                        });
                        cropResults.sort((a, b) => b.maxP - a.maxP);
                        if (cropResults[0] && cropResults[0].maxP > Math.max(...calibratedProbs)) {
                            calibratedProbs = cropResults[0].probs;
                        }
                    }

                    const mapping = resolveCanonicalClassMapping(calibratedProbs, customMetadata, thresholds);
                    showDetectedCanonicalCandidates(mapping.ranked);

                    const topPct = mapping.top1 ? Math.round(mapping.top1.confidence * 100) : 0;
                    const bboxLabel = mapping.decision === 'abstain'
                        ? `Tidak Pasti (${topPct}%)`
                        : `${mapping.top1.display_label_id} — ${topPct}%`;
                    const boxColor = mapping.tier === 'high' ? '#10B981' : (mapping.tier === 'medium' ? '#F59E0B' : '#EF4444');
                    drawBoundingBoxes(el('detectionCanvas'), validBoxes, bboxLabel, boxColor, imgW, imgH);

                    if (mapping.decision === 'high_direct' && mapping.autoSelectedOfficialId) {
                        hideSubMaterialPanel();
                        confirmOfficialMaterial(mapping.autoSelectedOfficialId, topPct, customMetadata.model_version);
                        if (nonWasteInfo.hasNonWasteWarning) {
                            setAdvisoryBanner(
                                'danger',
                                `Peringatan Objek Non-Sampah (${nonWasteInfo.dominantClass})`,
                                `Terdeteksi objek non-sampah (${nonWasteInfo.dominantClass}). Pastikan objek yang dipindai memang sampah material yang valid.`
                            );
                        } else if (qualityInfo.isTooDark || qualityInfo.isBlurry) {
                            setAdvisoryBanner('warning', 'Kualitas Foto Kurang Terang / Blur', 'Hasil tersedia, namun foto lebih terang meningkatkan akurasi.');
                        } else {
                            setAdvisoryBanner(
                                'success',
                                `Terdeteksi Otomatis (${mapping.top1.display_label_id})`,
                                'Prediksi confidence tinggi (>= 70%). Harap tetap cek kesesuaian material fisik sebelum menyimpan (model belum mengenali kain/e-waste).'
                            );
                        }
                    } else {
                        showPendingConfirmationPanel(mapping, qualityInfo, nonWasteInfo);
                    }
                    return;
                }

                if (activeEngineMode === 'legacy' && (legacyMobilenet || cocoModel)) {
                    let mobPreds = [];
                    if (legacyMobilenet) {
                        mobPreds = await legacyMobilenet.classify(imageCanvas, 6);
                    }
                    const legacyCandidates = resolveLegacyCandidates(rawCocoDets, mobPreds);
                    if (legacyCandidates.length === 0) {
                        resetFormConfirmationState();
                        hideSubMaterialPanel();
                        drawBoundingBoxes(el('detectionCanvas'), validBoxes, 'Pilih Manual', '#F59E0B', imgW, imgH);
                        setAdvisoryBanner('warning', 'Fallback Legacy Tidak Menemukan Kecocokan', 'Silakan pilih jenis barang secara manual dari dropdown 54 material.');
                        return;
                    }
                    drawBoundingBoxes(el('detectionCanvas'), validBoxes, `${legacyCandidates[0].wasteInfo.name} (${legacyCandidates[0].confidence}%)`, '#F59E0B', imgW, imgH);
                    showLegacyCandidateButtons(legacyCandidates);
                    confirmOfficialMaterial(legacyCandidates[0].wasteInfo.id, legacyCandidates[0].confidence, 'Fallback Legacy');
                    return;
                }

                // Manual-only fallback (never fabricate fake predictions)
                resetFormConfirmationState();
                drawBoundingBoxes(el('detectionCanvas'), [], 'Pilih Manual', '#EF4444', imgW, imgH);
                setAdvisoryBanner('warning', 'Mode Manual Aktif', 'AI tidak aktif. Pilih jenis sampah secara manual untuk menghitung estimasi harga.');
            } finally {
                isInferring = false;
            }
        }

        function resolveLegacyCandidates(cocoDets, mobilenetDets) {
            const candidates = [];
            const seen = new Set();

            (mobilenetDets || []).forEach((pred) => {
                const lower = String(pred.className || '').toLowerCase();
                LEGACY_KEYWORD_TO_OFFICIAL_ID.forEach((mapping) => {
                    if (mapping.keywords.some((kw) => lower.includes(kw)) && !seen.has(mapping.id)) {
                        seen.add(mapping.id);
                        const item = materialsMap.get(mapping.id);
                        if (item) {
                            candidates.push({
                                id: item.id,
                                wasteInfo: item,
                                confidence: Math.round(Math.min(99, Math.max(30, pred.probability * 100))),
                            });
                        }
                    }
                });
            });

            (cocoDets || []).forEach((det) => {
                const lower = String(det.class || '').toLowerCase();
                LEGACY_KEYWORD_TO_OFFICIAL_ID.forEach((mapping) => {
                    if (mapping.keywords.some((kw) => lower.includes(kw)) && !seen.has(mapping.id)) {
                        seen.add(mapping.id);
                        const item = materialsMap.get(mapping.id);
                        if (item) {
                            candidates.push({
                                id: item.id,
                                wasteInfo: item,
                                confidence: Math.round(Math.min(99, Math.max(30, det.score * 100))),
                            });
                        }
                    }
                });
            });

            return candidates.sort((a, b) => b.confidence - a.confidence);
        }

        function stopCameraStream() {
            if (cameraStream) {
                cameraStream.getTracks().forEach((track) => {
                    try { track.stop(); } catch (e) {}
                });
                cameraStream = null;
            }
        }

        async function activateCamera() {
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                showCameraHelpModal();
                return;
            }

            try {
                stopCameraStream();
                cameraStream = await navigator.mediaDevices.getUserMedia({
                    video: {
                        facingMode: 'environment',
                        width: { ideal: 1280 },
                        height: { ideal: 720 },
                    },
                });
                const video = el('cameraFeed');
                video.srcObject = cameraStream;
                video.classList.remove('hidden');
                await video.play();

                el('cameraOffScreen').classList.add('hidden');
                el('scannerPreviewImg').classList.add('hidden');
                el('activateCameraBtn').classList.add('hidden');
                el('captureBtn').classList.remove('hidden');
                el('retakeBtn').classList.add('hidden');
                el('hudOverlay').classList.remove('opacity-0');
                el('hudStatusText').textContent = 'KAMERA AKTIF';
                el('hudMaterialTag').textContent = 'Arahkan ke sampah...';
                el('hudConfidence').textContent = 'CONF: —';
                el('hudContamination').textContent = 'MENUNGGU';
            } catch (err) {
                showCameraHelpModal();
            }
        }

        function showCameraHelpModal() {
            const modal = el('cameraHelpModal');
            if (modal) {
                modal.classList.remove('hidden');
                if (window.lucide) window.lucide.createIcons();
            }
        }

        function closeCameraHelpModal() {
            const modal = el('cameraHelpModal');
            if (modal) modal.classList.add('hidden');
        }

        function triggerDirectCameraCapture() {
            closeCameraHelpModal();
            const input = el('cameraFileInput');
            if (input) input.click();
        }

        async function captureAndDetect() {
            if (isInferring) return;
            const video = el('cameraFeed');
            const rawW = video.videoWidth || video.clientWidth || 640;
            const rawH = video.videoHeight || video.clientHeight || 480;
            const scale = Math.min(1, 1280 / Math.max(rawW, rawH));
            const w = Math.max(1, Math.round(rawW * scale));
            const h = Math.max(1, Math.round(rawH * scale));

            const cap = document.createElement('canvas');
            cap.width = w;
            cap.height = h;
            cap.getContext('2d').drawImage(video, 0, 0, w, h);

            userCapturedDataUrl = cap.toDataURL('image/jpeg', 0.92);
            const previewImg = el('scannerPreviewImg');
            previewImg.src = userCapturedDataUrl;
            previewImg.classList.remove('hidden');

            try { video.pause(); } catch (e) {}
            video.classList.add('hidden');

            el('captureBtn').classList.add('hidden');
            el('retakeBtn').classList.remove('hidden');
            el('hudStatusText').textContent = 'MENGANALISIS...';
            el('hudMaterialTag').textContent = 'Memproses citra AI...';

            await runDetection(cap, w, h);
        }

        function retakePhoto() {
            const video = el('cameraFeed');
            const previewImg = el('scannerPreviewImg');
            previewImg.classList.add('hidden');
            previewImg.src = '';
            userCapturedDataUrl = null;

            const canvas = el('detectionCanvas');
            canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);

            if (cameraStream) {
                video.classList.remove('hidden');
                video.play().catch(() => {});
                el('captureBtn').classList.remove('hidden');
            } else {
                el('cameraOffScreen').classList.remove('hidden');
                el('activateCameraBtn').classList.remove('hidden');
            }

            el('retakeBtn').classList.add('hidden');
            el('hudStatusText').textContent = cameraStream ? 'KAMERA AKTIF' : 'AI AKTIF';
            el('hudContamination').textContent = 'MENUNGGU';
            el('hudMaterialTag').textContent = 'Arahkan ke sampah...';
            el('hudConfidence').textContent = 'CONF: —';
            el('detectedObjectsList').classList.add('hidden');
            hideSubMaterialPanel();
            setAdvisoryBanner(null, '', '');
            resetFormConfirmationState();
        }

        async function handleFileUpload(event) {
            const file = event && event.target && event.target.files ? event.target.files[0] : null;
            if (!file) return;

            try {
                const headerBuf = await file.slice(0, 16).arrayBuffer();
                const headerBytes = new Uint8Array(headerBuf);
                const check = validateImageFileHeader(headerBytes, file.type, file.name, file.size, aiConfig.max_upload_bytes);
                if (!check.valid) {
                    setAdvisoryBanner('danger', 'File Ditolak', check.reason);
                    event.target.value = '';
                    return;
                }
            } catch (readErr) {
                setAdvisoryBanner('danger', 'File Tidak Dapat Dibaca', 'Gagal memverifikasi file gambar yang diunggah.');
                return;
            }

            const reader = new FileReader();
            reader.onload = (e) => {
                const img = new Image();
                img.onload = async () => {
                    const natW = img.naturalWidth || 640;
                    const natH = img.naturalHeight || 480;
                    const scale = Math.min(1, 1280 / Math.max(natW, natH));
                    const w = Math.max(1, Math.round(natW * scale));
                    const h = Math.max(1, Math.round(natH * scale));

                    const cap = document.createElement('canvas');
                    cap.width = w;
                    cap.height = h;
                    cap.getContext('2d').drawImage(img, 0, 0, w, h);

                    userCapturedDataUrl = e.target.result;
                    const preview = el('scannerPreviewImg');
                    preview.src = userCapturedDataUrl;
                    preview.classList.remove('hidden');

                    const video = el('cameraFeed');
                    try { video.pause(); } catch (err) {}
                    video.classList.add('hidden');

                    el('cameraOffScreen').classList.add('hidden');
                    el('hudOverlay').classList.remove('opacity-0');
                    el('hudStatusText').textContent = 'MENGANALISIS...';
                    el('hudMaterialTag').textContent = 'Memproses citra AI...';
                    el('activateCameraBtn').classList.add('hidden');
                    el('captureBtn').classList.add('hidden');
                    el('retakeBtn').classList.remove('hidden');

                    await runDetection(cap, w, h);
                };
                img.onerror = () => {
                    setAdvisoryBanner('danger', 'Gambar Rusak', 'Browser gagal mendekode gambar. Gunakan file JPG, PNG, atau WebP yang valid.');
                };
                img.src = e.target.result;
            };
            reader.readAsDataURL(file);
        }

        function onMaterialSelectChange(id) {
            const numId = parseInt(id, 10);
            if (!numId) return;
            const item = materialsMap.get(numId);
            if (!item) return;

            const searchInput = el('materialSearchInput');
            if (searchInput) searchInput.value = item.name;

            document.querySelectorAll('#quickCategoryChips .quick-chip').forEach((btn) => {
                btn.classList.remove('border-[#168A5B]', 'bg-[#EEF9F2]', 'text-[#168A5B]', 'font-bold');
                btn.classList.add('border-gray-200', 'text-gray-700');
            });

            hideSubMaterialPanel();
            updateResultPanel(item, 100, 'Pilihan Manual');

            if (!userCapturedDataUrl) {
                el('hudOverlay').classList.remove('opacity-0');
                el('hudMaterialTag').textContent = item.name;
            }
        }

        function filterMaterialDropdown(keyword) {
            const val = String(keyword || '').toLowerCase().trim();
            const select = el('materialSelectInput');
            if (!select) return;

            let firstMatchId = null;
            let matchCount = 0;

            select.querySelectorAll('optgroup').forEach((og) => {
                let hasVisibleInGroup = false;
                og.querySelectorAll('option').forEach((opt) => {
                    const text = opt.textContent.toLowerCase();
                    if (!val || text.includes(val)) {
                        opt.style.display = '';
                        hasVisibleInGroup = true;
                        matchCount++;
                        if (!firstMatchId) firstMatchId = opt.value;
                    } else {
                        opt.style.display = 'none';
                    }
                });
                og.style.display = hasVisibleInGroup ? '' : 'none';
            });

            if (val.length >= 3 && matchCount === 1 && firstMatchId) {
                select.value = firstMatchId;
                onMaterialSelectChange(firstMatchId);
            }
        }

        function selectOfficialMaterialById(id, evt) {
            const select = el('materialSelectInput');
            if (select) select.value = String(id);
            onMaterialSelectChange(id);

            const clickedBtn = evt && evt.currentTarget ? evt.currentTarget : null;
            if (clickedBtn) {
                clickedBtn.classList.remove('border-gray-200', 'text-gray-700');
                clickedBtn.classList.add('border-[#168A5B]', 'bg-[#EEF9F2]', 'text-[#168A5B]', 'font-bold');
            }
        }

        function adjustWeight(delta) {
            const input = el('weightInput');
            if (!input) return;
            const v = Math.max(0.5, (parseFloat(input.value) || 1) + delta);
            input.value = v.toFixed(1);
            calculateTotalValue();
        }

        function calculateTotalValue() {
            const price = parseFloat((el('formPricePerKg') && el('formPricePerKg').value) || '0') || 0;
            const weight = parseFloat((el('weightInput') && el('weightInput').value) || '0') || 0;
            const total = Math.round(price * weight);
            const totalEl = el('resultTotalValue');
            if (totalEl) {
                totalEl.textContent = total > 0 ? `Rp ${total.toLocaleString('id-ID')}` : 'Rp —';
            }
        }

        function toggleScaleBonus(checkbox) {
            if (checkbox && checkbox.checked) {
                setAdvisoryBanner('info', 'Verifikasi Timbangan Diaktifkan', 'Data pemindaian akan ditandai memiliki verifikasi timbangan saat disimpan (+10 Eco-Points per simpan).');
            }
        }

        function submitScanForm(action) {
            if (isSubmitting) return;
            const matName = el('formMaterialName') ? el('formMaterialName').value : '';
            const matId = el('formMaterialId') ? el('formMaterialId').value : '';
            if (!matName || !matId) {
                setAdvisoryBanner('warning', 'Konfirmasi Material Diperlukan', 'Harap pilih atau konfirmasi material resmi OLARA terlebih dahulu sebelum menyimpan.');
                return;
            }
            isSubmitting = true;
            if (!el('formSubmissionToken').value) {
                refreshSubmissionToken();
            }
            el('formActionType').value = action || 'save';
            el('scanForm').submit();
        }

        function bindLifecycle() {
            window.addEventListener('pagehide', stopCameraStream);
            window.addEventListener('beforeunload', stopCameraStream);
            refreshSubmissionToken();
        }

        return {
            loadAiModels,
            activateCamera,
            showCameraHelpModal,
            closeCameraHelpModal,
            triggerDirectCameraCapture,
            captureAndDetect,
            retakePhoto,
            handleFileUpload,
            onMaterialSelectChange,
            filterMaterialDropdown,
            selectOfficialMaterialById,
            adjustWeight,
            calculateTotalValue,
            toggleScaleBonus,
            submitScanForm,
            stopCameraStream,
            bindLifecycle,
            getDebugState: () => ({
                activeEngineMode,
                modelVersion: (customMetadata && customMetadata.model_version) || aiConfig.active_version,
                tensorCount: (typeof window.tf !== 'undefined' && window.tf.memory) ? window.tf.memory().numTensors : null,
                isInferring,
            }),
        };
    }

    return {
        DEFAULT_THRESHOLDS,
        NON_WASTE_COCO_CLASSES,
        EXCLUDED_CROP_COCO_CLASSES,
        applyTemperatureScaling,
        classifyConfidenceTier,
        resolveCanonicalClassMapping,
        filterCocoBoxes,
        detectNonWasteDominance,
        validateImageFileHeader,
        computeImageQualityMetrics,
        generateSubmissionToken,
        createBrowserController,
    };
});
