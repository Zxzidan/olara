@auth
<!-- Purchase & Checkout Drawer Modal -->
<div id="orderModal" class="hidden fixed inset-0 z-50 overflow-y-auto bg-stone-900/40 backdrop-blur-sm flex items-center justify-center p-4">
    <div class="bg-white rounded-3xl max-w-lg w-full p-6 sm:p-8 shadow-2xl relative border border-stone-200/80">
        <button type="button" onclick="closeOrderModal()" class="absolute top-4 right-4 text-stone-400 hover:text-stone-600 p-1.5 rounded-full hover:bg-stone-100 cursor-pointer">
            <i data-lucide="x" class="w-5 h-5"></i>
        </button>

        <div class="border-b border-stone-100 pb-3 mb-4">
            <div class="flex items-center justify-between pr-8">
                <span class="text-[10px] font-bold uppercase tracking-wider text-[#168A5B] bg-[#E8EFE8] px-2.5 py-0.5 rounded-full">
                    Konfirmasi Checkout &amp; Beli
                </span>
                <span class="text-[11px] font-semibold text-[#78716C] flex items-center gap-1">
                    <i data-lucide="shield-check" class="w-3.5 h-3.5 text-[#168A5B]"></i> Midtrans Sandbox
                </span>
            </div>
            <h3 id="modalProductName" class="text-lg font-extrabold text-[#292524] mt-1">PET Flakes Bening</h3>
            <p id="modalProductGrade" class="text-xs text-[#78716C]">Grade A Hot Washed</p>
        </div>

        <form id="checkoutForm" onsubmit="handleCheckoutSubmit(event)" class="space-y-4">
            @csrf
            <input type="hidden" name="product_id" id="modalProductId" value="" />

            <!-- Quantity in KG -->
            <div>
                <label for="modalQtyInput" class="block text-xs font-bold text-[#292524] mb-1.5">
                    Kuantitas Pesanan (kg):
                </label>
                <div class="flex items-center gap-2">
                    <input type="number" name="quantity_kg" id="modalQtyInput" value="50" min="1" required oninput="recalcOrderModal()" class="w-full px-4 py-2.5 rounded-xl border border-stone-200 bg-[#FDFCF8] text-sm font-bold text-[#292524] focus:ring-2 focus:ring-[#FFB7B2] focus:border-[#FFB7B2] focus:outline-none" />
                    <span class="text-xs font-bold text-[#78716C] shrink-0">kg</span>
                </div>
                <span id="modalMinOrderNote" class="text-[11px] text-stone-400 block mt-1">Min. order: 50 kg</span>
            </div>

            <!-- Shipping Address -->
            <div>
                <label for="modalAddress" class="block text-xs font-bold text-[#292524] mb-1.5">Alamat Gudang / Pabrik Pengiriman</label>
                <textarea name="shipping_address" id="modalAddress" rows="2" required class="w-full px-4 py-2 rounded-xl border border-stone-200 bg-[#FDFCF8] text-xs text-[#292524] focus:ring-2 focus:ring-[#FFB7B2] focus:border-[#FFB7B2] focus:outline-none" placeholder="Masukkan alamat pengiriman lengkap armada truk">{{ $user->address ?? 'Gudang Workshop Olara, Kawasan Industri Hijau, Cikarang' }}</textarea>
            </div>

            <!-- Payment Method Gateway -->
            <div>
                <label class="block text-xs font-bold text-[#292524] mb-1.5">Gerbang Pembayaran Resmi</label>
                <div class="p-3 rounded-xl border border-[#C8D7C8] bg-[#E8EFE8]/50 flex items-center justify-between">
                    <div class="flex items-center gap-2.5">
                        <div class="w-8 h-8 rounded-lg bg-[#168A5B] text-white flex items-center justify-center font-black text-xs">
                            M
                        </div>
                        <div>
                            <p class="text-xs font-extrabold text-[#292524]">Midtrans Payment Gateway (Sandbox)</p>
                            <p class="text-[11px] text-[#78716C]">QRIS (GoPay/ShopeePay/OVO), VA BCA/Mandiri/BRI/BNI</p>
                        </div>
                    </div>
                    <input type="hidden" name="payment_method" value="Midtrans Digital Gateway" />
                    <span class="text-[10px] font-extrabold uppercase tracking-wide bg-[#E8EFE8] text-[#168A5B] px-2 py-0.5 rounded">Otomatis</span>
                </div>
            </div>

            <!-- Price Breakdown Calculation (Subtotal, PPN 10%, Shipping, Total) -->
            <div class="p-4 rounded-2xl bg-[#FDFCF8] border border-stone-200/80 space-y-2 text-xs divide-y divide-stone-200">
                <div class="flex items-center justify-between pt-1">
                    <span class="text-[#78716C]">Subtotal Material:</span>
                    <span id="modalSubtotal" class="font-bold text-[#292524] tabular-nums">Rp 575.000</span>
                </div>
                <div class="flex items-center justify-between pt-2">
                    <span class="text-[#78716C]">Pajak PPN 10%:</span>
                    <span id="modalPpn" class="font-bold text-[#292524] tabular-nums">Rp 57.500</span>
                </div>
                <div class="flex items-center justify-between pt-2">
                    <span class="text-[#78716C]">Ongkos Angkut Truk Armada:</span>
                    <span class="font-bold text-[#292524] tabular-nums">Rp 45.000</span>
                </div>
                <div class="flex items-center justify-between pt-2.5 text-sm">
                    <span class="font-extrabold text-[#292524]">Total Pembayaran:</span>
                    <span id="modalGrandTotal" class="font-extrabold text-[#cb3930] tabular-nums">Rp 677.500</span>
                </div>
            </div>

            <!-- Generated Order Number Preview Alert -->
            <div id="orderStatusBox" class="hidden p-3 rounded-xl bg-[#E8EFE8] border border-[#C8D7C8] text-xs text-[#292524] font-semibold flex items-center gap-2">
                <i data-lucide="check-circle-2" class="w-4 h-4 text-[#168A5B] shrink-0 animate-spin"></i>
                <span id="orderStatusMessage">Men-generate nomor order dan menghubungkan ke Midtrans...</span>
            </div>

            <button type="submit" id="btnCheckoutSubmit" class="w-full py-3.5 px-4 rounded-xl bg-[#FFB7B2] hover:bg-[#FF9E98] text-[#292524] text-sm font-extrabold shadow-soft hover:scale-[1.01] active:scale-[0.99] transition flex items-center justify-center gap-2 cursor-pointer">
                <i data-lucide="zap" class="w-4 h-4 text-[#cb3930]"></i>
                <span id="btnCheckoutText">Beli Sekarang &amp; Generate Order</span>
            </button>
            <p class="text-[11px] text-center text-stone-400">
                Mengklik tombol di atas akan langsung menerbitkan nomor pesanan resmi dan memunculkan pop-up Midtrans.
            </p>
        </form>
    </div>
