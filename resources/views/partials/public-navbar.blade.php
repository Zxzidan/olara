@php
    $isLanding = request()->routeIs('landing');
    $landingPrefix = $isLanding ? '' : route('landing');
    $isMarketplace = request()->routeIs('marketplace.*');
    $isPricing = request()->routeIs('pricing.*');
    $isFaq = request()->routeIs('faq.*');
@endphp

<!-- Floating Pill Navigation Bar -->
<header class="fixed top-3 sm:top-4 md:top-6 left-0 right-0 z-40 flex justify-center px-3 sm:px-4">
    <nav class="w-full max-w-5xl bg-white/85 backdrop-blur-[20px] border border-stone-200/70 rounded-full px-4 sm:px-6 py-2 sm:py-2.5 shadow-soft flex items-center justify-between gap-4 transition-all">
        <!-- Brand & Official Logo -->
        <a href="{{ route('landing') }}" class="flex items-center gap-2 sm:gap-2.5 group shrink-0 whitespace-nowrap">
            <img src="{{ asset('assets/img/logo-emblem.png') }}" class="h-7 sm:h-8 w-auto object-contain group-hover:scale-105 transition-transform" alt="Logo OLARA" decoding="async">
            <div class="flex flex-col">
                <span class="font-outfit font-extrabold text-base md:text-lg tracking-tight text-[#292524] leading-none">OLARA</span>
                <span class="text-[8px] sm:text-[9px] font-semibold text-stone-500 tracking-widest uppercase mt-0.5 hidden xs:inline-block">Sirkular Bumi</span>
            </div>
        </a>

        <!-- Desktop Links (Essential Only) -->
        <div class="hidden lg:flex items-center gap-6 xl:gap-8 text-[13px] font-medium text-[#78716C] whitespace-nowrap">
            <a href="{{ $landingPrefix }}#fitur" class="hover:text-[#292524] transition-colors whitespace-nowrap">Fitur</a>
            <a href="{{ route('marketplace.index') }}" class="{{ $isMarketplace ? 'text-[#cb3930] font-bold' : 'hover:text-[#292524]' }} transition-colors whitespace-nowrap">Marketplace</a>
            <a href="{{ route('pricing.index') }}" class="{{ $isPricing ? 'text-[#cb3930] font-bold' : 'hover:text-[#292524]' }} transition-colors whitespace-nowrap">Harga</a>
            <a href="{{ route('faq.index') }}" class="{{ $isFaq ? 'text-[#cb3930] font-bold' : 'hover:text-[#292524]' }} transition-colors whitespace-nowrap">FAQ</a>
        </div>

        <!-- CTA Cluster (Desktop Only) & Mobile Hamburger Toggle -->
        <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">
            @auth
                <a href="{{ route('home') }}" class="hidden lg:inline-flex items-center gap-1.5 sm:gap-2 bg-[#292524] text-white px-3.5 py-1.5 xl:px-4 xl:py-2 rounded-full text-xs font-semibold hover:bg-stone-800 transition-all shadow-sm shrink-0 whitespace-nowrap">
                    <span>Dashboard</span>
                    <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
                </a>
            @else
                <div class="hidden lg:flex items-center gap-1.5 xl:gap-2.5 shrink-0 whitespace-nowrap">
                    <a href="{{ route('login') }}" class="text-xs font-semibold text-[#292524] hover:text-stone-900 px-2.5 py-1.5 transition-colors shrink-0 whitespace-nowrap">
                        Masuk
                    </a>
                    <a href="{{ route('register') }}" class="inline-flex items-center gap-1.5 bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] px-3.5 py-1.5 xl:px-4 xl:py-2 rounded-full text-xs font-bold transition-all shadow-soft group shrink-0 whitespace-nowrap">
                        <span>Daftar Sekarang</span>
                        <i data-lucide="arrow-right" class="w-3.5 h-3.5 group-hover:translate-x-0.5 transition-transform"></i>
                    </a>
                </div>
            @endauth

            <!-- Hamburger Strip 3 Button for Mobile -->
            <button
                id="landing-mobile-menu-btn"
                type="button"
                onclick="toggleLandingMobileMenu()"
                class="hamburger-strip-btn lg:hidden text-[#292524] hover:bg-stone-100 rounded-full focus:outline-none"
                aria-label="Buka Menu Navigasi"
                title="Menu Navigasi"
            >
                <span class="strip-line"></span>
                <span class="strip-line"></span>
                <span class="strip-line"></span>
            </button>
        </div>
    </nav>
</header>

