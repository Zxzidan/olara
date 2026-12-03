@extends('layouts.public')

@section('title', 'Paket & Harga Keanggotaan — OLARA')

@section('content')
<div class="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 sm:py-14 space-y-12">

    <!-- Header & Interactive Billing Toggle -->
    <section class="text-center max-w-2xl mx-auto space-y-4">
        <span class="inline-block text-xs font-bold uppercase tracking-widest text-[#cb3930] bg-[#FFB7B2]/20 border border-[#FFB7B2]/40 px-3.5 py-1 rounded-full">
            Skema Keanggotaan
        </span>

        <h1 class="font-outfit text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#292524] tracking-tight">
            Pilih Paket
            <span class="relative inline-block keyword-target in-view">
                Sirkular Anda
                <svg class="hand-drawn-underline" viewBox="0 0 220 14" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" aria-hidden="true">
                    <path d="M 3 9 C 45 3, 150 12, 215 5" stroke="#cb3930" stroke-width="3" stroke-linecap="round" class="underline-path" />
                </svg>
            </span>
        </h1>

        <p class="text-stone-600 text-sm sm:text-base leading-relaxed">
            Mulai aksi pilah sampah harian tanpa biaya, atau beralih ke paket Premium untuk penjemputan prioritas dan dampak lingkungan maksimal.
        </p>

        <!-- Monthly / Yearly Switch -->
        <div class="pt-2">
            <div class="inline-flex items-center gap-1.5 bg-white border border-stone-200/80 rounded-full p-1.5 shadow-soft">
                <button
                    type="button"
                    id="pricingBtnMonthly"
                    onclick="setPublicPricingCycle('monthly')"
                    class="px-4 py-1.5 rounded-full text-xs font-bold bg-[#FFB7B2] text-[#292524] transition cursor-pointer"
                >
                    Tagihan Bulanan
                </button>
                <button
                    type="button"
                    id="pricingBtnYearly"
                    onclick="setPublicPricingCycle('yearly')"
                    class="px-4 py-1.5 rounded-full text-xs font-bold text-[#78716C] hover:text-[#292524] transition inline-flex items-center gap-1.5 cursor-pointer"
                >
                    <span>Tagihan Tahunan</span>
                    <span class="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-[#E8EFE8] text-[#168A5B] border border-[#C8D7C8]">
                        Hemat 2 Bulan
                    </span>
                </button>
            </div>
        </div>
    </section>

    <!-- 2 Pricing Cards Side-by-Side -->
    <section class="grid grid-cols-1 md:grid-cols-2 gap-8 max-w-4xl mx-auto items-stretch">

        <!-- 1. Paket Dasar (Free) -->
        <div class="bg-white rounded-3xl p-7 sm:p-8 border border-stone-200/80 shadow-soft flex flex-col justify-between hover:border-stone-300 transition-all">
            <div class="space-y-5">
                <div class="flex items-center justify-between">
                    <span class="text-xs font-bold uppercase tracking-wider text-stone-500 bg-stone-100 px-3 py-1 rounded-full">
                        Paket Dasar
                    </span>
                    <span class="text-xs font-semibold text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200/60">
                        Gratis Selamanya
                    </span>
                </div>

                <div>
                    <h2 class="font-outfit text-2xl sm:text-3xl font-extrabold text-[#292524]">Olara Dasar</h2>
                    <p class="text-xs sm:text-sm text-stone-500 mt-1.5 leading-relaxed">
                        Solusi awal untuk mulai memilah sampah rumah tangga dan menukarkan poin secara praktis.
                    </p>
                </div>

                <div class="flex items-baseline gap-1.5 pt-2">
                    <span class="font-outfit text-4xl sm:text-5xl font-extrabold text-[#292524] tracking-tight tabular-nums">Rp 0</span>
                    <span class="text-xs text-stone-400 font-semibold">/ selamanya</span>
                </div>

                <ul class="space-y-3.5 text-xs sm:text-sm text-stone-600 pt-5 border-t border-stone-100">
                    <li class="flex items-center gap-3">
                        <span class="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>1x Kuota penjemputan</strong> sampah per bulan</span>
                    </li>
                    <li class="flex items-center gap-3">
                        <span class="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>5x Kredit Scan AI</strong> kamera deteksi sampah</span>
                    </li>
                    <li class="flex items-center gap-3">
                        <span class="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span>Laporan analisis dampak lingkungan bulanan</span>
                    </li>
                    <li class="flex items-center gap-3">
                        <span class="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span>Batas dompet hingga <strong>1.000 Eco-Points</strong></span>
                    </li>
                    <li class="flex items-center gap-3">
                        <span class="w-5 h-5 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span>Akses jaringan drop-off bank sampah mitra</span>
                    </li>
                </ul>
            </div>

            <div class="pt-8">
                @auth
                    <a href="{{ route('membership.index') }}" class="olara-btn-secondary w-full py-3.5 rounded-full text-center block font-bold text-xs sm:text-sm">
                        Lihat Status Paket Saya
                    </a>
                @else
                    <a href="{{ route('register') }}" class="olara-btn-secondary w-full py-3.5 rounded-full text-center block font-bold text-xs sm:text-sm">
                        Mulai Gratis Sekarang
                    </a>
                @endauth
            </div>
        </div>

        <!-- 2. Paket Premium -->
        <div class="bg-[#FDFCF8] rounded-3xl p-7 sm:p-8 border-2 border-[#cb3930]/80 shadow-soft-lg flex flex-col justify-between relative hover:border-[#cb3930] transition-all">
            <!-- Highlight Badge -->
            <div class="absolute -top-3.5 right-6 sm:right-8">
                <span class="bg-[#cb3930] text-white text-[11px] font-extrabold uppercase tracking-wider px-3.5 py-1 rounded-full shadow-md flex items-center gap-1.5">
                    <i data-lucide="crown" class="w-3.5 h-3.5"></i> Rekomendasi
                </span>
            </div>

            <div class="space-y-5">
                <div class="flex items-center justify-between">
                    <span class="text-xs font-bold uppercase tracking-wider text-[#a7322b] bg-[#FFE4E1] px-3 py-1 rounded-full">
                        Paket Premium
                    </span>
                    <span class="text-xs font-semibold text-amber-800 bg-amber-50 px-2.5 py-0.5 rounded-full border border-amber-200/60">
                        Fitur Lengkap
                    </span>
                </div>

                <div>
                    <h2 class="font-outfit text-2xl sm:text-3xl font-extrabold text-[#292524]">Olara Premium</h2>
                    <p class="text-xs sm:text-sm text-stone-500 mt-1.5 leading-relaxed">
                        Dukungan komprehensif bagi keluarga dan individu untuk memaksimalkan aksi pilah sampah harian.
                    </p>
                </div>

                <div class="flex items-baseline gap-1.5 pt-2">
                    <span id="pricingPremiumPrice" class="font-outfit text-4xl sm:text-5xl font-extrabold text-[#cb3930] tracking-tight tabular-nums">Rp 39.000</span>
                    <span id="pricingPremiumCycle" class="text-xs text-stone-500 font-semibold">/ bulan</span>
                </div>

                <ul class="space-y-3.5 text-xs sm:text-sm text-[#292524] pt-5 border-t border-stone-200/80">
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>5x Penjemputan gratis</strong> per bulan (Bebas Biaya Dasar)</span>
                    </li>
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>100 Token</strong> scan AI</span>
                    </li>
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>Multiplier 1.2x Poin ekstra</strong> di setiap setoran</span>
                    </li>
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>Prioritas utama</strong> armada kurir jemput (Fast-Track)</span>
                    </li>
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span>Batas dompet diperluas s/d <strong>50.000 Eco-Points</strong></span>
                    </li>
                    <li class="flex items-center gap-3 font-medium">
                        <span class="w-5 h-5 rounded-full bg-[#cb3930] text-white flex items-center justify-center shrink-0 text-xs font-bold">✓</span>
                        <span><strong>10% otomatis dialokasikan</strong> untuk penanaman pohon</span>
                    </li>
                </ul>
            </div>

            <div class="pt-8">
                @auth
                    <a href="{{ route('membership.index') }}" class="olara-btn-accent w-full py-3.5 rounded-full text-center block font-bold text-xs sm:text-sm text-white bg-[#cb3930] hover:bg-[#b03028] shadow-soft">
                        Upgrade ke Paket Premium
                    </a>
                @else
                    <a href="{{ route('register') }}" class="olara-btn-accent w-full py-3.5 rounded-full text-center block font-bold text-xs sm:text-sm text-white bg-[#cb3930] hover:bg-[#b03028] shadow-soft">
                        Pilih Paket Premium
                    </a>
                @endauth
            </div>
        </div>

    </section>

    <!-- Bottom Helpful Link Strip to FAQ & Marketplace -->
    <section class="max-w-4xl mx-auto bg-white border border-stone-200/80 rounded-2xl p-6 sm:p-7 shadow-soft flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="space-y-1 text-center sm:text-left">
            <h3 class="font-outfit text-base font-extrabold text-[#292524]">
                Masih bingung memilih paket atau cara penukaran poin?
            </h3>
            <p class="text-xs text-[#78716C]">
                Baca jawaban lengkap seputar kuota jemput, nilai tukar Eco-Points, dan keanggotaan di halaman FAQ.
            </p>
        </div>
        <div class="flex items-center gap-2.5 shrink-0">
            <a href="{{ route('faq.index') }}" class="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#E8EFE8] hover:bg-[#DDE8DD] text-[#168A5B] border border-[#C8D7C8] text-xs font-bold transition">
                <i data-lucide="help-circle" class="w-4 h-4"></i>
                <span>Lihat FAQ</span>
            </a>
            <a href="{{ route('demo.login') }}" class="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#292524] hover:bg-stone-800 text-white text-xs font-bold transition">
                <span>Coba Demo</span>
                <i data-lucide="arrow-right" class="w-3.5 h-3.5 text-[#FFB7B2]"></i>
            </a>
        </div>
    </section>

