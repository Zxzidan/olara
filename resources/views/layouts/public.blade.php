<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="{{ csrf_token() }}">
    <meta name="olara-layout" content="public">
    <title>@yield('title', 'OLARA — Olah Kembali, Jaga Bumi')</title>

    <!-- Google Fonts: Plus Jakarta Sans, Outfit, Reenie Beanie -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Reenie+Beanie&display=swap" rel="stylesheet">

    <link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>

    <!-- Tailwind & Vite Assets -->
    @vite(['resources/css/app.css', 'resources/js/app.js'])

    <!-- Lucide Icons (pinned + deferred) -->
    <script defer src="https://cdn.jsdelivr.net/npm/lucide@0.469.0/dist/umd/lucide.min.js"></script>
    <script defer src="{{ asset('js/olara-nav.js') }}"></script>

    @stack('head')
    @stack('styles')
</head>
<body class="font-sans antialiased bg-[#FDFCF8] text-[#292524] min-h-screen flex flex-col">
    <!-- Subtle Analog Grain Overlay -->
    <div class="grain-overlay" aria-hidden="true"></div>

    @include('partials.public-navbar')

    <!-- Main Page Content -->
    <main id="public-main-content" class="flex-1 relative z-10 pt-20 sm:pt-24">
        @yield('content')
    </main>

    <!-- Bright Clean OLARA Public Footer -->
    <footer class="bg-white border-t border-stone-200/70 mt-14 relative z-10">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 sm:py-12">
            <div class="grid grid-cols-1 md:grid-cols-12 gap-8 items-start">
                <div class="md:col-span-5 space-y-3">
                    <div class="flex items-center gap-2.5">
                        <img src="{{ asset('assets/img/LOGO ORALA.png') }}" alt="Logo OLARA" class="h-8 w-auto object-contain" loading="lazy" decoding="async" />
                        <span class="text-xs font-bold text-[#168A5B] bg-[#E8EFE8] border border-[#C8D7C8] px-2.5 py-0.5 rounded-full">
                            Sirkular Bumi
                        </span>
                    </div>
                    <p class="text-xs text-[#78716C] leading-relaxed max-w-sm">
                        Ekosistem pengelolaan sampah cerdas, penjemputan terjadwal, dan marketplace bahan baku daur ulang terverifikasi di Indonesia.
                    </p>
                    <form action="{{ route('marketplace.index') }}" method="GET" class="flex items-center max-w-sm bg-[#FDFCF8] border border-stone-200 rounded-full p-1 shadow-inner">
                        <input
                            type="text"
                            name="search"
                            placeholder="Cari material daur ulang di marketplace..."
                            class="flex-1 bg-transparent px-3.5 py-1.5 text-xs text-[#292524] placeholder:text-stone-400 focus:outline-none"
                        />
                        <button type="submit" class="px-4 py-1.5 rounded-full bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-xs font-bold transition cursor-pointer">
                            Cari
                        </button>
                    </form>
                </div>

                <div class="md:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-6 text-xs">
                    <div class="space-y-2.5">
                        <h4 class="font-outfit font-bold text-sm text-[#292524]">Halaman Utama</h4>
                        <ul class="space-y-1.5 text-[#78716C]">
                            <li><a href="{{ route('landing') }}" class="hover:text-[#cb3930] transition">Beranda</a></li>
                            <li><a href="{{ route('landing') }}#fitur" class="hover:text-[#cb3930] transition">Fitur</a></li>
                            <li><a href="{{ route('marketplace.index') }}" class="hover:text-[#cb3930] transition">Marketplace B2B</a></li>
                            <li><a href="{{ route('pricing.index') }}" class="hover:text-[#cb3930] transition">Paket &amp; Harga</a></li>
                            <li><a href="{{ route('faq.index') }}" class="hover:text-[#cb3930] transition">FAQ</a></li>
                        </ul>
                    </div>

                    <div class="space-y-2.5">
                        <h4 class="font-outfit font-bold text-sm text-[#292524]">Layanan Pintar</h4>
                        <ul class="space-y-1.5 text-[#78716C]">
                            <li><a href="{{ route('scanner.index') }}" data-no-pjax class="hover:text-[#cb3930] transition">Scan AI Sampah</a></li>
                            <li><a href="{{ route('pickup.index') }}" data-no-pjax class="hover:text-[#cb3930] transition">Jemput Sampah</a></li>
                            <li><a href="{{ route('dropoff.index') }}" data-no-pjax class="hover:text-[#cb3930] transition">Peta Mitra</a></li>
                            <li><a href="{{ route('rewards.index') }}" data-no-pjax class="hover:text-[#cb3930] transition">Tukar Eco-Points</a></li>
                        </ul>
                    </div>

                    <div class="space-y-2.5">
                        <h4 class="font-outfit font-bold text-sm text-[#292524]">Transaksi &amp; Akun</h4>
                        <ul class="space-y-1.5 text-[#78716C]">
                            @auth
                                <li><a href="{{ route('home') }}" class="hover:text-[#cb3930] transition">Dashboard Pengguna</a></li>
                                <li><a href="{{ route('marketplace.orders') }}" class="hover:text-[#cb3930] transition">Pelacakan Pesanan</a></li>
                                <li><a href="{{ route('membership.index') }}" class="hover:text-[#cb3930] transition">Status Membership</a></li>
                            @else
                                <li><a href="{{ route('login') }}" class="hover:text-[#cb3930] transition">Masuk Akun</a></li>
                                <li><a href="{{ route('register') }}" class="hover:text-[#cb3930] transition">Daftar Akun</a></li>
                                <li><a href="{{ route('demo.login') }}" class="hover:text-[#cb3930] transition">Coba Akun Demo</a></li>
                            @endauth
                        </ul>
                    </div>
                </div>
            </div>

            <div class="mt-8 pt-6 border-t border-stone-200/70 flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] text-[#78716C]">
                <span>&copy; {{ date('Y') }} PT Olara Ekosistem Digital. Seluruh hak cipta dilindungi.</span>
                <span>Ekosistem Sirkular &amp; Marketplace Material B2B</span>
            </div>
        </div>
    </footer>

    <script>
        (function () {
            function renderPublicIcons() {
                if (window.lucide) {
                    window.lucide.createIcons();
                }
            }
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', renderPublicIcons);
            } else {
                renderPublicIcons();
            }
        })();
    </script>

    <div id="olara-page-scripts">
        @stack('scripts')
    </div>
</body>
</html>
