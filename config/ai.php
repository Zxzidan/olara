<?php

return [
    'active_version' => env('OLARA_AI_MODEL_VERSION', 'olara-waste-v1.0.0-option-a'),

    'models' => [
        'olara-waste-v1.0.0-option-a' => [
            'label' => 'OLARA Custom MobileNetV3-Small (Option A)',
            'type' => 'custom_tfjs_graph',
            'model_url' => '/models/olara-waste-model/model.json',
            'metadata_url' => '/models/olara-waste-model/metadata.json',
            'architecture' => 'MobileNetV3Small',
            'input_size' => 224,
            'temperature' => 0.8623,
            'supported_canonical_classes' => 7,
        ],
        'legacy_mobilenet_coco' => [
            'label' => 'Legacy ImageNet MobileNet v2 + COCO-SSD',
            'type' => 'legacy_cdn',
            'model_url' => null,
            'metadata_url' => null,
            'architecture' => 'MobileNetV2_ImageNet',
            'input_size' => 224,
            'temperature' => 1.0,
            'supported_canonical_classes' => 0,
        ],
    ],

    'thresholds' => [
        'high' => (float) env('OLARA_AI_THRESHOLD_HIGH', 0.70),
        'medium' => (float) env('OLARA_AI_THRESHOLD_MEDIUM', 0.45),
    ],

    // Verified in ai/evaluation/coco_crop_benchmark.json:
    // Full-frame direct accuracy 91.43% vs primary crop 85.71% on clean test;
    // hybrid_multi_crop keeps full-frame primary and adds COCO-SSD crops when >= 2 valid boxes exist.
    'coco_crop_strategy' => env('OLARA_AI_COCO_STRATEGY', 'hybrid_multi_crop'),

    'fallback_enabled' => (bool) env('OLARA_AI_FALLBACK_ENABLED', true),

    'max_upload_bytes' => (int) env('OLARA_AI_MAX_UPLOAD_BYTES', 10 * 1024 * 1024),
];
