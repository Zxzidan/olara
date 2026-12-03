@extends('layouts.public')

@section('title', 'Pertanyaan Umum (FAQ) — OLARA')

@section('content')
@php
    $faqCategories = [
        'all' => 'Semua Topik',
        'jemput' => 'Penjemputan & Eco-Points',
        'aplikasi' => 'AI Scanner & Membership',
        'marketplace' => 'Marketplace B2B',
    ];

    $faqs = [
        [
            'category' => 'jemput',
            'tag' => 'Penjemputan',
            'question' => 'Bagaimana cara kerja penjemputan sampah?',
            'answer' => 'Pilih material, atur jadwal, dan masukkan alamat. Kurir armada kami datang menimbang di lokasi dengan timbangan digital transparan.',
        ],
        [
            'category' => 'jemput',
            'tag' => 'Eco-Points',
            'question' => 'Berapa nilai 1 Eco-Point jika dicairkan?',
            'answer' => '10 Eco-Points = Rp 1.000. 500 Poin bisa ditukar langsung jadi saldo GoPay Rp 50.000 atau e-wallet mitra lainnya di menu Rewards.',
        ],
        [
            'category' => 'aplikasi',
            'tag' => 'AI Scanner',
            'question' => 'Apakah kamera AI bisa mendeteksi botol kotor?',
            'answer' => 'Bisa. Bilas wadah dan lepas tutupnya agar kontaminasi rendah untuk mendapatkan estimasi nilai jual maksimal dari sistem.',
        ],
        [
            'category' => 'marketplace',
            'tag' => 'Marketplace B2B',
            'question' => 'Berapa minimal order di Marketplace B2B?',
            'answer' => 'Minimal order mulai 25 kg tergantung jenis material, didukung armada kargo resmi (JTR), pembayaran Midtrans, serta pelacakan resi real-time.',
        ],
        [
            'category' => 'jemput',
            'tag' => 'Drop-Off Mitra',
            'question' => 'Bisakah saya mengantar langsung ke Bank Sampah mitra?',
            'answer' => 'Ya. Anda dapat membuka halaman Peta Mitra (Drop-off) setelah masuk akun untuk menemukan titik Bank Sampah resmi terdekat dan jam operasionalnya.',
        ],
        [
            'category' => 'aplikasi',
            'tag' => 'Membership',
            'question' => 'Apa keuntungan beralih ke paket Olara Premium?',
            'answer' => 'Anggota Premium memperoleh 5x penjemputan gratis bebas biaya dasar per bulan, 100 Token Scan AI, multiplier 1.2x poin ekstra per setoran, dan prioritas armada Fast-Track.',
        ],
        [
            'category' => 'marketplace',
            'tag' => 'Kualitas Material',
            'question' => 'Apakah bahan baku daur ulang di Marketplace sudah teruji mutunya?',
            'answer' => 'Setiap batch bahan baku dilengkapi informasi grade, kadar kemurnian, kapasitas stok terverifikasi, serta estimasi penghematan karbon (kg CO₂e) per kilogram.',
        ],
        [
            'category' => 'aplikasi',
            'tag' => 'Akun Demo',
            'question' => 'Bisakah mencoba seluruh fitur OLARA tanpa mendaftar terlebih dahulu?',
            'answer' => 'Tentu. Anda dapat mencoba langsung alur dashboard, AI scanner, penjemputan, dan checkout Marketplace melalui tombol Masuk Akun Demo.',
        ],
    ];
@endphp

