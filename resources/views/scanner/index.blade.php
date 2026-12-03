@extends('layouts.app')

@section('title', 'AI Waste Scanner — Deteksi & Valuasi Sampah')

@section('content')
<div class="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 py-4 sm:py-8 space-y-6 sm:space-y-8">

    <!-- Header & Intro -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
            <div class="flex items-center gap-2">
                <span class="text-xs font-bold uppercase tracking-wider text-[#168A5B] bg-[#DDF4E8] px-2.5 py-1 rounded-full flex items-center gap-1">
                    <i data-lucide="cpu" class="w-3.5 h-3.5"></i> OLARA Vision AI
                </span>
                <span id="modelVersionPill" class="text-[11px] font-mono text-[#0B4F38] bg-[#EEF9F2] border border-[#BFE7D0] px-2 py-0.5 rounded-full">
                    {{ $aiConfig['active_version'] ?? 'olara-waste-v1.0.0-option-a' }}
                </span>
                <span id="modelStatusBadge" class="text-xs text-[#66716B] font-medium flex items-center gap-1">
                    <span class="w-2 h-2 rounded-full bg-yellow-400 animate-pulse"></span> Memuat model AI...
                </span>
            </div>
            <h1 class="text-2xl sm:text-3xl font-extrabold text-[#1B211E] tracking-tight mt-1">
                Kamera AI Pemindai Sampah
            </h1>
            <p class="text-sm text-[#66716B] mt-1">
                Arahkan kamera ke sampah atau unggah foto, klik <strong>Ambil Foto &amp; Deteksi</strong>. AI v1 mengenali 7 famili material utama (kardus, kaca, kertas, plastik, logam, organik, residu) dan membantu konfirmasi ke daftar resmi OLARA.
            </p>
        </div>

        <div class="flex items-center gap-2">
            <span class="text-xs font-bold text-[#0B4F38] bg-[#EEF9F2] border border-[#BFE7D0] px-3 py-1.5 rounded-xl flex items-center gap-1.5">
                <i data-lucide="award" class="w-4 h-4 text-[#168A5B]"></i> Simpan Scan: +10 Poin
            </span>
        </div>
    </div>

    <!-- Model Loading Progress Bar -->
    <div id="modelLoadingBar" class="bg-white border border-[#DDE3DF] rounded-2xl p-4 shadow-sm transition-all duration-300">
        <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-bold text-[#1B211E] flex items-center gap-2">
                <i data-lucide="brain" class="w-4 h-4 text-[#168A5B]"></i>
                <span id="loadingTitle">Memuat Model Vision Neural Network...</span>
            </span>
            <span id="loadingPercent" class="text-xs font-mono text-[#168A5B]">0%</span>
        </div>
        <div class="w-full h-2 bg-gray-100 rounded-full overflow-hidden">
            <div id="loadingProgressBar" class="h-full bg-gradient-to-r from-[#168A5B] to-emerald-400 rounded-full transition-all duration-300" style="width: 0%"></div>
        </div>
        <p id="loadingDesc" class="text-[11px] text-[#66716B] mt-1.5">Model AI berjalan langsung di browser Anda secara offline-first dan privat.</p>
    </div>

    <!-- Main Scanner Workspace (2-Column Split View) -->
    <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

        <!-- Left 7 Cols: Camera Viewfinder with AI Overlay -->
        <div class="lg:col-span-7 space-y-4">
            <div class="bg-black rounded-3xl overflow-hidden border border-gray-800 shadow-xl relative aspect-[4/3] flex items-center justify-center select-none" id="viewfinderContainer">

                <!-- Live Camera Feed -->
                <video id="cameraFeed" class="w-full h-full object-cover" autoplay playsinline muted></video>

                <!-- Captured / Uploaded Image Preview (Full fidelity, NEVER overwritten by preset stock images) -->
                <img id="scannerPreviewImg" src="" alt="Captured Waste" class="w-full h-full object-cover absolute inset-0 hidden z-10" />

                <!-- Canvas overlay for bounding boxes & HUD target markers -->
                <canvas id="detectionCanvas" class="absolute inset-0 w-full h-full pointer-events-none z-20"></canvas>

                <!-- Camera Off placeholder -->
                <div id="cameraOffScreen" class="absolute inset-0 flex flex-col items-center justify-center gap-4 text-center p-6 z-0 bg-neutral-900">
                    <div class="w-16 h-16 rounded-full bg-white/10 flex items-center justify-center border border-white/20">
                        <i data-lucide="camera" class="w-8 h-8 text-white/70"></i>
                    </div>
                    <div>
                        <p class="text-white font-semibold text-base">Kamera Belum Aktif</p>
                        <p class="text-white/60 text-xs mt-1">Klik <strong>Aktifkan Kamera</strong> atau pilih file foto sampah Anda.</p>
                    </div>
                </div>

                <!-- HUD Overlay Frame -->
                <div id="hudOverlay" class="absolute inset-4 sm:inset-8 border-2 border-emerald-500/60 rounded-2xl pointer-events-none flex flex-col justify-between p-2.5 sm:p-3.5 shadow-[0_0_25px_rgba(16,185,129,0.25)] opacity-0 transition-opacity duration-300 z-30">
                    <div class="flex items-center justify-between text-xs font-mono text-emerald-400">
                        <span class="bg-black/75 px-2.5 py-1 rounded-lg backdrop-blur-md flex items-center gap-1.5 border border-emerald-500/30">
                            <span id="trackingDot" class="w-2 h-2 rounded-full bg-emerald-400 animate-ping"></span>
                            <span id="hudStatusText">AI AKTIF</span>
                        </span>
                        <span id="hudConfidence" class="bg-black/75 px-2.5 py-1 rounded-lg backdrop-blur-md border border-emerald-500/30">CONF: —</span>
                    </div>

                    <div class="w-full flex items-center justify-center pointer-events-none">
                        <div id="scanLine" class="w-full h-0.5 bg-gradient-to-r from-transparent via-emerald-400 to-transparent opacity-70 animate-pulse"></div>
                    </div>

                    <div class="flex items-center justify-between text-[11px] font-mono text-emerald-400">
                        <span id="hudMaterialTag" class="bg-black/80 px-2 sm:px-3 py-1 sm:py-1.5 rounded-lg backdrop-blur-md font-bold text-white border border-emerald-500/30 max-w-[150px] sm:max-w-[200px] truncate">
                            Arahkan ke sampah...
                        </span>
                        <span id="hudContamination" class="bg-black/75 px-2.5 py-1 rounded-lg backdrop-blur-md text-emerald-300 border border-emerald-500/30">
                            MENUNGGU
                        </span>
                    </div>
                </div>

                <!-- Camera Action Controls Toolbar -->
                <div class="absolute bottom-3 sm:bottom-4 inset-x-0 flex items-center justify-center gap-2 sm:gap-3 z-40 px-2 sm:px-4 flex-wrap">
                    <button type="button" id="activateCameraBtn" onclick="activateCamera()" class="bg-white/20 hover:bg-white/30 backdrop-blur-md text-white px-4 sm:px-5 py-2 sm:py-2.5 rounded-full border border-white/30 transition shadow-lg text-xs sm:text-sm font-semibold flex items-center gap-2 hover:scale-105 active:scale-95">
                        <i data-lucide="camera" class="w-4 h-4"></i> Aktifkan Kamera
                    </button>

                    <button type="button" id="captureBtn" onclick="captureAndDetect()" class="hidden bg-[#168A5B] hover:bg-[#0F6B47] text-white px-4 sm:px-6 py-2 sm:py-3 rounded-full font-bold text-xs sm:text-sm shadow-xl flex items-center gap-2 border border-emerald-400/50 transition hover:scale-105 active:scale-95">
                        <i data-lucide="scan-line" class="w-4 sm:w-5 h-4 sm:h-5"></i> Ambil Foto &amp; Deteksi
                    </button>

                    <button type="button" id="retakeBtn" onclick="retakePhoto()" class="hidden bg-white/25 hover:bg-white/35 backdrop-blur-md text-white px-4 sm:px-5 py-2 sm:py-2.5 rounded-full border border-white/30 transition shadow-lg text-xs sm:text-sm font-semibold flex items-center gap-2 hover:scale-105 active:scale-95">
                        <i data-lucide="rotate-ccw" class="w-4 h-4"></i> Foto Ulang
                    </button>

                    <label for="cameraFileInput" class="cursor-pointer bg-white/20 hover:bg-white/30 backdrop-blur-md text-white p-2.5 sm:p-3 rounded-full border border-white/30 transition shadow-lg hover:scale-105 active:scale-95 flex items-center justify-center" title="Unggah Foto dari Galeri">
                        <i data-lucide="upload-cloud" class="w-4 sm:w-5 h-4 sm:h-5"></i>
                        <input type="file" id="cameraFileInput" accept="image/jpeg,image/png,image/webp" capture="environment" class="hidden" onchange="handleFileUpload(event)" />
                    </label>
                </div>
            </div>

            <!-- Detected Candidates Bar -->
            <div id="detectedObjectsList" class="hidden bg-white border border-[#DDE3DF] rounded-2xl p-4 shadow-sm">
                <div class="flex items-center justify-between mb-2.5">
                    <span class="text-xs font-bold text-[#1B211E] flex items-center gap-1.5">
                        <i data-lucide="sparkles" class="w-3.5 h-3.5 text-[#168A5B]"></i> Kandidat Objek Terdeteksi AI:
                    </span>
                    <span id="detectedCount" class="text-[11px] text-[#66716B] bg-gray-100 px-2.5 py-0.5 rounded-full font-mono font-medium">0 objek</span>
                </div>
                <div id="detectedObjectsGrid" class="flex flex-wrap gap-2"></div>
                <p class="text-[11px] text-[#66716B] mt-2">Klik salah satu kandidat di atas untuk mengonfirmasi hasil jika diperlukan.</p>
            </div>

            <!-- Quick Correction / Preset Chips ("Bukan sampah ini? Pilih langsung:") -->
            <div class="bg-white border border-[#DDE3DF] rounded-2xl p-4 shadow-sm space-y-2.5">
                <div class="flex items-center justify-between">
                    <span class="text-xs font-bold text-[#1B211E] flex items-center gap-1.5">
                        <i data-lucide="check-check" class="w-3.5 h-3.5 text-[#168A5B]"></i> Koreksi / Pilih Jenis Sampah:
                    </span>
                    <span class="text-[11px] text-[#66716B]">1-Klik memperbarui estimasi harga</span>
                </div>
                <div class="flex flex-wrap gap-1.5" id="quickCategoryChips">
                    <button type="button" onclick="selectOfficialMaterialById(1, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Kardus (Rp 1.000)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(13, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Pet Bening (Rp 3.000)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(7, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Kaleng (Rp 1.800)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(5, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Besi (Rp 2.500)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(8, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Alma Panci (Rp 8.000)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(17, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Aqua Gelas (Rp 3.400)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(22, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Jelantah (Rp 3.400)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(32, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Tabung Gas (Rp 150rb)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(42, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Koran (Rp 1.800)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(24, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Beling / Kaca (Rp 150)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(2, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Duplek (Rp 400)
                    </button>
                    <button type="button" onclick="selectOfficialMaterialById(41, event)" class="quick-chip text-xs px-3 py-1.5 rounded-xl border border-gray-200 hover:border-[#168A5B] hover:bg-[#EEF9F2] text-gray-700 transition font-medium flex items-center gap-1.5">
                        Kabel (Rp 500)
                    </button>
                </div>
                <p class="text-[11px] text-[#66716B] pt-1">
                    Cakupan AI v1: 7 famili utama (3 pemetaan langsung + 13 konfirmasi sub-material). Seluruh 54 jenis resmi OLARA tetap dapat dipilih langsung di atas.
                </p>
            </div>
        </div>

        <!-- Right 5 Cols: AI Diagnostic Results & Action Form -->
        <div class="lg:col-span-5 space-y-6">
            <div class="bg-white border border-[#DDE3DF] rounded-3xl p-6 shadow-sm space-y-6">
                
                <!-- Result Header -->
                <div class="flex items-start justify-between border-b border-gray-100 pb-4">
                    <div class="pr-2">
                        <span class="text-[10px] font-bold uppercase tracking-wider text-[#168A5B] bg-[#DDF4E8] px-2 py-0.5 rounded">
                            Hasil Identifikasi AI
                        </span>
                        <h3 id="resultMaterialTitle" class="text-lg font-extrabold text-[#1B211E] mt-1">
                            Menunggu deteksi...
                        </h3>
                        <p id="resultCategoryText" class="text-xs text-[#66716B]">Arahkan kamera ke sampah, atau pilih langsung dari daftar di bawah.</p>
                    </div>
                    <div class="text-right shrink-0">
                        <span id="resultConfidenceBadge" class="inline-flex items-center gap-1 font-bold text-xs text-gray-400 bg-gray-100 px-2.5 py-1 rounded-full border border-gray-200">
                            <i data-lucide="clock" class="w-3.5 h-3.5"></i> Belum dideteksi
                        </span>
                    </div>
                </div>

                <!-- Confidence / OOD / Fallback / Image Quality Advisory -->
                <div id="aiAdvisoryBanner" class="hidden rounded-2xl p-3.5 text-xs border"></div>

                <!-- Hierarchical Sub-Material Confirmation Panel -->
                <div id="subMaterialConfirmPanel" class="hidden p-4 rounded-2xl bg-amber-50/70 border border-amber-200 space-y-2.5">
                    <div>
                        <p id="subMaterialConfirmTitle" class="text-xs font-bold text-amber-950">Konfirmasi Sub-Material</p>
                        <p id="subMaterialConfirmDesc" class="text-[11px] text-amber-900 mt-0.5"></p>
                    </div>
                    <div id="subMaterialConfirmGrid" class="grid grid-cols-1 sm:grid-cols-2 gap-2"></div>
                </div>

                <!-- Cleanliness & Contamination Gauge Bar -->
                <div class="space-y-2">
                    <div class="flex items-center justify-between text-xs">
                        <span class="font-bold text-[#1B211E]">Tingkat Kontaminasi &amp; Kebersihan:</span>
                        <span id="resultContaminationText" class="font-extrabold text-[#168A5B]">&mdash;</span>
                    </div>
                    <div class="w-full h-3 bg-gray-100 rounded-full overflow-hidden p-0.5">
                        <div id="contaminationBar" class="h-full bg-gradient-to-r from-emerald-500 to-emerald-400 rounded-full transition-all duration-500" style="width: 0%"></div>
                    </div>
                    <p id="resultRecommendation" class="text-xs text-[#66716B] leading-relaxed bg-[#F7F8F6] p-3 rounded-xl border border-gray-100">
                        Foto sampah terlebih dahulu untuk mendapatkan rekomendasi pemilahan dari AI atau pilih jenis barang secara manual.
                    </p>
                </div>

                <!-- Live Market Valuation & Weight Form -->
                <form id="scanForm" action="{{ route('scanner.save') }}" method="POST" class="space-y-4">
                    @csrf
                    <!-- Hidden AI Fields -->
                    <input type="hidden" name="material_id" id="formMaterialId" value="" />
                    <input type="hidden" name="submission_token" id="formSubmissionToken" value="" />
                    <input type="hidden" name="material_name" id="formMaterialName" value="" />
                    <input type="hidden" name="category" id="formCategory" value="" />
                    <input type="hidden" name="confidence_rate" id="formConfidence" value="0" />
                    <input type="hidden" name="contamination_rate" id="formContamination" value="0" />
                    <input type="hidden" name="estimated_price_per_kg" id="formPricePerKg" value="0" />
                    <input type="hidden" name="recommendation" id="formRecommendation" value="" />
                    <input type="hidden" name="action_type" id="formActionType" value="save" />

                    <!-- User Material Selection & Search Box (Fitur Masukkan Jenis Barang) -->
                    <div class="p-4 rounded-2xl bg-[#EEF9F2] border border-[#BFE7D0] space-y-2.5">
                        <div class="flex items-center justify-between">
                            <label for="materialSearchInput" class="text-xs font-bold text-[#0B4F38] flex items-center gap-1.5">
                                <i data-lucide="tag" class="w-4 h-4 text-[#168A5B]"></i> Masukkan / Pilih Jenis Barang:
                            </label>
                            <span class="text-[10px] font-bold text-[#168A5B] bg-white px-2 py-0.5 rounded border border-[#BFE7D0]">
                                50+ Jenis Resmi
                            </span>
                        </div>

                        <!-- Live Search Input -->
                        <div class="relative">
                            <input type="text" id="materialSearchInput" placeholder="Cari nama barang (Kardus, Pet, Besi, Kaleng, Aqua, Jelantah...)" oninput="filterMaterialDropdown(this.value)" class="w-full text-xs py-2.5 pl-8 pr-3 bg-white border border-[#BFE7D0] rounded-xl focus:ring-2 focus:ring-[#168A5B] focus:outline-none placeholder-gray-400 font-medium text-[#1B211E]" />
                            <i data-lucide="search" class="w-3.5 h-3.5 text-gray-400 absolute left-2.5 top-3"></i>
                        </div>

                        <!-- Grouped Select Dropdown -->
                        <select id="materialSelectInput" onchange="onMaterialSelectChange(this.value)" class="w-full text-xs font-bold text-[#1B211E] py-2.5 px-3 bg-white border border-[#BFE7D0] rounded-xl focus:ring-2 focus:ring-[#168A5B] focus:outline-none">
                            <option value="">-- Pilih Jenis Barang (Harga Resmi OLARA) --</option>
                            @php
                                $groupedMaterials = collect($wasteMaterials)->groupBy('category');
                            @endphp
                            @foreach($groupedMaterials as $cat => $items)
                                <optgroup label="── Kategori: {{ $cat }} ──">
                                    @foreach($items as $item)
                                        <option value="{{ $item['id'] }}">
                                            {{ $item['name'] }} — Rp {{ number_format($item['price_per_kg'], 0, ',', '.') }}/{{ $item['unit'] ?? 'kg' }}
                                        </option>
                                    @endforeach
                                </optgroup>
                            @endforeach
                        </select>
                        <p class="text-[10px] text-[#66716B]">
                            *Pilih dari daftar atau ketik di atas untuk mencari jenis barang secara instan.
                        </p>
                    </div>

                    <!-- Valuation Metric Card -->
                    <div class="p-4 rounded-2xl bg-[#EEF9F2] border border-[#BFE7D0] flex items-center justify-between">
                        <div>
                            <span class="text-xs text-[#66716B] font-medium">Estimasi Harga Pasar:</span>
                            <p id="resultPricePerKg" class="text-lg font-extrabold text-[#0B4F38] tabular-nums">
                                Rp &mdash; <span class="text-xs font-semibold text-[#168A5B]">/ kg</span>
                            </p>
                        </div>
                        <div class="text-right">
                            <span class="text-xs text-[#66716B] font-medium">Estimasi Total Nilai:</span>
                            <p id="resultTotalValue" class="text-xl font-extrabold text-[#168A5B] tabular-nums">
                                Rp &mdash;
                            </p>
                        </div>
                    </div>

                    <!-- Weight Input Stepper -->
                    <div>
                        <label for="weightInput" class="block text-xs font-bold text-[#1B211E] mb-1.5">
                            Estimasi Berat Sampah Anda (kg):
                        </label>
                        <div class="flex items-center gap-2">
                            <button type="button" onclick="adjustWeight(-1)" class="w-10 h-10 rounded-xl border border-[#DDE3DF] bg-white font-bold text-gray-700 hover:bg-gray-100 flex items-center justify-center transition">
                                -
                            </button>
                            <input type="number" step="0.5" min="0.5" name="weight_kg" id="weightInput" value="5.0" oninput="calculateTotalValue()" class="flex-1 text-center py-2.5 rounded-xl border border-[#DDE3DF] text-base font-bold text-[#1B211E] focus:ring-2 focus:ring-[#168A5B] focus:outline-none tabular-nums" />
                            <button type="button" onclick="adjustWeight(1)" class="w-10 h-10 rounded-xl border border-[#DDE3DF] bg-white font-bold text-gray-700 hover:bg-gray-100 flex items-center justify-center transition">
                                +
                            </button>
                        </div>
                    </div>

                    <!-- Scale Verification Checkbox -->
                    <div class="p-3 rounded-xl border border-[#DDE3DF] bg-[#F7F8F6] space-y-2">
                        <label class="flex items-center gap-2 cursor-pointer">
                            <input type="checkbox" name="has_scale_photo" id="scalePhotoCheck" value="1" class="w-4 h-4 text-[#168A5B] rounded border-gray-300 focus:ring-[#168A5B]" onchange="toggleScaleBonus(this)" />
                            <span class="text-xs font-bold text-[#1B211E]">Sertakan Verifikasi Timbangan Digital (Ditandai di Riwayat)</span>
                        </label>
                        <p class="text-[11px] text-[#66716B] pl-6">
                            Menandai hasil analisis sebagai terverifikasi timbangan (menyimpan scan memberikan +10 Eco-Points).
                        </p>
                    </div>

                    <!-- Action Buttons (disabled until detection completes) -->
                    <div id="actionButtons" class="space-y-2 pt-2 opacity-40 pointer-events-none transition-opacity duration-300">
                        <button type="button" onclick="submitScanForm('pickup')" class="w-full py-3 px-4 rounded-xl bg-[#168A5B] hover:bg-[#0F6B47] text-white text-sm font-bold shadow-sm transition flex items-center justify-center gap-2 hover:scale-[1.01] active:scale-[0.99]">
                            <i data-lucide="truck" class="w-4 h-4"></i> Lanjut Jadwalkan Penjemputan (Pickup)
                        </button>

                        <div class="grid grid-cols-2 gap-2">
                            <button type="button" onclick="submitScanForm('dropoff')" class="py-2.5 px-3 rounded-xl border border-[#BFE7D0] bg-[#EEF9F2] hover:bg-[#DDF4E8] text-[#0B4F38] text-xs font-bold transition flex items-center justify-center gap-1.5">
                                <i data-lucide="map-pin" class="w-3.5 h-3.5 text-[#168A5B]"></i> Setor ke Mitra
                            </button>
                            <button type="button" onclick="submitScanForm('save')" class="py-2.5 px-3 rounded-xl border border-[#BFE7D0] bg-[#EEF9F2] hover:bg-[#DDF4E8] text-[#0B4F38] text-xs font-bold transition flex items-center justify-center gap-1.5 shadow-sm">
                                <i data-lucide="bookmark-plus" class="w-3.5 h-3.5 text-[#168A5B]"></i> Simpan Hasil (+10 Pts)
                            </button>
                        </div>
                    </div>

                    <!-- Human Disclaimer -->
                    <p class="text-[10px] text-gray-400 text-center italic mt-2">
                        *Hasil analisis AI merupakan estimasi otomatis dan dapat disesuaikan kembali berdasarkan penimbangan aktual oleh kurir atau bank sampah mitra.
                    </p>
                </form>

            </div>
        </div>

    </div>

    <!-- Camera Insecure Context Helper Modal -->
    <div id="cameraHelpModal" class="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 hidden">
        <div class="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl border border-gray-100 space-y-4">
            <div class="flex items-center justify-between border-b border-gray-100 pb-3">
                <div class="flex items-center gap-2.5">
                    <div class="w-10 h-10 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center text-amber-600">
                        <i data-lucide="video-off" class="w-5 h-5"></i>
                    </div>
                    <div>
                        <h3 class="font-extrabold text-[#1B211E] text-base">Izin Kamera di HTTP Non-Secure</h3>
                        <p class="text-xs text-[#66716B]">Browser membatasi webcam di domain HTTP</p>
                    </div>
                </div>
                <button type="button" onclick="closeCameraHelpModal()" class="text-gray-400 hover:text-gray-600 text-xl font-bold leading-none p-1">
                    &times;
                </button>
            </div>

            <p class="text-xs text-[#66716B] leading-relaxed">
                Karena halaman dibuka lewat <strong>http://olara.test</strong> (HTTP), browser Chrome / Edge memblokir akses <em>live streaming webcam</em> demi privasi. Silakan pilih solusi di bawah:
            </p>

            <div class="space-y-2.5">
                <div class="p-3.5 rounded-2xl bg-[#EEF9F2] border border-[#BFE7D0] flex items-center justify-between gap-3">
                    <div class="text-xs">
                        <span class="font-bold text-[#0B4F38] block">Cara 1: Ambil Foto Langsung (Rekomendasi)</span>
                        <span class="text-[#66716B]">Membuka kamera perangkat langsung untuk mengambil foto sampah.</span>
                    </div>
                    <button type="button" onclick="triggerDirectCameraCapture()" class="px-4 py-2 bg-[#168A5B] hover:bg-[#0F6B47] text-white text-xs font-bold rounded-xl shadow-sm transition whitespace-nowrap">
                        Ambil Foto
                    </button>
                </div>

                <div class="p-3.5 rounded-2xl bg-gray-50 border border-gray-200 text-xs text-[#1B211E] space-y-1">
                    <span class="font-bold block text-gray-800">Cara 2: Live Streaming via Localhost</span>
                    <p class="text-[#66716B] text-[11px] leading-relaxed">
                        Chrome mengizinkan live webcam di localhost tanpa HTTPS. Jalankan <code>php artisan serve</code> lalu buka:
                        <a href="http://localhost:8000/scan" class="text-[#168A5B] font-bold underline block mt-0.5">http://localhost:8000/scan</a>
                    </p>
                </div>

                <div class="p-3 rounded-2xl bg-amber-50/70 border border-amber-200 text-[11px] text-amber-900 space-y-1">
                    <span class="font-bold block">Cara 3: Buka Kunci Chrome Flags</span>
                    <p class="text-amber-800">
                        Buka <code>chrome://flags/#unsafely-treat-insecure-origin-as-secure</code>, masukkan <code>http://olara.test</code>, pilih <strong>Enabled</strong>, lalu Relaunch.
                    </p>
                </div>
            </div>

            <div class="pt-2 flex justify-end">
                <button type="button" onclick="closeCameraHelpModal()" class="px-4 py-2 rounded-xl text-xs font-semibold text-gray-600 hover:bg-gray-100 transition">
                    Tutup
                </button>
            </div>
        </div>
    </div>

</div>

<!-- AI Libraries (TensorFlow.js + Legacy MobileNet Fallback + COCO-SSD) -->
<script src="https://cdn.jsdelivr.net/npm/@tensorflow/tfjs@4.22.0/dist/tf.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@tensorflow-models/mobilenet@2.1.1/dist/mobilenet.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/@tensorflow-models/coco-ssd@2.2.3/dist/coco-ssd.min.js"></script>
<script src="{{ asset('js/olara-scanner.js') }}"></script>

<script>
const OFFICIAL_WASTE_MATERIALS = @json($wasteMaterials);
const OLARA_AI_CONFIG = @json($aiConfig ?? []);

const scannerApp = window.OlaraScanner.createBrowserController({
    officialMaterials: OFFICIAL_WASTE_MATERIALS,
    aiConfig: OLARA_AI_CONFIG,
});

function activateCamera() { return scannerApp.activateCamera(); }
function showCameraHelpModal() { return scannerApp.showCameraHelpModal(); }
function closeCameraHelpModal() { return scannerApp.closeCameraHelpModal(); }
function triggerDirectCameraCapture() { return scannerApp.triggerDirectCameraCapture(); }
function captureAndDetect() { return scannerApp.captureAndDetect(); }
function retakePhoto() { return scannerApp.retakePhoto(); }
function handleFileUpload(event) { return scannerApp.handleFileUpload(event); }
function onMaterialSelectChange(id) { return scannerApp.onMaterialSelectChange(id); }
function filterMaterialDropdown(val) { return scannerApp.filterMaterialDropdown(val); }
function selectOfficialMaterialById(id, evt) { return scannerApp.selectOfficialMaterialById(id, evt); }
function adjustWeight(delta) { return scannerApp.adjustWeight(delta); }
function calculateTotalValue() { return scannerApp.calculateTotalValue(); }
function toggleScaleBonus(checkbox) { return scannerApp.toggleScaleBonus(checkbox); }
function submitScanForm(action) { return scannerApp.submitScanForm(action); }

window.olaraScannerApp = scannerApp;

document.addEventListener('DOMContentLoaded', () => {
    if (window.lucide) {
        window.lucide.createIcons();
    }
    scannerApp.bindLifecycle();
    scannerApp.loadAiModels();
});
</script>
@endsection
