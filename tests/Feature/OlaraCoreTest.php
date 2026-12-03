<?php

use App\Models\MarketplaceProduct;
use App\Models\Reward;
use App\Models\User;
use Database\Seeders\OlaraDatabaseSeeder;
use Illuminate\Support\Facades\Http;

beforeEach(function () {
    $this->seed(OlaraDatabaseSeeder::class);
    $this->user = User::where('email', 'zidan@olara.id')->first();
});

test('landing page renders successfully with softly theme and features', function () {
    $response = $this->get(route('landing'));

    $response->assertStatus(200);
    $response->assertSee('OLARA');
    $response->assertSee('Ubah sampah harian jadi berkah');
    $response->assertSee('Kamera AI Pintar');
    $response->assertSee('Marketplace B2B');
    $response->assertSee(route('pricing.index'), false);
    $response->assertSee(route('faq.index'), false);
    $response->assertDontSee('Pilih Paket');
    $response->assertDontSee('Tanya Jawab Populer');
});

test('pricing and faq pages are publicly accessible standalone pages', function () {
    $pricingResponse = $this->get(route('pricing.index'));
    $pricingResponse->assertStatus(200);
    $pricingResponse->assertSee('Pilih Paket');
    $pricingResponse->assertSee('Olara Dasar');
    $pricingResponse->assertSee('Olara Premium');
    $pricingResponse->assertSee('Rp 39.000');

    $faqResponse = $this->get(route('faq.index'));
    $faqResponse->assertStatus(200);
    $faqResponse->assertSee('Tanya Jawab Populer');
    $faqResponse->assertSee('Bagaimana cara kerja penjemputan sampah?');
    $faqResponse->assertSee('500 Poin bisa ditukar');
});

test('guest can view login and register pages', function () {
    $loginResponse = $this->get(route('login'));
    $loginResponse->assertStatus(200);
    $loginResponse->assertSee('Masuk ke Akun OLARA');

    $registerResponse = $this->get(route('register'));
    $registerResponse->assertStatus(200);
    $registerResponse->assertSee('Buat Akun Baru');
});

test('demo login sets session and redirects to dashboard', function () {
    $response = $this->get(route('demo.login'));

    $response->assertRedirect(route('home'));
    $this->assertAuthenticated();
});

test('dashboard page renders successfully with new layout', function () {
    $response = $this->actingAs($this->user)->get(route('home'));

    $response->assertStatus(200);
});

test('new user registration automatically receives 10 eco-points welcome bonus and clean empty history', function () {
    $email = 'pengguna.baru@olara.id';

    $response = $this->post(route('register.submit'), [
        'first_name' => 'Pengguna',
        'last_name' => 'Baru',
        'origin' => 'Jakarta Selatan',
        'email' => $email,
        'password' => 'password123',
    ]);

    $response->assertRedirect(route('home'));

    $newUser = User::where('email', $email)->first();
    expect($newUser)->not->toBeNull();
    expect($newUser->eco_points)->toBe(10);
    expect($newUser->pointTransactions()->count())->toBe(0);
    expect($newUser->wasteAnalyses()->count())->toBe(0);
    expect($newUser->pickupRequests()->count())->toBe(0);

    // Verify dashboard renders with 0.0 metrics and empty history messages
    $dashboardResponse = $this->actingAs($newUser)->get(route('home'));
    $dashboardResponse->assertStatus(200);
    $dashboardResponse->assertViewHas('totalWasteManaged', 0.0);
    $dashboardResponse->assertViewHas('totalCo2Avoided', 0.0);
    $dashboardResponse->assertViewHas('treesEquivalent', 0.0);
    $dashboardResponse->assertSee('Belum ada riwayat scan sampah');
    $dashboardResponse->assertSee('Belum ada transaksi poin terbaru');
});

test('ai scanner page renders and can record waste analysis with scale photo bonus', function () {
    $initialPoints = $this->user->eco_points;

    $response = $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_name' => 'Plastik Botol Minuman PET',
        'category' => 'Plastik',
        'confidence_rate' => 98,
        'contamination_rate' => 4,
        'estimated_price_per_kg' => 4800,
        'weight_kg' => 10.0,
        'has_scale_photo' => 1,
        'recommendation' => 'Kondisi sangat bersih.',
        'action_type' => 'save',
    ]);

    $response->assertRedirect(route('scanner.index'));

    // Check bonus awarded (10 Eco-Points)
    $this->user->refresh();
    expect($this->user->eco_points)->toBe($initialPoints + 10);
});