<div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 sm:py-14 space-y-8">

    <!-- Header Section -->
    <section class="text-center max-w-2xl mx-auto space-y-3">
        <span class="inline-block text-xs font-bold uppercase tracking-widest text-[#78716C] bg-[#FFB7B2]/20 border border-[#FFB7B2]/40 px-3.5 py-1 rounded-full">
            Pertanyaan Umum
        </span>
        <h1 class="font-outfit text-3xl sm:text-4xl lg:text-5xl font-extrabold text-[#292524] tracking-tight">
            <span class="relative inline-block keyword-target in-view">
                Tanya Jawab Populer
                <svg class="hand-drawn-underline" viewBox="0 0 210 14" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none" aria-hidden="true">
                    <path d="M 3 9 C 45 3, 140 12, 205 5" stroke="#cb3930" stroke-width="3" stroke-linecap="round" class="underline-path" />
                </svg>
            </span>
        </h1>
        <p class="text-sm text-[#78716C] leading-relaxed pt-1">
            Temukan panduan lengkap seputar penjemputan sampah, penukaran Eco-Points, kamera AI, hingga pemesanan material B2B.
        </p>
    </section>

    <!-- Category Filter Pills -->
    <div class="flex flex-wrap items-center justify-center gap-2" id="faqFilterButtons">
        @foreach($faqCategories as $key => $label)
            <button
                type="button"
                data-faq-filter="{{ $key }}"
                onclick="filterFaqCategory('{{ $key }}', this)"
                class="faq-filter-btn px-4 py-2 rounded-full text-xs font-bold border transition cursor-pointer {{ $key === 'all' ? 'bg-[#FFB7B2] border-[#FFB7B2] text-[#292524]' : 'bg-white border-stone-200 text-[#78716C] hover:border-stone-300 hover:text-[#292524]' }}"
            >
                {{ $label }}
            </button>
        @endforeach
    </div>

    <!-- Interactive FAQ Accordion List -->
    <section class="max-w-3xl mx-auto space-y-3" id="faq-accordion">
        @foreach($faqs as $index => $faq)
            <div class="faq-item bg-white rounded-2xl border border-stone-200/80 overflow-hidden shadow-soft transition-all" data-category="{{ $faq['category'] }}">
                <button
                    type="button"
                    onclick="toggleFaq(this)"
                    class="w-full text-left p-5 flex justify-between items-center gap-4 text-stone-800 font-semibold text-sm sm:text-base hover:text-[#cb3930] transition-colors cursor-pointer"
                >
                    <div class="space-y-1">
                        <span class="inline-block text-[10px] font-bold uppercase tracking-wider text-[#168A5B] bg-[#E8EFE8] px-2.5 py-0.5 rounded-full">
                            {{ $faq['tag'] }}
                        </span>
                        <span class="block">{{ $faq['question'] }}</span>
                    </div>
                    <i data-lucide="plus" class="faq-icon w-4 h-4 text-stone-400 transition-transform duration-500 ease-in-out shrink-0"></i>
                </button>
                <div class="faq-content max-h-0 overflow-hidden transition-all duration-500 ease-in-out px-5">
                    <p class="text-xs sm:text-sm text-[#78716C] pb-5 leading-relaxed">
                        {{ $faq['answer'] }}
                    </p>
                </div>
            </div>
        @endforeach
    </section>

    <!-- Bottom CTA Card -->
    <section class="max-w-3xl mx-auto bg-gradient-to-r from-[#E8EFE8] via-[#FAF8F2] to-[#FFE4E1] border border-[#C8D7C8]/80 rounded-3xl p-6 sm:p-8 shadow-soft flex flex-col sm:flex-row items-center justify-between gap-4">
        <div class="space-y-1 text-center sm:text-left">
            <h2 class="font-outfit text-lg font-extrabold text-[#292524]">Siap mulai aksi sirkular bersama OLARA?</h2>
            <p class="text-xs text-[#57534E]">Bandingkan paket keanggotaan atau langsung jelajahi katalog bahan baku daur ulang.</p>
        </div>
        <div class="flex flex-wrap items-center justify-center gap-2.5 shrink-0">
            <a href="{{ route('pricing.index') }}" class="px-5 py-2.5 rounded-full bg-white hover:bg-stone-50 text-[#292524] border border-stone-200 text-xs font-bold shadow-xs transition">
                Lihat Paket &amp; Harga
            </a>
            <a href="{{ route('marketplace.index') }}" class="px-5 py-2.5 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-xs font-bold shadow-xs transition inline-flex items-center gap-1.5">
                <span>Buka Marketplace</span>
                <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
            </a>
        </div>
    </section>

</div>
@endsection

@pushOnce('scripts')
<script>
    function toggleFaq(btn) {
        const item = btn.closest('.faq-item');
        const content = item.querySelector('.faq-content');
        const icon = btn.querySelector('.faq-icon');
        const isOpen = content.style.maxHeight && content.style.maxHeight !== '0px';

        document.querySelectorAll('.faq-item').forEach(other => {
            const otherContent = other.querySelector('.faq-content');
            const otherIcon = other.querySelector('.faq-icon');
            if (otherContent) otherContent.style.maxHeight = '0px';
            if (otherIcon) otherIcon.style.transform = 'rotate(0deg)';
        });

        if (!isOpen) {
            content.style.maxHeight = content.scrollHeight + 'px';
            if (icon) icon.style.transform = 'rotate(45deg)';
        } else {
            content.style.maxHeight = '0px';
            if (icon) icon.style.transform = 'rotate(0deg)';
        }
    }

    function filterFaqCategory(category, activeBtn) {
        document.querySelectorAll('.faq-filter-btn').forEach(btn => {
            btn.classList.remove('bg-[#FFB7B2]', 'border-[#FFB7B2]', 'text-[#292524]');
            btn.classList.add('bg-white', 'border-stone-200', 'text-[#78716C]');
        });

        if (activeBtn) {
            activeBtn.classList.add('bg-[#FFB7B2]', 'border-[#FFB7B2]', 'text-[#292524]');
            activeBtn.classList.remove('bg-white', 'border-stone-200', 'text-[#78716C]');
        }

        document.querySelectorAll('#faq-accordion .faq-item').forEach(item => {
            const matches = category === 'all' || item.getAttribute('data-category') === category;
            item.classList.toggle('hidden', !matches);
        });
    }
</script>
@endPushOnce
