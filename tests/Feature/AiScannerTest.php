<?php

use App\Http\Controllers\AiScannerController;
use App\Models\User;
use App\Models\WasteAnalysis;
use Database\Seeders\OlaraDatabaseSeeder;
use Illuminate\Support\Facades\Route;

beforeEach(function () {
    $this->seed(OlaraDatabaseSeeder::class);
    $this->user = User::where('email', 'zidan@olara.id')->first();
});

test('guests are redirected from scanner page and save endpoint', function () {
    $this->get(route('scanner.index'))->assertRedirect(route('login'));

    $this->post(route('scanner.save'), [
        'material_id' => 1,
        'material_name' => 'Kardus',
        'category' => 'Kertas',
        'confidence_rate' => 90,
        'contamination_rate' => 5,
        'estimated_price_per_kg' => 1000,
        'weight_kg' => 2.0,
    ])->assertRedirect(route('login'));
});

test('scanner page renders active model version, calibration thresholds, and 54 official materials', function () {
    $response = $this->actingAs($this->user)->get(route('scanner.index'));

    $response->assertStatus(200);
    $response->assertSee('olara-waste-v1.0.0-option-a');
    $response->assertSee('/js/olara-scanner.js', false);
    $response->assertSee('"high":0.7', false);
    $response->assertSee('"medium":0.45', false);
    $response->assertViewHas('aiConfig', fn (array $cfg): bool => ($cfg['active_version'] ?? '') === 'olara-waste-v1.0.0-option-a'
        && ($cfg['model']['model_url'] ?? '') === '/models/olara-waste-model/model.json'
        && ($cfg['thresholds']['high'] ?? 0) === 0.7
        && ($cfg['thresholds']['medium'] ?? 0) === 0.45);
    $response->assertViewHas('wasteMaterials', fn (array $materials): bool => count($materials) === 54);
});

test('save analysis overrides tampered client price and category using official material_id', function () {
    $initialPoints = $this->user->eco_points;
    $kardus = AiScannerController::findOfficialMaterial(1);
    expect($kardus)->not->toBeNull();

    $response = $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_id' => 1,
        'material_name' => 'Tabung Gas Palsu',
        'category' => 'Logam & Khusus',
        'confidence_rate' => 92,
        'contamination_rate' => 99,
        'estimated_price_per_kg' => 150000,
        'weight_kg' => 3.0,
        'has_scale_photo' => 1,
        'recommendation' => 'Lipat rapi.',
        'action_type' => 'save',
        'submission_token' => 'tok-tamper-001',
    ]);

    $response->assertRedirect(route('scanner.index'));
    $response->assertSessionHas('success');

    $analysis = WasteAnalysis::latest('id')->first();
    expect($analysis)->not->toBeNull();
    expect($analysis->material_name)->toBe('Kardus');
    expect($analysis->category)->toBe('Kertas');
    expect((float) $analysis->estimated_price_per_kg)->toBe(1000.0);
    expect((float) $analysis->total_estimated_value)->toBe(3000.0);
    expect($analysis->contamination_rate)->toBe(5);
    expect($analysis->confidence_rate)->toBe(92);
    expect($analysis->has_scale_photo)->toBeTrue();

    $this->user->refresh();
    expect($this->user->eco_points)->toBe($initialPoints + 10);
});

test('save analysis preserves legacy backward compatibility without material_id and strips html tags', function () {
    $initialPoints = $this->user->eco_points;

    $response = $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_name' => '<script>alert(1)</script>Plastik Custom',
        'category' => 'Plastik',
        'confidence_rate' => 88,
        'contamination_rate' => 10,
        'estimated_price_per_kg' => 2500,
        'weight_kg' => 2.0,
        'recommendation' => '<b>Bersih</b> tanpa tutup',
        'action_type' => 'save',
    ]);

    $response->assertRedirect(route('scanner.index'));

    $analysis = WasteAnalysis::latest('id')->first();
    expect($analysis->material_name)->toBe('alert(1)Plastik Custom');
    expect($analysis->recommendation)->toBe('Bersih tanpa tutup');
    expect((float) $analysis->total_estimated_value)->toBe(5000.0);

    $this->user->refresh();
    expect($this->user->eco_points)->toBe($initialPoints + 10);
});

