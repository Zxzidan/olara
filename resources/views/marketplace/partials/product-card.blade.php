@props(['product', 'categoryOptions', 'categoryVisuals'])

@php
    $visual = $categoryVisuals[$product->category] ?? $categoryVisuals['Plastik'];
@endphp

<article class="bg-white border border-stone-200/80 hover:border-[#FFB7B2] rounded-2xl overflow-hidden shadow-soft hover:shadow-soft-lg flex flex-col justify-between transition-all duration-200 group">
    <!-- Top Framed Visual Container linking to Detail Page -->
    <div class="p-3 pb-0">
        <a href="{{ route('marketplace.show', $product) }}" class="relative aspect-[16/10] rounded-xl bg-gradient-to-br {{ $visual['bg'] }} overflow-hidden border border-stone-100 block">
            @if($product->image_url)
                <img
                    src="{{ $product->image_url }}"
                    alt="{{ $product->name }}"
                    loading="lazy"
                    decoding="async"
                    class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                />
            @else
                <div class="relative w-full h-full flex flex-col items-center justify-center p-4 gap-2">
                    <div class="absolute inset-0 bg-dot-pattern opacity-45 pointer-events-none"></div>
                    <div class="relative w-12 h-12 rounded-2xl border {{ $visual['iconWrap'] }} flex items-center justify-center shadow-xs group-hover:scale-110 transition-transform duration-200">
                        <i data-lucide="{{ $visual['icon'] }}" class="w-6 h-6"></i>
                    </div>
                    <span class="relative text-[11px] font-bold text-[#78716C] tracking-wide text-center line-clamp-1">
                        {{ $product->grade }}
                    </span>
                </div>
            @endif

            <!-- Top-Left Neutral Badge (Min Order) -->
            <span class="absolute top-2.5 left-2.5 px-2.5 py-0.5 rounded-full bg-white/95 text-[#292524] border border-stone-200/80 text-[10px] font-bold shadow-xs backdrop-blur-xs tabular-nums">
                Min. {{ $product->min_order_kg }} kg
            </span>

            <!-- Top-Right Verified Eco Savings Badge -->
            <span class="absolute top-2.5 right-2.5 inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[#168A5B] text-white text-[10px] font-bold shadow-xs tabular-nums">
                <i data-lucide="check" class="w-3 h-3"></i>
                <span>-{{ $product->co2_savings_per_kg }}kg CO₂</span>
            </span>
        </a>
    </div>

    <!-- Card Body -->
    <div class="p-4 pt-3 flex-1 flex flex-col justify-between gap-3">
        <div class="space-y-1">
            <span class="text-[11px] font-extrabold uppercase tracking-wider text-[#168A5B] block">
                {{ $categoryOptions[$product->category] ?? $product->category }}
            </span>

            <a href="{{ route('marketplace.show', $product) }}" class="block">
                <h3 class="font-outfit text-sm sm:text-[15px] font-extrabold text-[#292524] group-hover:text-[#cb3930] transition line-clamp-2 leading-snug">
                    {{ $product->name }}
                </h3>
            </a>
        </div>

        <div class="pt-2.5 border-t border-stone-100 flex items-end justify-between gap-2">
            <div class="min-w-0">
                <div class="flex items-baseline gap-1">
                    <span class="font-outfit text-base font-extrabold text-[#cb3930] tabular-nums">
                        Rp {{ number_format($product->price_per_kg) }}
                    </span>
                    <span class="text-[11px] text-[#78716C]">/ kg</span>
                </div>
                <span class="text-[10px] font-medium text-[#78716C] block mt-0.5 tabular-nums">
                    Stok {{ number_format($product->stock_kg) }} kg
                </span>
            </div>

            @auth
                <button
                    type="button"
                    onclick="openOrderModal({{ $product->id }}, '{{ addslashes($product->name) }}', '{{ addslashes($product->grade) }}', {{ $product->price_per_kg }}, {{ $product->min_order_kg }})"
                    class="w-9 h-9 rounded-xl bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] flex items-center justify-center shadow-xs hover:scale-105 active:scale-95 transition shrink-0 cursor-pointer"
                    title="Beli Cepat {{ $product->name }}"
                    aria-label="Beli Cepat {{ $product->name }}"
                >
                    <i data-lucide="shopping-bag" class="w-4 h-4"></i>
                </button>
            @else
                <a
                    href="{{ route('marketplace.show', $product) }}"
                    class="w-9 h-9 rounded-xl bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] flex items-center justify-center shadow-xs hover:scale-105 active:scale-95 transition shrink-0"
                    title="Lihat Detail {{ $product->name }}"
                    aria-label="Lihat Detail {{ $product->name }}"
                >
                    <i data-lucide="arrow-up-right" class="w-4 h-4"></i>
                </a>
            @endauth
        </div>
    </div>
</article>
