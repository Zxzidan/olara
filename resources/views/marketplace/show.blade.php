@extends('layouts.public')

@section('title', $product->name . ' — OLARA Marketplace')

@section('content')
@php
    $visual = $categoryVisuals[$product->category] ?? $categoryVisuals['Plastik'];
    $categoryLabel = $categoryOptions[$product->category] ?? $product->category;
    $sampleReviews = [
        [
            'buyer' => 'PT Sinar Kemasan Nusantara',
            'rating' => 5,
            'date' => '2 hari lalu',
            'comment' => 'Kadar kelembapan sesuai spesifikasi lab, pengiriman JTR tiba tepat waktu di gudang Cikarang.',
        ],
        [
            'buyer' => 'CV Karya Hijau Mandiri',
            'rating' => 5,
            'date' => '1 minggu lalu',
            'comment' => 'Kualitas bersih dan konsisten untuk line produksi UMKM kami. Sertifikat karbon sangat membantu laporan ESG.',
        ],
    ];
@endphp

<div class="max-w-7xl mx-auto px-3 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-6">

    <!-- Breadcrumb -->
    <nav class="flex flex-wrap items-center gap-2 text-xs text-[#78716C]">
        <a href="{{ route('landing') }}" class="hover:text-[#cb3930] transition">Beranda</a>
        <i data-lucide="chevron-right" class="w-3.5 h-3.5"></i>
        <a href="{{ route('marketplace.index') }}" class="hover:text-[#cb3930] transition">Marketplace</a>
        <i data-lucide="chevron-right" class="w-3.5 h-3.5"></i>
        <a href="{{ route('marketplace.index', ['categories' => [$product->category]]) }}" class="hover:text-[#cb3930] transition">{{ $categoryLabel }}</a>
        <i data-lucide="chevron-right" class="w-3.5 h-3.5"></i>
        <span class="text-[#292524] font-semibold truncate">{{ $product->name }}</span>
    </nav>

    <!-- Top 2-Column Product Detail Card -->
    <section class="bg-white border border-stone-200/80 rounded-3xl p-5 sm:p-8 shadow-soft">
        <div class="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

            <!-- Left Column: Product Gallery & Spec Thumbnails -->
            <div class="lg:col-span-5 space-y-3">
                <div class="relative aspect-[4/3] rounded-2xl bg-gradient-to-br {{ $visual['bg'] }} border border-stone-200/70 overflow-hidden">
                    @if($product->image_url)
                        <img src="{{ $product->image_url }}" alt="{{ $product->name }}" class="w-full h-full object-cover" />
                    @else
                        <div class="relative w-full h-full flex flex-col items-center justify-center p-6 gap-3">
                            <div class="absolute inset-0 bg-dot-pattern opacity-50 pointer-events-none"></div>
                            <div class="relative w-20 h-20 rounded-3xl border {{ $visual['iconWrap'] }} flex items-center justify-center shadow-sm">
                                <i data-lucide="{{ $visual['icon'] }}" class="w-10 h-10"></i>
                            </div>
                            <span class="relative text-xs font-bold text-[#78716C] bg-white/90 px-3 py-1 rounded-full border border-stone-200/80">
                                {{ $product->grade }}
                            </span>
                        </div>
                    @endif

                    <span class="absolute top-3 right-3 inline-flex items-center gap-1 px-3 py-1 rounded-full bg-[#E8EFE8] text-[#168A5B] border border-[#C8D7C8] text-xs font-bold shadow-xs">
                        <i data-lucide="check" class="w-3.5 h-3.5"></i>
                        <span>Terverifikasi</span>
                    </span>
                </div>

                <!-- 3 Mini Preview / Spec Thumbnails -->
                <div class="grid grid-cols-3 gap-3">
                    <div class="rounded-xl p-3 bg-[#E8EFE8]/70 border border-[#C8D7C8] text-center">
                        <span class="text-[10px] font-bold uppercase text-[#168A5B] block">Hemat CO₂e</span>
                        <span class="font-outfit text-sm font-extrabold text-[#292524] tabular-nums">{{ $product->co2_savings_per_kg }} kg/kg</span>
                    </div>
                    <div class="rounded-xl p-3 bg-[#FDFCF8] border border-stone-200/80 text-center">
                        <span class="text-[10px] font-bold uppercase text-[#78716C] block">Min. Order</span>
                        <span class="font-outfit text-sm font-extrabold text-[#292524] tabular-nums">{{ $product->min_order_kg }} kg</span>
                    </div>
                    <div class="rounded-xl p-3 bg-[#FDFCF8] border border-stone-200/80 text-center">
                        <span class="text-[10px] font-bold uppercase text-[#78716C] block">Stok Ready</span>
                        <span class="font-outfit text-sm font-extrabold text-[#292524] tabular-nums">{{ number_format($product->stock_kg) }} kg</span>
                    </div>
                </div>
            </div>

            <!-- Right Column: Product Title, Price, Quantity Stepper, Actions & Seller Info -->
            <div class="lg:col-span-7 space-y-5">
                <div class="space-y-2">
                    <div class="flex flex-wrap items-center gap-2">
                        <span class="text-[11px] font-extrabold uppercase tracking-wider text-[#168A5B] bg-[#E8EFE8] px-2.5 py-0.5 rounded-full">
                            {{ $categoryLabel }}
                        </span>
                        <span class="text-[11px] font-mono font-bold text-[#78716C] bg-stone-100 px-2.5 py-0.5 rounded-full">
                            {{ $product->grade }}
                        </span>
                    </div>

                    <h1 class="font-outfit text-2xl sm:text-3xl font-extrabold text-[#292524] tracking-tight">
                        {{ $product->name }}
                    </h1>

                    <div class="flex flex-wrap items-center gap-3 text-xs text-[#78716C]">
                        <span class="inline-flex items-center gap-1 font-bold text-amber-500">
                            <i data-lucide="star" class="w-3.5 h-3.5 fill-current"></i> 5.0
                        </span>
                        <span>&bull;</span>
                        <span>Stok siap kirim <strong class="text-[#292524] tabular-nums">{{ number_format($product->stock_kg) }} kg</strong></span>
                        <span>&bull;</span>
                        <span class="text-[#168A5B] font-semibold">Kurasi Lab OLARA</span>
                    </div>
                </div>

                <!-- Price Highlight -->
                <div class="p-4 rounded-2xl bg-[#FDFCF8] border border-stone-200/80 flex flex-wrap items-baseline justify-between gap-2">
                    <div>
                        <span class="text-xs text-[#78716C] block">Harga Material per Kilogram</span>
                        <div class="flex items-baseline gap-1.5 mt-0.5">
                            <span class="font-outfit text-3xl font-extrabold text-[#cb3930] tabular-nums">
                                Rp {{ number_format($product->price_per_kg) }}
                            </span>
                            <span class="text-xs font-semibold text-[#78716C]">/ kg</span>
                        </div>
                    </div>
                    <span class="text-xs font-bold text-[#168A5B] bg-[#E8EFE8] border border-[#C8D7C8] px-3 py-1 rounded-full">
                        Min. Pemesanan {{ $product->min_order_kg }} kg
                    </span>
                </div>

                <p class="text-xs sm:text-sm text-[#78716C] leading-relaxed">
                    {{ $product->description }}
                </p>

                <!-- Quantity Stepper & Live Estimated Subtotal -->
                <div class="space-y-3 pt-1">
                    <div class="flex flex-wrap items-center gap-4">
                        <div class="flex items-center gap-2">
                            <span class="text-xs font-bold text-[#292524]">Jumlah (kg):</span>
                            <div class="inline-flex items-center border border-stone-200 rounded-full bg-[#FDFCF8] overflow-hidden">
                                <button type="button" onclick="stepDetailQty(-10)" class="px-3.5 py-1.5 text-[#292524] hover:bg-stone-100 font-bold text-sm cursor-pointer">-</button>
                                <input
                                    id="detailQtyInput"
                                    type="number"
                                    value="{{ $product->min_order_kg }}"
                                    min="{{ $product->min_order_kg }}"
                                    max="{{ $product->stock_kg }}"
                                    oninput="updateDetailEstimate()"
                                    class="w-20 text-center text-sm font-extrabold text-[#292524] bg-transparent focus:outline-none tabular-nums"
                                />
                                <button type="button" onclick="stepDetailQty(10)" class="px-3.5 py-1.5 text-[#292524] hover:bg-stone-100 font-bold text-sm cursor-pointer">+</button>
                            </div>
                        </div>

                        <div class="text-xs text-[#78716C]">
                            Estimasi Subtotal:
                            <strong id="detailSubtotalPreview" class="text-sm font-extrabold text-[#cb3930] tabular-nums ml-1">
                                Rp {{ number_format($product->price_per_kg * $product->min_order_kg) }}
                            </strong>
                        </div>
                    </div>

                    <!-- Primary Action Buttons -->
                    <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-1">
                        @auth
                            <button
                                type="button"
                                onclick="openOrderModal({{ $product->id }}, '{{ addslashes($product->name) }}', '{{ addslashes($product->grade) }}', {{ $product->price_per_kg }}, {{ $product->min_order_kg }}, document.getElementById('detailQtyInput').value)"
                                class="flex-1 py-3 px-6 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-sm font-extrabold shadow-soft transition flex items-center justify-center gap-2 cursor-pointer"
                            >
                                <i data-lucide="zap" class="w-4 h-4 text-[#cb3930]"></i>
                                <span>Beli Sekarang (Midtrans)</span>
                            </button>
                        @else
                            <a
                                href="{{ route('login') }}"
                                class="flex-1 py-3 px-6 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-sm font-extrabold shadow-soft transition flex items-center justify-center gap-2"
                            >
                                <i data-lucide="log-in" class="w-4 h-4"></i>
                                <span>Masuk untuk Checkout</span>
                            </a>
                            <a
                                href="{{ route('demo.login') }}"
                                class="py-3 px-5 rounded-full bg-[#E8EFE8] hover:bg-[#dce8dc] border border-[#C8D7C8] text-[#168A5B] text-sm font-extrabold transition flex items-center justify-center gap-2"
                            >
                                <i data-lucide="sparkles" class="w-4 h-4"></i>
                                <span>Coba Demo</span>
                            </a>
                        @endauth

                        <a
                            href="{{ route('marketplace.index') }}"
                            class="py-3 px-5 rounded-full bg-white border border-stone-200 hover:border-[#FFB7B2] text-[#292524] text-sm font-bold transition flex items-center justify-center gap-2"
                        >
                            <i data-lucide="arrow-left" class="w-4 h-4"></i>
                            <span>Katalog</span>
                        </a>
                    </div>
                </div>

                <!-- Seller / Hub Bar -->
                <div class="pt-4 border-t border-stone-100 flex flex-wrap items-center justify-between gap-3">
                    <div class="flex items-center gap-3">
                        <div class="w-10 h-10 rounded-xl bg-[#EEF9F2] border border-[#C8D7C8] flex items-center justify-center">
                            <img src="{{ asset('assets/img/logo-emblem.png') }}" alt="OLARA Circular Hub" class="w-6 h-6 object-contain" />
                        </div>
                        <div>
                            <p class="text-xs font-extrabold text-[#292524]">OLARA Circular Hub</p>
                            <p class="text-[11px] text-[#78716C]">Mitra Pengolah Resmi &bull; Cikarang</p>
                        </div>
                    </div>

                    <a href="{{ route('marketplace.index') }}" class="text-xs font-bold text-[#168A5B] hover:underline inline-flex items-center gap-1">
                        <span>Kunjungi Etalase Hub</span>
                        <i data-lucide="chevron-right" class="w-3.5 h-3.5"></i>
                    </a>
                </div>
            </div>
        </div>
    </section>

    <!-- Bottom 2-Column Section: Deskripsi & Spesifikasi + Ulasan Pembeli -->
    <section class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <!-- Left: Deskripsi & Spesifikasi -->
        <div class="lg:col-span-7 bg-white border border-stone-200/80 rounded-2xl p-6 shadow-soft space-y-4">
            <h2 class="font-outfit text-lg font-extrabold text-[#292524]">
                Deskripsi &amp; Spesifikasi Produk
            </h2>
            <p class="text-xs sm:text-sm text-[#78716C] leading-relaxed">
                {{ $product->description }}
            </p>

            <div class="rounded-xl border border-stone-200/80 divide-y divide-stone-100 text-xs bg-[#FDFCF8]">
                <div class="px-4 py-2.5 flex justify-between gap-4">
                    <span class="text-[#78716C]">Kategori Material</span>
                    <span class="font-bold text-[#292524]">{{ $categoryLabel }}</span>
                </div>
                <div class="px-4 py-2.5 flex justify-between gap-4">
                    <span class="text-[#78716C]">Spesifikasi / Grade</span>
                    <span class="font-bold text-[#292524]">{{ $product->grade }}</span>
                </div>
                <div class="px-4 py-2.5 flex justify-between gap-4">
                    <span class="text-[#78716C]">Minimum Pemesanan</span>
                    <span class="font-bold text-[#292524] tabular-nums">{{ $product->min_order_kg }} kg</span>
                </div>
                <div class="px-4 py-2.5 flex justify-between gap-4">
                    <span class="text-[#78716C]">Ketersediaan Stok</span>
                    <span class="font-bold text-[#292524] tabular-nums">{{ number_format($product->stock_kg) }} kg</span>
                </div>
                <div class="px-4 py-2.5 flex justify-between gap-4">
                    <span class="text-[#78716C]">Penghematan Emisi Karbon</span>
                    <span class="font-bold text-[#168A5B] tabular-nums">{{ $product->co2_savings_per_kg }} kg CO₂e / kg</span>
                </div>
            </div>
        </div>

        <!-- Right: Ulasan Produk & Jaminan Mutu -->
        <div class="lg:col-span-5 bg-white border border-stone-200/80 rounded-2xl p-6 shadow-soft space-y-4">
            <div class="flex items-center justify-between">
                <h2 class="font-outfit text-lg font-extrabold text-[#292524]">
                    Ulasan Pembeli Industri
                </h2>
                <span class="text-xs font-bold text-[#168A5B] bg-[#E8EFE8] border border-[#C8D7C8] px-2.5 py-0.5 rounded-full">
                    Terverifikasi
                </span>
            </div>

            <div class="space-y-3">
                @foreach($sampleReviews as $review)
                    <div class="p-4 rounded-xl bg-[#FDFCF8] border border-stone-200/70 space-y-1.5">
                        <div class="flex items-center justify-between gap-2">
                            <span class="text-xs font-bold text-[#292524]">{{ $review['buyer'] }}</span>
                            <span class="text-[10px] text-[#78716C]">{{ $review['date'] }}</span>
                        </div>
                        <div class="flex items-center gap-0.5 text-amber-500">
                            @for($i = 0; $i < $review['rating']; $i++)
                                <i data-lucide="star" class="w-3 h-3 fill-current"></i>
                            @endfor
                        </div>
                        <p class="text-xs text-[#78716C] leading-relaxed">
                            {{ $review['comment'] }}
                        </p>
                    </div>
                @endforeach
            </div>
        </div>
    </section>

    <!-- Related Products Grid -->
    @if($relatedProducts->isNotEmpty())
        <section class="space-y-4 pt-2">
            <div class="flex items-center justify-between">
                <h2 class="font-outfit text-lg font-extrabold text-[#292524]">
                    Material Daur Ulang Lainnya
                </h2>
                <a href="{{ route('marketplace.index') }}" class="text-xs font-bold text-[#cb3930] hover:underline">
                    Lihat Semua →
                </a>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
                @foreach($relatedProducts as $related)
                    @include('marketplace.partials.product-card', [
                        'product' => $related,
                        'categoryOptions' => $categoryOptions,
                        'categoryVisuals' => $categoryVisuals,
                    ])
                @endforeach
            </div>
        </section>
    @endif

</div>

@include('marketplace.partials.checkout-modal')

@push('scripts')
<script>
    const detailUnitPrice = {{ (float) $product->price_per_kg }};
    const detailMinOrder = {{ (int) $product->min_order_kg }};

    function stepDetailQty(delta) {
        const input = document.getElementById('detailQtyInput');
        if (!input) return;
        const current = parseInt(input.value, 10) || detailMinOrder;
        const next = Math.max(detailMinOrder, current + delta);
        input.value = next;
        updateDetailEstimate();
    }

    function updateDetailEstimate() {
        const input = document.getElementById('detailQtyInput');
        const preview = document.getElementById('detailSubtotalPreview');
        if (!input || !preview) return;
        const qty = Math.max(detailMinOrder, parseInt(input.value, 10) || detailMinOrder);
        const subtotal = Math.round(qty * detailUnitPrice);
        preview.textContent = `Rp ${subtotal.toLocaleString('id-ID')}`;
    }
</script>
@endpush
@endsection
