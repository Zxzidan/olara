<?php

namespace App\Http\Requests;

use App\Http\Controllers\AiScannerController;
use Illuminate\Contracts\Validation\ValidationRule;
use Illuminate\Foundation\Http\FormRequest;
use Illuminate\Validation\Rule;

class StoreWasteAnalysisRequest extends FormRequest
{
    /**
     * Determine if the user is authorized to make this request.
     */
    public function authorize(): bool
    {
        return $this->user() !== null;
    }

    /**
     * Get the validation rules that apply to the request.
     *
     * @return array<string, ValidationRule|array<mixed>|string>
     */
    public function rules(): array
    {
        return [
            'material_id' => ['nullable', 'integer', Rule::in(AiScannerController::getOfficialMaterialIds())],
            'material_name' => ['required', 'string', 'max:120'],
            'category' => ['required', 'string', Rule::in(AiScannerController::getAllowedCategories())],
            'confidence_rate' => ['required', 'integer', 'min:0', 'max:100'],
            'contamination_rate' => ['required', 'integer', 'min:0', 'max:100'],
            'estimated_price_per_kg' => ['required', 'numeric', 'min:0', 'max:150000'],
            'weight_kg' => ['required', 'numeric', 'min:0.1', 'max:10000'],
            'has_scale_photo' => ['nullable', 'boolean'],
            'recommendation' => ['nullable', 'string', 'max:500'],
            'action_type' => ['nullable', 'string', Rule::in(['save', 'pickup', 'dropoff'])],
            'submission_token' => ['nullable', 'string', 'max:64'],
        ];
    }
}