test('save analysis validation rejects invalid inputs', function (array $override, string $errorKey) {
    $payload = array_merge([
        'material_id' => 1,
        'material_name' => 'Kardus',
        'category' => 'Kertas',
        'confidence_rate' => 90,
        'contamination_rate' => 5,
        'estimated_price_per_kg' => 1000,
        'weight_kg' => 2.0,
        'action_type' => 'save',
    ], $override);

    $response = $this->actingAs($this->user)
        ->from(route('scanner.index'))
        ->post(route('scanner.save'), $payload);

    $response->assertRedirect(route('scanner.index'));
    $response->assertSessionHasErrors($errorKey);
})->with([
    'unknown material_id' => [['material_id' => 999], 'material_id'],
    'confidence over 100' => [['confidence_rate' => 120], 'confidence_rate'],
    'negative confidence' => [['confidence_rate' => -5], 'confidence_rate'],
    'weight too small' => [['weight_kg' => 0.01], 'weight_kg'],
    'invalid category' => [['category' => 'InvalidCategory'], 'category'],
    'invalid action_type' => [['action_type' => 'hack'], 'action_type'],
    'excessive price' => [['material_id' => null, 'estimated_price_per_kg' => 9999999], 'estimated_price_per_kg'],
]);

test('duplicate submission_token prevents double analysis creation and double eco-points', function () {
    $initialPoints = $this->user->eco_points;
    $initialCount = $this->user->wasteAnalyses()->count();

    $payload = [
        'material_id' => 24,
        'material_name' => 'Beling / Kaca',
        'category' => 'Kaca',
        'confidence_rate' => 95,
        'contamination_rate' => 5,
        'estimated_price_per_kg' => 150,
        'weight_kg' => 4.0,
        'action_type' => 'save',
        'submission_token' => 'unique-dedup-token-123',
    ];

    $this->actingAs($this->user)->post(route('scanner.save'), $payload)->assertRedirect(route('scanner.index'));
    $this->actingAs($this->user)->post(route('scanner.save'), $payload)->assertRedirect(route('scanner.index'));

    $this->user->refresh();
    expect($this->user->wasteAnalyses()->count())->toBe($initialCount + 1);
    expect($this->user->eco_points)->toBe($initialPoints + 10);
});

test('save analysis supports pickup and dropoff redirects with authoritative category', function () {
    $pickupResp = $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_id' => 13,
        'material_name' => 'Pet Bening',
        'category' => 'Logam', // tampered
        'confidence_rate' => 86,
        'contamination_rate' => 3,
        'estimated_price_per_kg' => 3000,
        'weight_kg' => 5.0,
        'action_type' => 'pickup',
    ]);
    $pickupResp->assertRedirect(route('pickup.index', ['category' => 'Plastik', 'weight' => 5]));

    $dropoffResp = $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_id' => 9,
        'material_name' => 'Alma Kaleng',
        'category' => 'Logam',
        'confidence_rate' => 91,
        'contamination_rate' => 2,
        'estimated_price_per_kg' => 7000,
        'weight_kg' => 2.5,
        'action_type' => 'dropoff',
    ]);
    $dropoffResp->assertRedirect(route('dropoff.index', ['category' => 'Logam']));
});

test('dashboard displays saved scanner analysis in history', function () {
    $this->actingAs($this->user)->post(route('scanner.save'), [
        'material_id' => 24,
        'material_name' => 'Beling / Kaca',
        'category' => 'Kaca',
        'confidence_rate' => 94,
        'contamination_rate' => 5,
        'estimated_price_per_kg' => 150,
        'weight_kg' => 6.0,
        'action_type' => 'save',
    ])->assertRedirect(route('scanner.index'));

    $dashboard = $this->actingAs($this->user)->get(route('home'));
    $dashboard->assertStatus(200);
    $dashboard->assertSee('Beling / Kaca');
});

test('switching active model version config reflects rollback model on scanner page', function () {
    config()->set('ai.active_version', 'legacy_mobilenet_coco');

    $response = $this->actingAs($this->user)->get(route('scanner.index'));
    $response->assertStatus(200);
    $response->assertSee('legacy_mobilenet_coco');
    $response->assertSee('"type":"legacy_cdn"', false);
});

test('exception handler suppresses debug internals when app debug is false and preserves http exceptions', function () {
    Route::get('/_test/crash-check', function () {
        throw new RuntimeException('SECRET_INTERNAL_TRACE');
    });
    Route::get('/_test/forbidden-check', function () {
        abort(403, 'Forbidden test');
    });

    config()->set('app.debug', false);

    $crash = $this->get('/_test/crash-check');
    $crash->assertStatus(500);
    $crash->assertDontSee('SECRET_INTERNAL_TRACE');
    $crash->assertDontSee('Session ID:');

    $forbidden = $this->get('/_test/forbidden-check');
    $forbidden->assertStatus(403);
});