</div>
@endauth

@auth
@pushOnce('head')
    <!-- Midtrans Snap Metadata (Loaded on-demand when checkout opens) -->
    <meta name="midtrans-snap-js" content="{{ config('midtrans.snap_js') }}">
    <meta name="midtrans-client-key" content="{{ config('midtrans.client_key') }}">
@endPushOnce
@endauth

@pushOnce('scripts')
<script>
    var activePricePerKg = 0;
    var activeMinOrder = 1;

    function openOrderModal(id, name, grade, price, minOrder, initialQty = null) {
        if (window.olaraLoadSnap) {
            window.olaraLoadSnap().catch(function () {});
        }
        const modal = document.getElementById('orderModal');
        if (!modal) {
            window.location.href = "{{ route('login') }}";
            return;
        }

        activePricePerKg = price;
        activeMinOrder = minOrder;

        const qty = initialQty !== null ? Math.max(minOrder, parseInt(initialQty, 10) || minOrder) : minOrder;

        document.getElementById('modalProductId').value = id;
        document.getElementById('modalProductName').textContent = name;
        document.getElementById('modalProductGrade').textContent = `Spesifikasi: ${grade}`;
        document.getElementById('modalQtyInput').value = qty;
        document.getElementById('modalQtyInput').min = minOrder;
        document.getElementById('modalMinOrderNote').textContent = `Minimum pemesanan: ${minOrder} kg`;

        document.getElementById('orderStatusBox').classList.add('hidden');
        resetSubmitButton();

        recalcOrderModal();
        modal.classList.remove('hidden');
        if (window.lucide) {
            lucide.createIcons();
        }
    }

    function closeOrderModal() {
        document.getElementById('orderModal')?.classList.add('hidden');
    }

    function recalcOrderModal() {
        const qty = parseFloat(document.getElementById('modalQtyInput').value) || activeMinOrder;
        const subtotal = Math.round(qty * activePricePerKg);
        const ppn = Math.round(subtotal * 0.10);
        const shipping = 45000;
        const grandTotal = subtotal + ppn + shipping;

        document.getElementById('modalSubtotal').textContent = `Rp ${subtotal.toLocaleString('id-ID')}`;
        document.getElementById('modalPpn').textContent = `Rp ${ppn.toLocaleString('id-ID')}`;
        document.getElementById('modalGrandTotal').textContent = `Rp ${grandTotal.toLocaleString('id-ID')}`;
    }

    function resetSubmitButton() {
        const btn = document.getElementById('btnCheckoutSubmit');
        const text = document.getElementById('btnCheckoutText');
        if (!btn || !text) return;
        btn.disabled = false;
        btn.classList.remove('opacity-60', 'cursor-not-allowed');
        text.textContent = 'Beli Sekarang & Generate Order';
    }

    async function handleCheckoutSubmit(e) {
        e.preventDefault();
        const form = document.getElementById('checkoutForm');
        const btn = document.getElementById('btnCheckoutSubmit');
        const text = document.getElementById('btnCheckoutText');
        const statusBox = document.getElementById('orderStatusBox');
        const statusMsg = document.getElementById('orderStatusMessage');

        btn.disabled = true;
        btn.classList.add('opacity-60', 'cursor-not-allowed');
        text.textContent = 'Menerbitkan Order Number...';

        statusBox.classList.remove('hidden');
        statusMsg.textContent = 'Sedang membuat pesanan resmi dan menyiapkan Midtrans...';

        const formData = new FormData(form);

        try {
            const response = await fetch("{{ route('marketplace.checkout') }}", {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').getAttribute('content')
                },
                body: formData
            });

            const data = await response.json();

            if (!response.ok || !data.success) {
                let errorMsg = data.message || 'Terjadi kendala saat membuat pesanan.';
                if (data.errors) {
                    const firstField = Object.keys(data.errors)[0];
                    if (firstField && data.errors[firstField] && data.errors[firstField][0]) {
                        errorMsg = data.errors[firstField][0];
                    }
                }
                alert(errorMsg);
                resetSubmitButton();
                statusBox.classList.add('hidden');
                return;
            }

            statusMsg.innerHTML = `Nomor Pesanan: <strong>#${data.order_number}</strong> berhasil dibuat! Membuka Midtrans...`;

            if (data.snap_token && !window.snap && window.olaraLoadSnap) {
                try {
                    await window.olaraLoadSnap();
                } catch (e) {}
            }

            if (data.snap_token && window.snap) {
                window.snap.pay(data.snap_token, {
                    onSuccess: function(result) {
                        statusMsg.textContent = 'Pembayaran berhasil! Mengalihkan ke invoice pesanan...';
                        fetch(`/marketplace/order/${data.order_number}/mark-paid`, {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'Accept': 'application/json',
                                'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').getAttribute('content')
                            },
                            body: JSON.stringify({
                                transaction_status: result.transaction_status || 'settlement',
                                transaction_id: result.transaction_id || '',
                                payment_type: result.payment_type || 'midtrans',
                            })
                        }).finally(() => {
                            window.location.href = data.redirect_url;
                        });
                    },
                    onPending: function() {
                        window.location.href = data.redirect_url + '?status=pending';
                    },
                    onError: function() {
                        alert('Pembayaran gagal atau dibatalkan.');
                        window.location.href = data.redirect_url;
                    },
                    onClose: function() {
                        window.location.href = data.redirect_url;
                    }
                });
            } else {
                window.location.href = data.redirect_url;
            }
        } catch (error) {
            console.error(error);
            alert('Terjadi kesalahan jaringan saat memproses pesanan.');
            resetSubmitButton();
            statusBox.classList.add('hidden');
        }
    }

    async function payPendingOrder(orderNumber) {
        try {
            const res = await fetch(`/marketplace/order/${orderNumber}/snap-token`);
            const data = await res.json();

            if (data.success && data.snap_token && !window.snap && window.olaraLoadSnap) {
                try {
                    await window.olaraLoadSnap();
                } catch (e) {}
            }

            if (data.success && data.snap_token && window.snap) {
                window.snap.pay(data.snap_token, {
                    onSuccess: function(result) {
                        fetch(`/marketplace/order/${orderNumber}/mark-paid`, {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json',
                                'Accept': 'application/json',
                                'X-CSRF-TOKEN': document.querySelector('meta[name="csrf-token"]').getAttribute('content')
                            },
                            body: JSON.stringify({
                                transaction_status: result.transaction_status || 'settlement',
                                transaction_id: result.transaction_id || '',
                                payment_type: result.payment_type || 'midtrans',
                            })
                        }).finally(() => {
                            window.location.reload();
                        });
                    },
                    onPending: function() {
                        window.location.reload();
                    },
                    onError: function() {
                        alert('Gagal menyelesaikan pembayaran.');
                    },
                    onClose: function() {
                        window.location.reload();
                    }
                });
            } else {
                window.location.href = `/marketplace/order/${orderNumber}`;
            }
        } catch (e) {
            window.location.href = `/marketplace/order/${orderNumber}`;
        }
    }
</script>
@endPushOnce