test('pickup request booking creates tracking code and transparent pricing', function () {
    $response = $this->actingAs($this->user)->post(route('pickup.store'), [
        'categories' => ['Plastik', 'Kertas/Kardus'],
        'scheduled_date' => now()->addDay()->format('Y-m-d'),
        'scheduled_slot' => 'pagi',
        'address' => 'Jl. Sudirman No. 12, Jakarta Pusat',
        'notes' => 'Tolong telepon sebelum sampai',
        'estimated_weight' => 12.0,
        'distance_km' => 3.0,
    ]);

    $response->assertRedirect();
    $pickup = $this->user->pickupRequests()->latest()->first();
    expect($pickup)->not->toBeNull();
    expect($pickup->status)->toBe('confirmed');
    expect($pickup->pickup_code)->toStartWith('PKP-');
});

test('dropoff directory page renders with interactive map data', function () {
    $response = $this->actingAs($this->user)->get(route('dropoff.index'));

    $response->assertStatus(200);
    $response->assertSee('Bank Sampah Mandiri Berseri');
    $response->assertSee('Mitra Resmi');
});

test('rewards redemption deducts points and generates unique code', function () {
    $reward = Reward::where('points_required', 250)->first();
    expect($reward)->not->toBeNull();

    $initialPoints = $this->user->eco_points;

    $response = $this->actingAs($this->user)->post(route('rewards.redeem', $reward->id));
    $response->assertRedirect(route('rewards.index'));

    $this->user->refresh();
    expect($this->user->eco_points)->toBe($initialPoints - 250);

    $redemption = $this->user->rewardRedemptions()->where('reward_id', $reward->id)->latest()->first();
    expect($redemption)->not->toBeNull();
    expect($redemption->redemption_code)->not->toBeEmpty();
});

test('analytics page renders ecological impact and carbon calculations', function () {
    $response = $this->actingAs($this->user)->get(route('analytics.index'));

    $response->assertStatus(200);
    $response->assertSee('Laporan Dampak Ekologis');
    $response->assertSee('kg CO₂e');
});

test('marketplace overview and product detail are publicly accessible standalone pages', function () {
    $landingResponse = $this->get(route('landing'));
    $landingResponse->assertSee(route('marketplace.index'), false);

    $overviewResponse = $this->get(route('marketplace.index'));
    $overviewResponse->assertSee('Bahan Baku Daur Ulang');
    $overviewResponse->assertSee('Filters');
    $overviewResponse->assertSee('Kategori Material');
    $overviewResponse->assertSee('PET Flakes Bening Grade A (Hot Washed)');
    $overviewResponse->assertSee('/assets/img/marketplace/pet-flakes.jpg', false);

    $product = MarketplaceProduct::first();
    $detailResponse = $this->get(route('marketplace.show', $product));
    $detailResponse->assertSee($product->name);
    $detailResponse->assertSee('/assets/img/marketplace/pet-flakes.jpg', false);
    $detailResponse->assertSee('Deskripsi &amp; Spesifikasi Produk', false);
    $detailResponse->assertSee('Masuk untuk Checkout');

    $guestCheckoutResponse = $this->post(route('marketplace.checkout'), [
        'product_id' => $product->id,
        'quantity_kg' => $product->min_order_kg,
        'shipping_address' => 'Cikarang',
    ]);
    $guestCheckoutResponse->assertRedirect(route('login'));
});

test('marketplace filters products by multiple categories, legacy category, price ranges, and search', function () {
    $multiCategoryResponse = $this->actingAs($this->user)->get(route('marketplace.index', [
        'categories' => ['Plastik', 'Logam'],
    ]));

    $multiCategoryResponse->assertSee('PET Flakes Bening Grade A (Hot Washed)');
    $multiCategoryResponse->assertSee('Ingot Aluminium Remelted 99% Kemurnian');
    $multiCategoryResponse->assertDontSee('Bubur Kertas Putih Daur Ulang (De-inked Pulp)');

    $legacyCategoryResponse = $this->actingAs($this->user)->get(route('marketplace.index', [
        'category' => 'Tekstil',
    ]));

    $legacyCategoryResponse->assertSee('Kain Perca Katun Sortir Warna Konveksi');
    $legacyCategoryResponse->assertDontSee('PET Flakes Bening Grade A (Hot Washed)');

    $priceFilteredResponse = $this->actingAs($this->user)->get(route('marketplace.index', [
        'price_ranges' => ['above_15k'],
    ]));

    $priceFilteredResponse->assertSee('Ingot Aluminium Remelted 99% Kemurnian');
    $priceFilteredResponse->assertDontSee('PET Flakes Bening Grade A (Hot Washed)');

    $searchResponse = $this->actingAs($this->user)->get(route('marketplace.index', [
        'search' => 'KARDUS',
    ]));

    $searchResponse->assertSee('Kardus Press Gelombang Bale (Grade OCC Premium)');
    $searchResponse->assertDontSee('Ingot Aluminium Remelted 99% Kemurnian');

    $emptyResponse = $this->actingAs($this->user)->get(route('marketplace.index', [
        'search' => 'material-tidak-ada',
    ]));

    $emptyResponse->assertSee('Tidak ada bahan baku yang cocok');
});

