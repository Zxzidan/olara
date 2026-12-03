@extends('layouts.public')

@section('title', 'Marketplace Bahan Baku Daur Ulang — OLARA')

@section('content')
@php
    $hasActiveFilters = $selectedCategories !== [] || $selectedPriceRanges !== [] || $searchTerm !== '';
@endphp

<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 space-y-6">

    <!-- 1. Bright Softly Hero Banner -->
    <section class="relative overflow-hidden rounded-3xl bg-gradient-to-r from-[#E8EFE8] via-[#FAF8F2] to-[#FFE4E1] border border-[#C8D7C8]/80 px-6 py-7 sm:px-10 sm:py-10 lg:px-12 lg:py-11 shadow-soft">
        <!-- Soft Ambient Highlights -->
        <div class="absolute -top-16 right-8 w-56 h-56 rounded-full bg-[#FFB7B2]/35 blur-3xl pointer-events-none" aria-hidden="true"></div>
        <div class="absolute -bottom-16 left-1/3 w-52 h-52 rounded-full bg-emerald-200/35 blur-3xl pointer-events-none" aria-hidden="true"></div>

        <div class="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div class="max-w-2xl space-y-2.5">
                <h1 class="font-outfit text-2xl sm:text-3xl lg:text-[34px] font-extrabold text-[#292524] leading-[1.18] tracking-tight">
                    Bahan Baku Daur Ulang &amp; Olahan<br class="hidden sm:inline" />
                    Langsung dari Mitra OLARA
                </h1>
                <p class="text-xs sm:text-sm text-[#57534E] leading-relaxed max-w-xl">
                    Kurasi standar mutu teruji laboratorium oleh jaringan mitra pengolah OLARA dengan pelacakan dampak karbon serta pengiriman armada kargo industri (JTR).
                </p>
            </div>

            <div class="shrink-0">
                <a
                    href="#katalog-produk"
                    class="inline-flex items-center justify-center gap-2.5 px-6 py-3.5 rounded-xl bg-white hover:bg-[#FFB7B2] text-[#292524] font-outfit text-xs sm:text-sm font-bold border border-stone-200/80 shadow-soft hover:-translate-y-0.5 transition-all"
                >
                    <span>Beli Sekarang</span>
                    <i data-lucide="arrow-right" class="w-4 h-4"></i>
                </a>
            </div>
        </div>
    </section>

    <!-- 2. Two-Column Layout: Filters Sidebar (Left) + Search & 3-Col Product Grid (Right) -->
    <section id="katalog-produk" class="scroll-mt-24">
        <form id="marketplaceFilterForm" action="{{ route('marketplace.index') }}" method="GET" class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">

            <!-- Left Sidebar: Vertical Filters Card -->
            <aside class="lg:col-span-3 bg-white border border-stone-200/80 rounded-2xl p-5 shadow-soft lg:sticky lg:top-24">
                <div class="flex items-center justify-between pb-3.5 border-b border-stone-100">
                    <div class="flex items-center gap-2">
                        <i data-lucide="filter" class="w-4 h-4 text-[#168A5B]"></i>
                        <h2 class="font-outfit text-base font-extrabold text-[#292524]">Filters</h2>
                    </div>

                    @if($hasActiveFilters)
                        <a href="{{ route('marketplace.index') }}" class="text-[11px] font-bold text-[#cb3930] hover:underline">
                            Reset
                        </a>
                    @endif
                </div>

                <!-- Filter Group 1: Material Category -->
                <div class="pt-4 space-y-2.5">
                    <h3 class="font-outfit text-xs font-extrabold text-[#292524]">
                        Kategori Material
                    </h3>
                    <div class="space-y-2">
                        @foreach($categoryOptions as $categoryKey => $categoryLabel)
                            <label class="flex items-center justify-between gap-2 text-xs cursor-pointer group py-0.5">
                                <span class="flex items-center gap-2.5 text-[#57534E] group-hover:text-[#292524] transition">
                                    <input
                                        type="checkbox"
                                        name="categories[]"
                                        value="{{ $categoryKey }}"
                                        @checked(in_array($categoryKey, $selectedCategories, true))
                                        onchange="this.form.submit()"
                                        class="w-4 h-4 rounded border-stone-300 text-[#168A5B] accent-[#168A5B] focus:ring-[#168A5B] cursor-pointer"
                                    />
                                    <span class="{{ in_array($categoryKey, $selectedCategories, true) ? 'font-bold text-[#292524]' : 'font-medium' }}">
                                        {{ $categoryLabel }}
                                    </span>
                                </span>
                                <span class="text-[11px] font-semibold text-stone-400 tabular-nums">
                                    {{ $categoryCounts[$categoryKey] ?? 0 }}
                                </span>
                            </label>
                        @endforeach
                    </div>
                </div>

                <div class="border-t border-stone-100 my-4"></div>

                <!-- Filter Group 2: Price Range -->
                <div class="space-y-2.5">
                    <h3 class="font-outfit text-xs font-extrabold text-[#292524]">
                        Rentang Harga (/ kg)
                    </h3>
                    <div class="space-y-2">
                        @foreach($priceRanges as $rangeKey => $rangeLabel)
                            <label class="flex items-center justify-between gap-2 text-xs cursor-pointer group py-0.5">
                                <span class="flex items-center gap-2.5 text-[#57534E] group-hover:text-[#292524] transition">
                                    <input
                                        type="checkbox"
                                        name="price_ranges[]"
                                        value="{{ $rangeKey }}"
                                        @checked(in_array($rangeKey, $selectedPriceRanges, true))
                                        onchange="this.form.submit()"
                                        class="w-4 h-4 rounded border-stone-300 text-[#cb3930] accent-[#cb3930] focus:ring-[#FFB7B2] cursor-pointer"
                                    />
                                    <span class="{{ in_array($rangeKey, $selectedPriceRanges, true) ? 'font-bold text-[#292524]' : 'font-medium' }}">
                                        {{ $rangeLabel }}
                                    </span>
                                </span>
                                <span class="text-[11px] font-semibold text-stone-400 tabular-nums">
                                    {{ $priceRangeCounts[$rangeKey] ?? 0 }}
                                </span>
                            </label>
                        @endforeach
                    </div>
                </div>
            </aside>

            <!-- Right Content Area: Search Card + 3-Column Product Cards -->
            <div class="lg:col-span-9 space-y-5">

                <!-- Wide Search Bar Card -->
                <div class="bg-white border border-stone-200/80 rounded-2xl p-2 sm:p-2.5 shadow-soft flex items-center gap-2.5">
                    <div class="relative flex-1">
                        <input
                            type="text"
                            name="search"
                            value="{{ $searchTerm }}"
                            placeholder="Ketik pencarianmu (PET flakes, bubur kertas, ingot aluminium, tekstil)..."
                            class="w-full bg-[#FDFCF8] border border-stone-200/80 rounded-xl px-4 py-2.5 text-xs sm:text-sm text-[#292524] placeholder:text-stone-400 focus:outline-none focus:ring-2 focus:ring-[#FFB7B2] focus:border-[#FFB7B2]"
                        />
                    </div>
                    <button type="submit" class="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-xs sm:text-sm font-bold transition shadow-xs shrink-0 cursor-pointer">
                        <i data-lucide="search" class="w-4 h-4"></i>
                        <span>Cari</span>
                    </button>
                </div>

                <!-- 3-Column Product Grid -->
                <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
                    @forelse($products as $product)
                        @include('marketplace.partials.product-card', [
                            'product' => $product,
                            'categoryOptions' => $categoryOptions,
                            'categoryVisuals' => $categoryVisuals,
                        ])
                    @empty
                        <div class="sm:col-span-2 lg:col-span-3 bg-white border border-stone-200/80 rounded-2xl p-10 text-center space-y-3 shadow-soft">
                            <div class="w-12 h-12 rounded-2xl bg-[#FFE4E1] text-[#cb3930] flex items-center justify-center mx-auto">
                                <i data-lucide="search-x" class="w-6 h-6"></i>
                            </div>
                            <h4 class="font-outfit text-base font-extrabold text-[#292524]">
                                Tidak ada bahan baku yang cocok
                            </h4>
                            <p class="text-xs text-[#78716C] max-w-md mx-auto">
                                Coba ubah kata kunci pencarian atau kurangi filter kategori dan rentang harga di sebelah kiri.
                            </p>
                            <div class="pt-1">
                                <a href="{{ route('marketplace.index') }}" class="inline-flex items-center gap-2 px-5 py-2 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-xs font-bold transition">
                                    <i data-lucide="rotate-ccw" class="w-3.5 h-3.5"></i>
                                    <span>Reset Semua Filter</span>
                                </a>
                            </div>
                        </div>
                    @endforelse
                </div>

            </div>
        </form>
    </section>

    <!-- 3. Recent Orders Summary (Authenticated Users Only) -->
    @auth
        @if($userOrders->isNotEmpty())
            <section class="bg-white border border-stone-200/80 rounded-2xl p-5 sm:p-6 shadow-soft space-y-4">
                <div class="flex items-center justify-between">
                    <h3 class="font-outfit text-base font-bold text-[#292524]">Riwayat Pesanan Material Anda</h3>
                    <a href="{{ route('marketplace.orders') }}" class="text-xs font-bold text-[#168A5B] hover:underline flex items-center gap-1">
                        Lihat Semua Pesanan <i data-lucide="chevron-right" class="w-3.5 h-3.5"></i>
                    </a>
                </div>

                <div class="divide-y divide-stone-100">
                    @foreach($userOrders as $order)
                        <div class="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 first:pt-0 last:pb-0">
                            <div>
                                <div class="flex items-center gap-2">
                                    <span class="text-xs font-mono font-bold text-[#168A5B]">#{{ $order->order_number }}</span>
                                    @if($order->isPaid())
                                        <span class="text-[10px] font-bold uppercase bg-[#E8EFE8] text-[#168A5B] px-2 py-0.5 rounded-full flex items-center gap-1">
                                            <i data-lucide="check-circle" class="w-3 h-3"></i> Lunas (Midtrans)
                                        </span>
                                    @else
                                        <span class="text-[10px] font-bold uppercase bg-amber-100 text-amber-800 px-2 py-0.5 rounded-full flex items-center gap-1 animate-pulse">
                                            <i data-lucide="clock" class="w-3 h-3"></i> Menunggu Pembayaran
                                        </span>
                                    @endif
                                </div>
                                <h5 class="text-sm font-bold text-[#292524] mt-1">{{ $order->items[0]['name'] ?? 'Bahan Daur Ulang' }} ({{ $order->items[0]['qty_kg'] ?? 50 }} kg)</h5>
                                <p class="text-xs text-[#78716C] font-medium">{{ $order->payment_method }} &bull; {{ $order->created_at->format('d M Y, H:i') }} WIB</p>
                            </div>

                            <div class="text-left sm:text-right flex sm:flex-col items-center sm:items-end justify-between gap-2">
                                <span class="text-sm font-extrabold text-[#cb3930] tabular-nums">Rp {{ number_format($order->grand_total) }}</span>
                                <div class="flex items-center gap-2">
                                    @if(! $order->isPaid())
                                        <button type="button" onclick="payPendingOrder('{{ $order->order_number }}')" class="px-3 py-1 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-[11px] font-bold shadow-xs transition flex items-center gap-1 cursor-pointer">
                                            <i data-lucide="credit-card" class="w-3 h-3"></i> Bayar Sekarang
                                        </button>
                                    @endif
                                    <a href="{{ route('marketplace.orderDetail', $order->order_number) }}" class="text-xs font-bold text-[#168A5B] hover:underline">
                                        Detail Invoice →
                                    </a>
                                </div>
                            </div>
                        </div>
                    @endforeach
                </div>
            </section>
        @endif
    @endauth

</div>

@include('marketplace.partials.checkout-modal')
@endsection
