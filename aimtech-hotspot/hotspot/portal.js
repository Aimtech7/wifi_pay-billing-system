/**
 * Aimtech WiFiPay Captive Portal Client Engine
 * Integrates MikroTik HotSpot with Aimtech WiFiPay Backend API.
 * Eliminates all legacy dependencies on third-party remote backends.
 */

(function () {
  const config = window.AIMTECH_PORTAL_CONFIG || {
    WIFIPAY_API_BASE_URL: "http://localhost:8000",
    CUSTOMER_CARE_PHONE: "0705823941",
    CURRENCY: "KES",
    POLL_INTERVALS: [2000, 3000, 5000, 5000, 10000],
    MAX_POLL_ATTEMPTS: 12
  };

  const API_BASE = config.WIFIPAY_API_BASE_URL.replace(/\/$/, "");

  let selectedPackage = null;
  let currentPaymentId = null;
  let isPolling = false;

  // Utility: Normalize Phone Number to Kenyan format
  function normalizePhone(phone) {
    if (!phone) return "";
    let cleaned = phone.replace(/\D/g, "");
    if (cleaned.startsWith("0")) {
      return "254" + cleaned.substring(1);
    } else if (cleaned.startsWith("254")) {
      return cleaned;
    } else if (cleaned.startsWith("7") || cleaned.startsWith("1")) {
      return "254" + cleaned;
    }
    return cleaned;
  }

  // Utility: SweetAlert or Fallback Alert
  function showAlert(title, message, icon = "info") {
    if (typeof Swal !== "undefined") {
      Swal.fire({
        title: title,
        text: message,
        icon: icon,
        confirmButtonColor: "#10b981",
        background: "#0f172a",
        color: "#f8fafc"
      });
    } else {
      alert(`${title}\n\n${message}`);
    }
  }

  // Utility: SweetAlert Loading Toast
  function showLoading(title, message) {
    if (typeof Swal !== "undefined") {
      Swal.fire({
        title: title,
        html: message,
        allowOutsideClick: false,
        didOpen: () => {
          Swal.showLoading();
        },
        background: "#0f172a",
        color: "#f8fafc"
      });
    }
  }

  function closeLoading() {
    if (typeof Swal !== "undefined") {
      Swal.close();
    }
  }

  // 1. Initialize Portal Context and Packages
  async function initPortal() {
    const macEl = document.getElementById("mac");
    const ipEl = document.getElementById("ip");
    const routerEl = document.getElementById("router_identifier") || document.getElementById("router");
    const chapIdEl = document.getElementById("chap_id");
    const chapChalEl = document.getElementById("chap_challenge");

    const payload = {
      router_identifier: routerEl ? routerEl.value : null,
      mac_address: macEl ? macEl.value : null,
      ip_address: ipEl ? ipEl.value : null,
      chap_id: chapIdEl ? chapIdEl.value : null,
      chap_challenge: chapChalEl ? chapChalEl.value : null
    };

    try {
      const res = await fetch(`${API_BASE}/api/v1/portal/init`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        const data = await res.json();
        renderPackages(data.packages || []);
      } else {
        fetchPackagesFallback();
      }
    } catch (e) {
      console.warn("[PORTAL] Init call failed, falling back to /packages:", e);
      fetchPackagesFallback();
    }
  }

  async function fetchPackagesFallback() {
    try {
      const res = await fetch(`${API_BASE}/api/v1/portal/packages`);
      if (res.ok) {
        const packages = await res.json();
        renderPackages(packages);
      } else {
        renderErrorPackages("Unable to load internet packages from server.");
      }
    } catch (e) {
      console.error("[PORTAL] Failed to fetch packages:", e);
      renderErrorPackages("Network error. Please check server connection.");
    }
  }

  function renderPackages(packages) {
    const container = document.getElementById("price_quota");
    if (!container) return;

    if (!packages || packages.length === 0) {
      container.innerHTML = `<div class="col-span-2 text-center py-6 text-gray-400">No active internet packages available at this time.</div>`;
      return;
    }

    container.innerHTML = packages.map((pkg, idx) => {
      const durationText = `${pkg.duration} ${pkg.duration_unit.toLowerCase()}`;
      const speedText = pkg.speed_limit || "High Speed";
      const dataText = pkg.data_limit > 0 ? `${(pkg.data_limit / (1024*1024*1024)).toFixed(1)} GB` : "Unlimited Data";

      return `
        <div class="package-card glass-card rounded-xl p-4 text-center cursor-pointer transition-all border border-emerald-500/20 hover:border-emerald-400 hover:scale-105"
             onclick="window.selectPortalPackage('${pkg.id}', '${pkg.name}', ${pkg.price})">
          <div class="text-xs uppercase font-bold tracking-wider text-emerald-400 mb-1">${pkg.name}</div>
          <div class="text-2xl font-black text-white my-1">${config.CURRENCY} ${pkg.price}</div>
          <div class="text-xs text-gray-300 font-medium">${durationText}</div>
          <div class="mt-2 text-[10px] text-gray-400 flex justify-center gap-2">
            <span class="bg-slate-800 px-2 py-0.5 rounded text-emerald-300">${speedText}</span>
            <span class="bg-slate-800 px-2 py-0.5 rounded text-yellow-300">${dataText}</span>
          </div>
        </div>
      `;
    }).join("");
  }

  function renderErrorPackages(msg) {
    const container = document.getElementById("price_quota");
    if (container) {
      container.innerHTML = `<div class="col-span-2 text-center py-6 text-red-400">${msg}</div>`;
    }
  }

  // 2. Select Package and Prompt Phone
  window.selectPortalPackage = function (pkgId, name, price) {
    selectedPackage = { id: pkgId, name: name, price: price };
    
    if (typeof Swal !== "undefined") {
      Swal.fire({
        title: `Subscribe to ${name}`,
        html: `
          <div class="text-left text-sm mb-4 text-gray-300">
            <p class="mb-2">Selected Plan: <strong class="text-emerald-400">${name}</strong> (${config.CURRENCY} ${price})</p>
            <label class="block font-medium mb-1 text-slate-200">Enter M-Pesa Phone Number:</label>
            <input type="tel" id="swal-phone" class="swal2-input !m-0 !w-full !bg-slate-900 !text-white !border-slate-700" placeholder="0712345678" autofocus />
          </div>
        `,
        showCancelButton: true,
        confirmButtonText: "Pay with M-Pesa",
        confirmButtonColor: "#10b981",
        cancelButtonColor: "#64748b",
        background: "#0f172a",
        color: "#f8fafc",
        preConfirm: () => {
          const phoneInput = document.getElementById("swal-phone").value.trim();
          const normalized = normalizePhone(phoneInput);
          if (!normalized || normalized.length < 10) {
            Swal.showValidationMessage("Please enter a valid Kenyan phone number (e.g. 0712345678)");
            return false;
          }
          return normalized;
        }
      }).then((result) => {
        if (result.isConfirmed && result.value) {
          initiatePayment(result.value);
        }
      });
    } else {
      const phone = prompt(`Subscribe to ${name} (${config.CURRENCY} ${price})\n\nEnter M-Pesa Phone Number (e.g. 0712345678):`);
      if (phone) {
        const normalized = normalizePhone(phone);
        if (normalized) initiatePayment(normalized);
        else alert("Invalid phone number!");
      }
    }
  };

  // 3. Initiate Payment
  async function initiatePayment(phone) {
    if (!selectedPackage) {
      showAlert("Selection Required", "Please select a package first.", "warning");
      return;
    }

    const macEl = document.getElementById("mac");
    const routerEl = document.getElementById("router_identifier") || document.getElementById("router");

    const payload = {
      phone_number: phone,
      package_id: selectedPackage.id,
      mac_address: macEl ? macEl.value : null,
      router_identifier: routerEl ? routerEl.value : null
    };

    showLoading("Initiating Payment", "Connecting to M-Pesa Daraja STK Push...");

    try {
      const res = await fetch(`${API_BASE}/api/v1/portal/pay`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const data = await res.json();
      closeLoading();

      if (res.ok && data.payment_id) {
        currentPaymentId = data.payment_id;
        showLoading(
          "Check Your Phone",
          `An M-Pesa PIN prompt has been sent to <strong>${phone}</strong>.<br/>Please enter your M-Pesa PIN to complete payment of <strong>${config.CURRENCY} ${data.amount}</strong>.`
        );
        startPollingPayment(data.payment_id);
      } else {
        showAlert("Payment Failed", data.detail || "Could not initiate M-Pesa payment.", "error");
      }
    } catch (e) {
      closeLoading();
      console.error("[PORTAL PAY] Error:", e);
      showAlert("Network Error", "Could not reach payment server. Please try again.", "error");
    }
  }

  // 4. Controlled Polling with Exponential Backoff
  async function startPollingPayment(paymentId) {
    if (isPolling) return;
    isPolling = true;

    const intervals = config.POLL_INTERVALS;
    let attempt = 0;

    const poll = async () => {
      if (!isPolling) return;

      try {
        const res = await fetch(`${API_BASE}/api/v1/portal/payments/${paymentId}`);
        if (res.ok) {
          const data = await res.json();
          const pStatus = data.payment_status;
          const provStatus = data.provisioning_status;

          if (pStatus === "SUCCESS") {
            isPolling = false;
            closeLoading();

            if (provStatus === "PROVISIONED") {
              showAlert("Payment Successful!", "Your internet subscription is active. Logging in...", "success");
              setTimeout(() => {
                triggerAutoLogin();
              }, 1500);
            } else {
              showLoading("Activating Access", "Payment received! Finalizing router authorization...");
              setTimeout(poll, 3000);
            }
            return;
          } else if (["FAILED", "CANCELLED", "EXPIRED"].includes(pStatus)) {
            isPolling = false;
            closeLoading();
            showAlert("Payment Unsuccessful", data.message || `Payment ${pStatus.toLowerCase()}.`, "error");
            return;
          }
        }
      } catch (e) {
        console.warn("[PORTAL POLL] Poll request failed:", e);
      }

      attempt++;
      if (attempt < config.MAX_POLL_ATTEMPTS) {
        const delay = intervals[Math.min(attempt, intervals.length - 1)];
        setTimeout(poll, delay);
      } else {
        isPolling = false;
        closeLoading();
        showAlert(
          "Payment Pending",
          "If you completed the payment on your phone, your access will activate shortly. You can also use the Reconnect tab.",
          "info"
        );
      }
    };

    setTimeout(poll, intervals[0]);
  }

  // 5. Automated RouterOS CHAP Login
  function triggerAutoLogin() {
    if (typeof window.doLoginonpay === "function") {
      window.doLoginonpay();
    } else if (typeof window.doLogin === "function") {
      window.doLogin();
    } else {
      const sendinForm = document.forms["sendinlogin"] || document.forms["sendin"];
      if (sendinForm) {
        sendinForm.submit();
      } else {
        window.location.href = "status.html";
      }
    }
  }

  // 6. Redeem Voucher Flow
  window.redeemVoucher = async function () {
    const codeEl = document.getElementById("voucher_code");
    const phoneEl = document.getElementById("voucher_phone");
    const macEl = document.getElementById("mac");
    const routerEl = document.getElementById("router_identifier") || document.getElementById("router");

    const code = codeEl ? codeEl.value.trim() : "";
    const phone = phoneEl ? normalizePhone(phoneEl.value.trim()) : "";

    if (!code) {
      showAlert("Required Field", "Please enter your voucher PIN code.", "warning");
      return;
    }
    if (!phone) {
      showAlert("Required Field", "Please enter your phone number.", "warning");
      return;
    }

    showLoading("Redeeming Voucher", "Validating prepaid voucher code...");

    try {
      const res = await fetch(`${API_BASE}/api/v1/portal/vouchers/redeem`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          voucher_code: code,
          phone_number: phone,
          mac_address: macEl ? macEl.value : null,
          router_identifier: routerEl ? routerEl.value : null
        })
      });

      const data = await res.json();
      closeLoading();

      if (res.ok && data.success) {
        showAlert("Voucher Activated!", `Subscribed to <strong>${data.package_name}</strong>. Logging in...`, "success");
        setTimeout(triggerAutoLogin, 1500);
      } else {
        showAlert("Redemption Failed", data.detail || "Invalid or already used voucher code.", "error");
      }
    } catch (e) {
      closeLoading();
      console.error("[PORTAL VOUCHER] Error:", e);
      showAlert("Error", "Could not reach server. Please try again.", "error");
    }
  };

  // 7. Reconnect Flow
  window.reconnectAccess = async function () {
    const phoneEl = document.getElementById("reconnect_phone");
    const receiptEl = document.getElementById("reconnect_receipt");
    const macEl = document.getElementById("mac");
    const routerEl = document.getElementById("router_identifier") || document.getElementById("router");

    const phone = phoneEl ? normalizePhone(phoneEl.value.trim()) : "";
    const receipt = receiptEl ? receiptEl.value.trim() : "";

    if (!phone && !receipt) {
      showAlert("Input Required", "Please enter either your phone number or M-Pesa receipt code.", "warning");
      return;
    }

    showLoading("Reconnecting", "Looking up active internet subscription...");

    try {
      const res = await fetch(`${API_BASE}/api/v1/portal/reconnect`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          phone_number: phone || null,
          mpesa_receipt: receipt || null,
          mac_address: macEl ? macEl.value : null,
          router_identifier: routerEl ? routerEl.value : null
        })
      });

      const data = await res.json();
      closeLoading();

      if (res.ok && data.reconnected) {
        showAlert("Access Restored!", `Active plan <strong>${data.package_name}</strong> found. Logging in...`, "success");
        setTimeout(triggerAutoLogin, 1500);
      } else {
        showAlert("No Active Subscription", data.message || "Could not find an active subscription for the provided details.", "info");
      }
    } catch (e) {
      closeLoading();
      console.error("[PORTAL RECONNECT] Error:", e);
      showAlert("Error", "Could not connect to server. Please try again.", "error");
    }
  };

  // Attach DOM events on load
  document.addEventListener("DOMContentLoaded", () => {
    initPortal();
  });
})();