<!-- Mobile Navigation Drawer / Overlay -->
<div id="landing-mobile-backdrop" onclick="closeLandingMobileMenu()" class="mobile-drawer-backdrop z-[60] cursor-pointer" aria-hidden="true"></div>
<div id="landing-mobile-drawer" class="fixed top-16 sm:top-20 inset-x-3 sm:inset-x-4 max-w-md mx-auto bg-white/95 backdrop-blur-xl border border-stone-200/90 shadow-2xl rounded-3xl p-5 z-[70] hidden transition-all duration-300 transform -translate-y-4 opacity-0 lg:hidden">
    <div class="flex items-center justify-between pb-3 border-b border-stone-100">
        <div class="flex items-center gap-2">
            <img src="{{ asset('assets/img/logo-emblem.png') }}" class="h-6 w-auto object-contain" alt="OLARA" decoding="async">
            <span class="font-outfit font-extrabold text-sm text-[#292524]">Navigasi OLARA</span>
        </div>
        <button type="button" onclick="closeLandingMobileMenu()" class="p-1.5 text-stone-400 hover:text-stone-700 rounded-lg hover:bg-stone-100 transition" aria-label="Tutup Menu">
            <i data-lucide="x" class="w-4 h-4"></i>
        </button>
    </div>
    <nav class="py-2.5 flex flex-col space-y-1">
        <a href="{{ $landingPrefix }}#fitur" onclick="closeLandingMobileMenu()" class="flex items-center gap-3 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold text-[#292524] hover:bg-[#FFE4E1]/50 transition">
            <i data-lucide="sparkles" class="w-4 h-4 text-[#cb3930]"></i>
            <span>Fitur</span>
        </a>
        <a href="{{ route('marketplace.index') }}" onclick="closeLandingMobileMenu()" class="flex items-center gap-3 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold {{ $isMarketplace ? 'bg-[#FFE4E1]/50 text-[#cb3930]' : 'text-[#292524] hover:bg-[#FFE4E1]/50' }} transition">
            <i data-lucide="store" class="w-4 h-4 text-emerald-600"></i>
            <span>Marketplace B2B</span>
        </a>
        <a href="{{ route('pricing.index') }}" onclick="closeLandingMobileMenu()" class="flex items-center gap-3 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold {{ $isPricing ? 'bg-[#FFE4E1]/50 text-[#cb3930]' : 'text-[#292524] hover:bg-[#FFE4E1]/50' }} transition">
            <i data-lucide="crown" class="w-4 h-4 text-amber-500"></i>
            <span>Harga</span>
        </a>
        <a href="{{ route('faq.index') }}" onclick="closeLandingMobileMenu()" class="flex items-center gap-3 px-3 py-2 rounded-xl text-xs sm:text-sm font-semibold {{ $isFaq ? 'bg-[#FFE4E1]/50 text-[#cb3930]' : 'text-[#292524] hover:bg-[#FFE4E1]/50' }} transition">
            <i data-lucide="help-circle" class="w-4 h-4 text-teal-600"></i>
            <span>FAQ</span>
        </a>
    </nav>
    <div class="pt-3 border-t border-stone-100 flex flex-col gap-2">
        @auth
            <a href="{{ route('home') }}" class="w-full py-2.5 px-4 rounded-xl bg-[#292524] text-white text-center text-xs font-bold shadow-sm flex items-center justify-center gap-2">
                <i data-lucide="layout-dashboard" class="w-4 h-4"></i>
                <span>Masuk ke Dashboard</span>
            </a>
        @else
            <div class="grid grid-cols-2 gap-2">
                <a href="{{ route('login') }}" class="py-2.5 px-3 rounded-xl border border-stone-200 text-stone-800 text-center text-xs font-bold hover:bg-stone-50 transition flex items-center justify-center">
                    Masuk
                </a>
                <a href="{{ route('register') }}" class="py-2.5 px-3 rounded-xl bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-center text-xs font-bold transition shadow-soft flex items-center justify-center gap-1.5">
                    <span>Daftar Sekarang</span>
                    <i data-lucide="arrow-right" class="w-3.5 h-3.5"></i>
                </a>
            </div>
        @endauth
    </div>
</div>

<script>
    (function () {
        const drawer = document.getElementById('landing-mobile-drawer');
        const backdrop = document.getElementById('landing-mobile-backdrop');
        const menuBtn = document.getElementById('landing-mobile-menu-btn');

        window.openLandingMobileMenu = function () {
            if (!drawer || !menuBtn) return;
            menuBtn.classList.add('is-active');
            backdrop?.classList.add('is-active');
            drawer.classList.remove('hidden');
            requestAnimationFrame(() => {
                drawer.classList.remove('-translate-y-4', 'opacity-0');
                drawer.classList.add('translate-y-0', 'opacity-100');
            });
            document.body.classList.add('overflow-hidden', 'lg:overflow-auto');
        };

        window.closeLandingMobileMenu = function () {
            if (!drawer || !menuBtn) return;
            menuBtn.classList.remove('is-active');
            backdrop?.classList.remove('is-active');
            drawer.classList.remove('translate-y-0', 'opacity-100');
            drawer.classList.add('-translate-y-4', 'opacity-0');
            setTimeout(() => {
                drawer.classList.add('hidden');
            }, 350);
            document.body.classList.remove('overflow-hidden', 'lg:overflow-auto');
        };

        window.toggleLandingMobileMenu = function () {
            if (!drawer || !menuBtn) return;
            const isOpen = !drawer.classList.contains('hidden');
            if (isOpen) {
                window.closeLandingMobileMenu();
            } else {
                window.openLandingMobileMenu();
            }
        };

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                window.closeLandingMobileMenu();
            }
        });

        window.addEventListener('resize', () => {
            if (window.innerWidth >= 1024) {
                window.closeLandingMobileMenu();
            }
        });
    })();
</script>