</div>
@endsection

@pushOnce('scripts')
<script>
    function setPublicPricingCycle(cycle) {
        const monthlyBtn = document.getElementById('pricingBtnMonthly');
        const yearlyBtn = document.getElementById('pricingBtnYearly');
        const priceEl = document.getElementById('pricingPremiumPrice');
        const cycleEl = document.getElementById('pricingPremiumCycle');

        if (!monthlyBtn || !yearlyBtn || !priceEl || !cycleEl) {
            return;
        }

        if (cycle === 'yearly') {
            yearlyBtn.classList.add('bg-[#FFB7B2]', 'text-[#292524]');
            yearlyBtn.classList.remove('text-[#78716C]');
            monthlyBtn.classList.remove('bg-[#FFB7B2]', 'text-[#292524]');
            monthlyBtn.classList.add('text-[#78716C]');
            priceEl.textContent = 'Rp 390.000';
            cycleEl.textContent = '/ tahun';
        } else {
            monthlyBtn.classList.add('bg-[#FFB7B2]', 'text-[#292524]');
            monthlyBtn.classList.remove('text-[#78716C]');
            yearlyBtn.classList.remove('bg-[#FFB7B2]', 'text-[#292524]');
            yearlyBtn.classList.add('text-[#78716C]');
            priceEl.textContent = 'Rp 39.000';
            cycleEl.textContent = '/ bulan';
        }
    }
</script>
@endPushOnce
