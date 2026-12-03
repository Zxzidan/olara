<?php

use App\Models\MarketplaceOrder;
use App\Models\MarketplaceProduct;
use App\Models\User;
use Database\Seeders\OlaraDatabaseSeeder;

beforeEach(function () {
    $this->seed(OlaraDatabaseSeeder::class);
    $this->user = User::where('email', 'zidan@olara.id')->first();
});

test('public pages exclude global map, chart, and midtrans scripts while loading navigation enhancer', function () {
    foreach (['landing', 'pricing.index', 'faq.index', 'marketplace.index'] as $routeName) {
        $response = $this->get(route($routeName));

        $response->assertStatus(200);
        $response->assertSee('js/olara-nav.js', false);
        $response->assertSee('lucide@0.469.0', false);
        $response->assertDontSee('leaflet@1.9.4', false);
        $response->assertDontSee('chart.js', false);
        $response->assertDontSee('snap.js', false);
    }
});

test('authenticated pages scope leaflet, chartjs, and midtrans snap to required routes only', function () {
    $dashboard = $this->actingAs($this->user)->get(route('home'));
    $dashboard->assertStatus(200);
    $dashboard->assertSee('js/olara-nav.js', false);
    $dashboard->assertSee('lucide@0.469.0', false);
    $dashboard->assertDontSee('leaflet@1.9.4', false);
    $dashboard->assertDontSee('chart.js', false);
    $dashboard->assertDontSee('snap.js', false);

    $dropoff = $this->actingAs($this->user)->get(route('dropoff.index'));
    $dropoff->assertStatus(200);
    $dropoff->assertSee('leaflet@1.9.4/dist/leaflet.css', false);
    $dropoff->assertSee('leaflet@1.9.4/dist/leaflet.js', false);
    $dropoff->assertDontSee('chart.js', false);
    $dropoff->assertDontSee('snap.js', false);

    $analytics = $this->actingAs($this->user)->get(route('analytics.index'));
    $analytics->assertStatus(200);
    $analytics->assertSee('chart.js@4.4.7', false);
    $analytics->assertDontSee('leaflet@1.9.4', false);
    $analytics->assertDontSee('snap.js', false);

    $membership = $this->actingAs($this->user)->get(route('membership.index'));
    $membership->assertStatus(200);
    $membership->assertSee('snap.js', false);
    $membership->assertDontSee('leaflet@1.9.4', false);
    $membership->assertDontSee('chart.js', false);
});

test('marketplace index, orders status counts, and profile stats preserve exact behavior after query optimization', function () {
    $expectedProductCount = MarketplaceProduct::count();

    $marketplaceResponse = $this->actingAs($this->user)->get(route('marketplace.index'));
    $marketplaceResponse->assertStatus(200);
    $marketplaceResponse->assertViewHas('products', fn ($products) => $products->count() === $expectedProductCount);
    $marketplaceResponse->assertSee('snap.js', false);

    $ordersResponse = $this->actingAs($this->user)->get(route('marketplace.orders'));
    $ordersResponse->assertStatus(200);
    $ordersResponse->assertViewHas('counts', function (array $counts): bool {
        $all = MarketplaceOrder::where('user_id', $this->user->id)->count();
        $diproses = MarketplaceOrder::where('user_id', $this->user->id)->where('shipping_status', 'diproses')->count();

        return $counts['all'] === $all && $counts['diproses'] === $diproses;
    });

    $profileResponse = $this->actingAs($this->user)->get(route('profile.edit'));
    $profileResponse->assertStatus(200);
    $profileResponse->assertViewHas('stats', function (array $stats): bool {
        return $stats['total_pickups'] === $this->user->pickupRequests()->count()
            && $stats['total_scans'] === $this->user->wasteAnalyses()->count()
            && $stats['total_orders'] === $this->user->marketplaceOrders()->count();
    });
});