test('marketplace allows order checkout with 10 percent PPN and generates order number', function () {
    Http::fake([
        'https://app.sandbox.midtrans.com/snap/v1/transactions' => Http::response(['token' => 'snap-core-test'], 200),
    ]);

    $product = MarketplaceProduct::first();
    expect($product)->not->toBeNull();

    $response = $this->actingAs($this->user)->post(route('marketplace.checkout'), [
        'product_id' => $product->id,
        'quantity_kg' => $product->min_order_kg,
        'shipping_address' => 'Gudang PT Maju Bersama, Kawasan Pulogadung, Jakarta Timur',
        'payment_method' => 'Midtrans Gateway',
    ]);

    $order = $this->user->marketplaceOrders()->latest()->first();
    expect($order)->not->toBeNull();
    $response->assertRedirect(route('marketplace.orderDetail', $order->order_number));
    expect((float) $order->ppn_amount)->toBeGreaterThan(0);
    expect($order->order_number)->toStartWith('ORD-');
});

test('membership upgrade switches tier and awards bonus points upon payment confirmation', function () {
    Http::fake([
        'https://app.sandbox.midtrans.com/snap/v1/transactions' => Http::response(['token' => 'mem-core-test'], 200),
    ]);

    expect($this->user->membership_tier)->toBe('lite');

    $response = $this->actingAs($this->user)->post(route('membership.upgrade'), [
        'tier' => 'premium',
    ]);

    $response->assertRedirect(route('membership.index'));

    $memOrder = $this->user->membershipOrders()->latest()->first();
    expect($memOrder)->not->toBeNull();

    // Confirm payment
    $confirmResponse = $this->actingAs($this->user)->post(route('membership.confirm', $memOrder->order_number), [
        'transaction_status' => 'settlement',
    ]);
    $confirmResponse->assertRedirect(route('membership.index'));

    $this->user->refresh();
    expect($this->user->membership_tier)->toBe('premium');
});

test('marketplace orders list page renders and can be filtered by shipping status', function () {
    $response = $this->actingAs($this->user)->get(route('marketplace.orders'));

    $response->assertStatus(200);
    $response->assertSee('Pelacakan Pengiriman');
    $response->assertSee('ORD-202609-001');

    $filterResponse = $this->actingAs($this->user)->get(route('marketplace.orders', ['status' => 'dikirim']));
    $filterResponse->assertStatus(200);
    $filterResponse->assertSee('ORD-202609-001');
});

test('marketplace order tracking detail page displays courier and timeline stepper', function () {
    $order = $this->user->marketplaceOrders()->where('shipping_status', 'dikirim')->first();
    expect($order)->not->toBeNull();

    $response = $this->actingAs($this->user)->get(route('marketplace.orderDetail', $order->order_number));

    $response->assertStatus(200);
    $response->assertSee($order->courier_name);
    $response->assertSee($order->tracking_number);
    $response->assertSee('Konfirmasi Barang Sudah Sampai');
});

test('user can confirm delivery arrival like shopee and completes order', function () {
    $order = $this->user->marketplaceOrders()->where('shipping_status', 'dikirim')->first();
    expect($order)->not->toBeNull();

    $detailUrl = route('marketplace.orderDetail', $order->order_number);
    $response = $this->actingAs($this->user)
        ->from($detailUrl)
        ->post(route('marketplace.confirmDelivery', $order->order_number));

    $response->assertRedirect($detailUrl);
    $response->assertSessionHas('success');

    $order->refresh();
    expect($order->shipping_status)->toBe('selesai');
    expect($order->delivered_at)->not->toBeNull();
    expect($order->completed_at)->not->toBeNull();
});

test('logged out user cannot access dashboard and must login again', function () {
    $response = $this->actingAs($this->user)->post(route('logout'));
    $response->assertRedirect(route('login'));
    $this->assertGuest();

    // Guest accessing protected dashboard is redirected to login
    $guestResponse = $this->get(route('home'));
    $guestResponse->assertRedirect(route('login'));
});
