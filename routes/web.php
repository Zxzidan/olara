<?php

use App\Http\Controllers\AiScannerController;
use App\Http\Controllers\AnalyticsController;
use App\Http\Controllers\AuthController;
use App\Http\Controllers\DropoffController;
use App\Http\Controllers\HomeController;
use App\Http\Controllers\LandingController;
use App\Http\Controllers\MarketplaceController;
use App\Http\Controllers\MembershipController;
use App\Http\Controllers\MidtransWebhookController;
use App\Http\Controllers\PickupController;
use App\Http\Controllers\ProfileController;
use App\Http\Controllers\RewardController;
use Illuminate\Support\Facades\Route;

// 1. Landing Page & Public Standalone Pages
Route::get('/', [LandingController::class, 'index'])->name('landing');
Route::get('/marketplace', [MarketplaceController::class, 'index'])->name('marketplace.index');
Route::get('/marketplace/product/{product}', [MarketplaceController::class, 'show'])->name('marketplace.show');
Route::get('/harga', [LandingController::class, 'pricing'])->name('pricing.index');
Route::get('/faq', [LandingController::class, 'faq'])->name('faq.index');

// 2. Authentication Routes
Route::get('/login', [AuthController::class, 'showLogin'])->name('login');
Route::get('/register', [AuthController::class, 'showRegister'])->name('register');
Route::post('/login', [AuthController::class, 'login'])->name('login.submit');
Route::post('/register', [AuthController::class, 'register'])->name('register.submit');
Route::post('/logout', [AuthController::class, 'logout'])->name('logout');
Route::get('/demo-login', [AuthController::class, 'demoLogin'])->name('demo.login');

// 3. Midtrans Payment Webhook (Publicly Accessible, Signature Verified)
Route::post('/api/midtrans/notification', [MidtransWebhookController::class, 'handleNotification'])->name('midtrans.notification');

// 4. Protected Application Routes (User Must Login to Access)
Route::middleware('auth')->group(function () {
    // Dashboard
    Route::get('/dashboard', [HomeController::class, 'index'])->name('home');

    // AI Waste Recognition Camera
    Route::get('/scan', [AiScannerController::class, 'index'])->name('scanner.index');
    Route::post('/scan/save', [AiScannerController::class, 'saveAnalysis'])
        ->middleware('throttle:30,1')
        ->name('scanner.save');

    // On-Demand Pickup Service
    Route::get('/pickup', [PickupController::class, 'index'])->name('pickup.index');
    Route::post('/pickup', [PickupController::class, 'store'])->name('pickup.store');
    Route::get('/pickup/{code}', [PickupController::class, 'show'])->name('pickup.show');
    Route::get('/pickup/{code}/snap-token', [PickupController::class, 'getSnapToken'])->name('pickup.snapToken');
    Route::post('/pickup/{code}/mark-paid', [PickupController::class, 'markPaid'])->name('pickup.markPaid');

    // Drop-off Map & Directory
    Route::get('/dropoff', [DropoffController::class, 'index'])->name('dropoff.index');

    // Rewards Wallet & Redemptions
    Route::get('/rewards', [RewardController::class, 'index'])->name('rewards.index');
    Route::post('/rewards/{id}/redeem', [RewardController::class, 'redeem'])->name('rewards.redeem');

    // Ecological Impact & Carbon Analytics
    Route::get('/analytics', [AnalyticsController::class, 'index'])->name('analytics.index');

    // Recycled Materials Marketplace (Authenticated Checkout & Orders)
    Route::get('/marketplace/orders', [MarketplaceController::class, 'orders'])->name('marketplace.orders');
    Route::post('/marketplace/checkout', [MarketplaceController::class, 'checkout'])->name('marketplace.checkout');
    Route::get('/marketplace/order/{orderNumber}', [MarketplaceController::class, 'orderDetail'])->name('marketplace.orderDetail');
    Route::get('/marketplace/order/{orderNumber}/snap-token', [MarketplaceController::class, 'getSnapToken'])->name('marketplace.snapToken');
    Route::post('/marketplace/order/{orderNumber}/mark-paid', [MarketplaceController::class, 'markAsPaid'])->name('marketplace.markPaid');
    Route::post('/marketplace/order/{orderNumber}/confirm', [MarketplaceController::class, 'confirmDelivery'])->name('marketplace.confirmDelivery');
    Route::post('/marketplace/order/{orderNumber}/status', [MarketplaceController::class, 'updateShippingStatus'])->name('marketplace.updateStatus');

    // Membership Plans
    Route::get('/membership', [MembershipController::class, 'index'])->name('membership.index');
    Route::post('/membership/upgrade', [MembershipController::class, 'upgrade'])->name('membership.upgrade');
    Route::post('/membership/confirm/{orderNumber}', [MembershipController::class, 'confirmPayment'])->name('membership.confirm');

    // Profile & Account Settings
    Route::get('/profile', [ProfileController::class, 'edit'])->name('profile.edit');
    Route::put('/profile', [ProfileController::class, 'update'])->name('profile.update');
    Route::put('/profile/password', [ProfileController::class, 'updatePassword'])->name('profile.password');
});
