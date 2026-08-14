// ==========================================
// IMPROVED WIFI PAYMENT SYSTEM
// ==========================================

// Configuration and State Management
class WifiPaymentSystem {
  constructor() {
    this.plansData    = [];
    this.tvPlansData  = [];
    this.selectedTVPlan = null;
    this.config = {};
    this.paymentTimer = null;
    this.isProcessing = false;
    this.tvPlansLoaded = false;

    // Cache DOM elements for better performance
    this.domCache = {};
    this.initDOMCache();

    // Initialize the system
    this.init();
  }

  initDOMCache() {
    const elements = [
      'baseUrlInput', 'router', 'ip', 'mac', 'mac2', 'code', 
      'mpesaReceiptNumber', 'phoneNumberInput', 'modalOverlay',
      'modal', 'authModal', 'price_quota', 'wifi_name'
    ];
    
    elements.forEach(id => {
      this.domCache[id] = document.getElementById(id);
    });
  }

  async init() {
    try {
      await this.loadQuotes();
      await this.loadConfiguration();
      this.bindEvents();
      this.autoHideMessages();
    } catch (error) {
      console.error('Initialization failed:', error);
      this.showError('System initialization failed. Please refresh the page.');
    }
  }

  // ==========================================
  // DATA FETCHING AND CONFIGURATION
  // ==========================================

  async fetchRouterData(routerId) {
    const baseUrl = this.domCache.baseUrlInput?.value?.replace(/\/$/, '') || 
                   'https://wifipaytill.pride.co.ke';
    const planUrl = `${baseUrl}/index.php?_route=FetchRouter&router_id=${routerId}`;
    
    try {
      const [plansResponse, configResponse] = await Promise.all([
        fetch(planUrl),
        fetch('prices.json')
      ]);

      if (!plansResponse.ok || !configResponse.ok) {
        throw new Error('Failed to fetch data');
      }

      const [plans, config] = await Promise.all([
        plansResponse.json(),
        configResponse.json()
      ]);

      this.plansData = plans;
      this.config = config;
      
      return { plans, config };
    } catch (error) {
      console.error('Data fetch error:', error);
      throw error;
    }
  }

  async loadQuotes() {
    try {
      const response = await fetch('quotes.json');
      const data = await response.json();
      const quote = data.quotes[Math.floor(Math.random() * data.quotes.length)];
      
      const questionEl = document.querySelector('.question');
      const answerEl = document.querySelector('.answer');
      
      if (questionEl) questionEl.textContent = `Q. ${quote.question}`;
      if (answerEl) answerEl.textContent = `A. ${quote.answer}`;
    } catch (error) {
      console.warn('Failed to load quotes:', error);
    }
  }

  async loadConfiguration() {
    try {
      const response = await fetch('prices.json');
      const data = await response.json();
      
      this.config = {
        ...data,
        lnmoapi: data.lnmoapi,
        lnmoapi1: data.lnmoapi1,
        lnmoapi3: data.lnmoapi3,
        lnmoapi4: data.lnmoapi4,
        lnmoapi5: data.lnmoapi5
      };

      // Update UI elements
      if (this.domCache.router) this.domCache.router.value = data.router;
      if (this.domCache.wifi_name) this.domCache.wifi_name.textContent = data.title;

    } catch (error) {
      console.error('Configuration load error:', error);
      throw error;
    }
  }

  // ==========================================
  // PLAN DISPLAY AND SELECTION
  // ==========================================

  displayPlans(plans) {
    const container = this.domCache.price_quota;
    if (!container || !plans?.length) return;

    container.innerHTML = '';
    container.className = 'grid grid-cols-2 gap-3 max-w-lg mx-auto p-3';

    const fragment = document.createDocumentFragment();

    plans.forEach((plan, index) => {
      const planCard = this.createPlanCard(plan, index === 4);
      fragment.appendChild(planCard);
    });

    container.appendChild(fragment);
  }

  createPlanCard(plan, isPopular = false) {
    const card = document.createElement('div');
    card.className = `relative rounded-xl p-4 cursor-pointer transition-all duration-300 hover:scale-105 min-h-[200px] flex flex-col ${
      isPopular 
        ? 'bg-gradient-to-br from-green-600/30 to-emerald-700/40 border-2 border-green-400/60 shadow-lg shadow-green-500/20'
        : 'bg-slate-800/80 border border-slate-600/40'
    }`;

    card.innerHTML = `
      ${isPopular ? '<div class="absolute -top-2 left-1/2 -translate-x-1/2 bg-green-500 text-white text-xs font-bold py-1 px-3 rounded-full">POPULAR</div>' : ''}
      
      <div class="text-center flex-1 ${isPopular ? 'pt-2' : ''}">
        <div class="w-10 h-10 mx-auto mb-2 rounded-lg flex items-center justify-center ${isPopular ? 'bg-green-500' : 'bg-blue-500'}">
          <svg class="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 24 24">
            <path d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
        </div>
        
        <h3 class="text-white font-bold text-sm mb-1">${plan.display_plan || 'Data Plan'}</h3>
        <p class="text-gray-400 text-xs mb-2">⚡ ${plan.speedDisplay || 'Ultra Speed'}</p>
        <div class="text-white text-xl font-black mb-3">KSH ${plan.price}</div>
      </div>
      
      <button class="plan-btn w-full bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-400 hover:to-pink-400 text-white font-bold text-xs py-2.5 px-4 rounded-lg transition-all duration-200 hover:shadow-lg" 
              data-price="${plan.price}" 
              data-plan="${plan.name_plan}">
        Buy Now
      </button>
    `;

    // Optimized event handling
    this.bindPlanCardEvents(card, plan);
    return card;
  }

  bindPlanCardEvents(card, plan) {
    const button = card.querySelector('.plan-btn');
    
    const handleSelection = (e) => {
      e.stopPropagation();
      if (this.isProcessing) return;
      
      this.selectPlan(plan.price, plan.name_plan, button);
    };

    button.addEventListener('click', handleSelection);
    card.addEventListener('click', (e) => {
      if (!e.target.closest('.plan-btn')) {
        handleSelection(e);
      }
    });
  }

  // ==========================================
  // PAYMENT PROCESSING
  // ==========================================

  async selectPlan(price, planName, buttonEl = null) {
    if (this.isProcessing) return;
    
    const selectedPlan = this.plansData.find(
      plan => plan.price == price && plan.name_plan === planName
    );

    if (!selectedPlan) {
      this.showError('Please tap one Data Choice to pay');
      return;
    }

    if (buttonEl) {
      buttonEl.innerHTML = '⚡ Loading...';
      buttonEl.disabled = true;
    }

    try {
      await this.initiatePayment(selectedPlan);
    } finally {
      if (buttonEl) {
        buttonEl.innerHTML = 'Select Plan';
        buttonEl.disabled = false;
      }
    }
  }

  async initiatePayment(plan) {
    const message = `You are about to pay KSH ${plan.price} for ${plan.display_plan} plan. Enter your number below and click PAY NOW`;
    
    try {
      const phoneNumber = await this.showPaymentDialog(message);
      if (!phoneNumber) {
        this.isProcessing = false;
        return;
      }

      this.isProcessing = true;
      await this.processPayment(plan, phoneNumber);
      
    } catch (error) {
      console.log('Payment initiation cancelled or failed:', error.message);
      this.isProcessing = false;
      
      // Only show error if it's not a user cancellation and not already displayed
      if (!error.message.includes('cancelled') && !error.message.includes('Request Cancelled')) {
        // Check if error is already displayed by handlePaymentStatus
        const dialogText = document.getElementById('dialogText');
        if (!dialogText || dialogText.style.color !== 'rgb(239, 68, 68)') {
          this.showError(error.message);
        }
      }
    }
  }

  async processPayment(plan, phoneNumber) {
    this.showLoadingState();

    const paymentData = {
      mac: this.domCache.mac?.value,
      Bank: document.getElementById('Bank')?.value,
      action: document.getElementById('action')?.value,
      plan: plan.name_plan,
      phone: phoneNumber,
      amount: plan.price,
      router: this.config.router,
      accoint1: this.domCache.mac?.value,
      ip: this.domCache.ip?.value,
    };

    try {
      const response = await fetch(this.config.lnmoapi1, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams(paymentData)
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const checkoutRequestID = await response.text();
      await this.monitorPayment(checkoutRequestID);
      
    } catch (error) {
      this.hideLoadingState();
      throw error;
    }
  }

  async monitorPayment(checkoutRequestID) {
    const POLLING_INTERVAL = 7000; // 7 seconds (matching original)
    const MAX_ATTEMPTS = 10; // 70 seconds total
    let attempts = 0;

    // Clear any existing timer
    if (this.paymentTimer) {
      clearInterval(this.paymentTimer);
      this.paymentTimer = null;
    }

    return new Promise((resolve, reject) => {
      this.paymentTimer = setInterval(async () => {
        attempts++;

        // Check if modal is still visible (user hasn't navigated away)
        const modalOverlay = this.domCache.modalOverlay;
        if (!modalOverlay || modalOverlay.classList.contains('hidden')) {
          console.log('Payment monitoring stopped - user navigated away');
          clearInterval(this.paymentTimer);
          this.paymentTimer = null;
          reject(new Error('Payment monitoring cancelled by user'));
          return;
        }

        if (attempts > MAX_ATTEMPTS) {
          clearInterval(this.paymentTimer);
          this.paymentTimer = null;
          this.hideLoadingState();
          this.showError('You took too long to pay! Please try again.');
          reject(new Error('Payment timeout. Please try again.'));
          return;
        }

        try {
          const response = await fetch(this.config.lnmoapi, {
            method: 'POST',
            headers: {
              'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: new URLSearchParams({
              ref: checkoutRequestID,
              action: 'stkPushQuery'
            })
          });

          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
          }

          const result = await response.json();
          console.log('Payment check result:', result);
          
          const statusResult = this.handlePaymentStatus(result);

          if (statusResult.status !== 'pending') {
            clearInterval(this.paymentTimer);
            this.paymentTimer = null;
            
            if (statusResult.status === 'success') {
              resolve(result);
            } else {
              reject(new Error(statusResult.message));
            }
          }

        } catch (error) {
          console.error('Payment monitoring error:', error);
          // Don't continue polling on network errors after 3 attempts
          if (attempts >= 3) {
            clearInterval(this.paymentTimer);
            this.paymentTimer = null;
            this.hideLoadingState();
            this.showError('Network error. Please check your connection and try again.');
            reject(error);
          }
        }
      }, POLLING_INTERVAL);
    });
  }

  handlePaymentStatus(response) {
    console.log('Processing payment response:', response);

    // Handle ResultCode format (final payment result)
    if ('ResultCode' in response) {
      const resultCode = String(response.ResultCode);
      
      switch (resultCode) {
        case '0':
          this.hideLoadingState();
          this.showSuccess('Please wait... Connecting you to the internet.');
          
          // Call performLogin after a short delay
          setTimeout(() => {
            this.performLogin();
          }, 3000);
          
          return { status: 'success', message: 'Payment successful' };
        
        case '1032':
          this.hideLoadingState();
          const cancelMessage = response.ResultDesc || 'Request Cancelled by user.';
          this.showError(cancelMessage);
          return { status: 'failed', message: cancelMessage };
        
        case '1037':
          this.hideLoadingState();
          const timeoutMessage = response.ResultDesc || 'We are unable to establish a connection or communicate with your phone within the specified time frame! Please try again.';
          this.showError(timeoutMessage);
          return { status: 'failed', message: timeoutMessage };
        
        default:
          this.hideLoadingState();
          const errorMessage = response.ResultDesc || `Payment failed with code ${resultCode}. Please contact support.`;
          this.showError(errorMessage);
          return { status: 'failed', message: errorMessage };
      }
    }

    // Handle ResponseCode format (intermediate status)
    if ('ResponseCode' in response) {
      if (response.ResponseCode === '4002') {
        console.log('Transaction is being processed, continuing to poll...');
        // Keep loading state active for pending transactions
        return { status: 'pending', message: 'Processing...' };
      } else {
        this.hideLoadingState();
        const errorMessage = response.ResponseDescription || 'Transaction status unknown';
        this.showError(errorMessage);
        return { status: 'failed', message: errorMessage };
      }
    }

    // If neither format is recognized, assume still pending
    console.log('Unknown response format, assuming pending...');
    return { status: 'pending', message: 'Processing...' };
  }

  // ==========================================
  // VOUCHER AND RECONNECTION HANDLING
  // ==========================================

  async handleVoucherSubmission(code, mac) {
    if (!code || !mac) {
      this.showError(code ? 'MAC not found. Please call admin.' : 'Please enter the voucher code');
      return;
    }

    this.showAuthModal('Validating the voucher...', 'loading');

    const voucherData = {
      mac,
      code,
      router: this.domCache.router?.value,
      ip: this.domCache.ip?.value,
      action: 'activation_voucher',
    };

    try {
      const response = await fetch(this.config.lnmoapi3, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams(voucherData)
      });

      const result = await response.json();

      if (result.authentic === 1) {
        this.showSuccessModal(result.message || 'Voucher verified successfully.');
        setTimeout(() => this.performLogin(), 10000);
      } else {
        this.showErrorModal(result.message || 'Voucher not verified. Please try again or contact admin.');
      }

    } catch (error) {
      console.error('Voucher verification error:', error);
      this.showErrorModal('Voucher activation failed. Please check and try again.');
    }
  }
  async handleReconnection(mpesaReceiptNumber, mac) {
    if (!mpesaReceiptNumber || !mac) {
      this.showErrorModal(mpesaReceiptNumber ? 'MAC not found. Please call admin.' : 'Please enter the mpesa code');
      return;
    }

    // Show loading overlay
    const loadingOverlay = document.getElementById('loadingOverlay');
    const overlayTitle = loadingOverlay.querySelector('h3');
    const overlayText = loadingOverlay.querySelector('p');
    
    loadingOverlay.classList.remove('hidden');
    overlayTitle.textContent = 'Validating';
    overlayText.textContent = 'Verifying your M-PESA payment...';

    const reconnectData = {
      mac,
      mpesaReceiptNumber,
      router: this.domCache.router?.value,
      ip: this.domCache.ip?.value,
      action: 'reconnect',
    };

    console.log('Sending to:', this.config.lnmoapi3);
    console.log('Data:', reconnectData);

    try {
      const response = await fetch(this.config.lnmoapi3, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams(reconnectData)
      });

      console.log('Response status:', response.status);

      const result = await response.json();
      console.log('Result:', result);

      // Hide loading overlay
      loadingOverlay.classList.add('hidden');

      if (result.paid === 1) {
        this.showModalSuccess(result.message || 'Payment verified successfully.');
        setTimeout(() => this.performLogin(), 10000);
      } else {
        // Show error message
        this.showErrorModal(result.error || 'Payment not verified. Please try again or contact admin.');
      }

    } catch (error) {
      console.error('Reconnection error:', error);
      // Hide loading overlay
      loadingOverlay.classList.add('hidden');
      // Show error
      this.showErrorModal('Authentication failed. Please try again.');
    }
  }

  async handleReconnection1(mpesaReceiptNumber, mac) {
    if (!mpesaReceiptNumber || !mac) {
      this.showErrorModal(mpesaReceiptNumber ? 'MAC not found. Please call admin.' : 'Please enter the mpesa code');
      return;
    }

    this.showModal('Validating the phone No...');

    const reconnectData = {
      mac,
      mpesaReceiptNumber,
      router: this.domCache.router?.value,
      ip: this.domCache.ip?.value,
      action: 'reconnect',
    };

    try {
      const response = await fetch(this.config.lnmoapi3, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: new URLSearchParams(reconnectData)
      });

      const result = await response.json();

      if (result.paid === 1) {
        this.showModalSuccess(result.message || 'Payment verified successfully.');
        setTimeout(() => this.performLogin(), 10000);
      } else {
        this.showErrorModal('Payment not verified. Please try again or contact admin.');
      }

    } catch (error) {
      console.error('Reconnection error:', error);
      this.showErrorModal('Authentication failed. Please try again.');
    }
  }

  // ==========================================
  // UI MANAGEMENT
  // ==========================================

  showPaymentDialog(message) {
    return new Promise((resolve, reject) => {
      const elements = {
        title: document.getElementById('dialogTitle'),
        text: document.getElementById('dialogText'),
        input: this.domCache.phoneNumberInput,
        modal: this.domCache.modalOverlay,
        confirmBtn: document.getElementById('confirmButton'),
        cancelBtn: document.getElementById('cancelButton'),
        closeBtn: document.getElementById('closeModal')
      };

      // Reset modal state
      if (elements.title) elements.title.innerText = 'ENTER YOUR NUMBER';
      if (elements.text) elements.text.innerText = message;
      if (elements.input) elements.input.value = '';
      if (elements.modal) elements.modal.classList.remove('hidden');
      
      // Clear previous error states
      document.getElementById('errorMessage')?.classList.add('hidden');
      document.getElementById('error-svg')?.classList.add('hidden');

      let isResolved = false;

      const cleanup = () => {
        if (elements.confirmBtn) elements.confirmBtn.onclick = null;
        if (elements.cancelBtn) elements.cancelBtn.onclick = null;
        if (elements.closeBtn) elements.closeBtn.onclick = null;
        
        // Stop any ongoing payment monitoring when dialog is closed
        if (this.paymentTimer) {
          clearInterval(this.paymentTimer);
          this.paymentTimer = null;
        }
        this.isProcessing = false;
      };

      const resolveOnce = (value) => {
        if (!isResolved) {
          isResolved = true;
          cleanup();
          resolve(value);
        }
      };

      const rejectOnce = (error) => {
        if (!isResolved) {
          isResolved = true;
          cleanup();
          reject(error);
        }
      };

      if (elements.confirmBtn) {
        elements.confirmBtn.onclick = () => {
          const phoneNumber = elements.input?.value.trim();
          if (!phoneNumber) {
            this.showError('You need to enter your phone number!');
            return;
          }
          resolveOnce(phoneNumber);
        };
      }

      if (elements.cancelBtn) {
        elements.cancelBtn.onclick = () => {
          if (elements.modal) elements.modal.classList.add('hidden');
          rejectOnce(new Error('Payment cancelled by user'));
        };
      }

      if (elements.closeBtn) {
        elements.closeBtn.onclick = () => {
          if (elements.modal) elements.modal.classList.add('hidden');
          rejectOnce(new Error('Payment cancelled by user'));
        };
      }

      // Handle ESC key
      const handleEscape = (e) => {
        if (e.key === 'Escape') {
          document.removeEventListener('keydown', handleEscape);
          if (elements.modal) elements.modal.classList.add('hidden');
          rejectOnce(new Error('Payment cancelled by user'));
        }
      };
      document.addEventListener('keydown', handleEscape);
    });
  }

  showLoadingState() {
    const modalContent = document.getElementById('modalContent');
    const loadingOverlay = document.getElementById('loadingOverlay');
    
    modalContent?.classList.add('hidden');
    loadingOverlay?.classList.remove('hidden');
  }

  hideLoadingState() {
    const modalContent = document.getElementById('modalContent');
    const loadingOverlay = document.getElementById('loadingOverlay');
    
    modalContent?.classList.remove('hidden');
    loadingOverlay?.classList.add('hidden');
  }

  showSuccess(message) {
    const elements = {
      title: document.getElementById('dialogTitle'),
      text: document.getElementById('dialogText'),
      confirmBtn: document.getElementById('confirmButton'),
      reloadBtn: document.getElementById('reloadButton'),
      successIcon: document.getElementById('successfullogin2'),
      closeBtn: document.getElementById('closeModal'),
      cancelBtn: document.getElementById('cancelButton'),
      input: this.domCache.phoneNumberInput
    };

    elements.title.innerText = 'WAIT TO BE CONNECTED';
    elements.text.innerText = message;
    elements.text.style.color = '#28a745';
    
    elements.confirmBtn?.classList.add('hidden');
    elements.cancelBtn?.classList.add('hidden');
    elements.reloadBtn?.classList.add('hidden');
    elements.successIcon?.classList.remove('hidden');
    elements.closeBtn?.classList.add('hidden');
    elements.input?.classList.add('hidden');

    // Hide elements with 'tohide' class
    document.querySelectorAll('.tohide').forEach(el => el.classList.add('hidden'));
  }

  showError(message) {
    const elements = {
      title: document.getElementById('dialogTitle'),
      text: document.getElementById('dialogText'),
      confirmBtn: document.getElementById('confirmButton'),
      cancelBtn: document.getElementById('cancelButton'),
      reloadBtn: document.getElementById('reloadButton'),
      errorIcon: document.getElementById('error-svg'),
      successIcon: document.getElementById('successfullogin2'),
      closeBtn: document.getElementById('closeModal'),
      input: this.domCache.phoneNumberInput
    };

    elements.title.innerText = 'Error!';
    elements.text.innerText = message;
    elements.text.style.color = '#ef4444';
    
    elements.confirmBtn?.classList.add('hidden');
    elements.cancelBtn?.classList.add('hidden');
    elements.reloadBtn?.classList.remove('hidden');
    elements.errorIcon?.classList.remove('hidden');
    elements.successIcon?.classList.add('hidden');
    elements.closeBtn?.classList.add('hidden');
    elements.input?.classList.add('hidden');
  }

  // Modal methods for auth/reconnect flows
  showAuthModal(message, type) {
    const messageEl = document.getElementById('modalMessage');
    const loadingIcon = document.getElementById('authLoadingSvg');
    const errorIcon = document.getElementById('authErrorIcon');
    const modal = this.domCache.authModal;

    messageEl.textContent = message;
    
    if (type === 'loading') {
      loadingIcon?.classList.remove('hidden');
      errorIcon?.classList.add('hidden');
    } else if (type === 'error') {
      loadingIcon?.classList.add('hidden');
      errorIcon?.classList.remove('hidden');
    }
    
    modal?.classList.remove('hidden');
  }

  showSuccessModal(message) {
    document.getElementById('modalTitle').textContent = 'Success';
    document.getElementById('modalMessage').textContent = message;
    document.getElementById('authErrorIcon')?.classList.add('hidden');
    document.getElementById('authModalCloseBtn').textContent = 'Cancel';
    this.domCache.authModal?.classList.remove('hidden');
  }

  showErrorModal(message) {
    document.getElementById('modalTitle').textContent = 'Error';
    document.getElementById('modalMessage').textContent = message;
    document.getElementById('authLoadingSvg')?.classList.add('hidden');
    document.getElementById('authErrorIcon')?.classList.remove('hidden');
    document.getElementById('authModalCloseBtn').textContent = 'Close';
    this.domCache.authModal?.classList.remove('hidden');
  }

  showModal(message) {
    const modal = this.domCache.modal;
    const messageEl = modal?.querySelector('.modal-body p');
    if (messageEl) messageEl.textContent = message;
    modal?.classList.remove('hidden');
  }

  showModalSuccess(message) {
    const modal = this.domCache.modal;
    const titleEl = modal?.querySelector('.modal-header h3');
    const messageEl = modal?.querySelector('.modal-body p');
    const successIcon = document.getElementById('successfullogin');

    if (titleEl) titleEl.textContent = 'Confirmed';
    if (messageEl) messageEl.textContent = message;
    successIcon?.classList.remove('hidden');
    modal?.classList.remove('hidden');
  }

  // ==========================================
  // EVENT BINDING
  // ==========================================

  bindEvents() {
    // Voucher form
    const voucherForm = document.getElementById('voucher-form');
    voucherForm?.addEventListener('submit', (e) => {
      e.preventDefault();
      const code = this.domCache.code?.value;
      const mac  = this.domCache.mac2?.value;
      this.handleVoucherSubmission(code, mac);
    });

    // Reconnect form
    const reconnectForm = document.getElementById('reconnect-form');
    reconnectForm?.addEventListener('submit', (e) => {
      e.preventDefault();
      const receipt = this.domCache.mpesaReceiptNumber?.value;
      const mac     = this.domCache.mac2?.value;
      this.handleReconnection(receipt, mac);
    });

    // TV Buy button
    const tvBuyBtn = document.getElementById('tv-buy-btn');
    tvBuyBtn?.addEventListener('click', () => {
      const btn = document.getElementById('tv-buy-btn');
      if (btn) { btn.disabled = true; btn.textContent = 'Processing…'; }
      this.initiateTVPayment();
    });

    // Auto-format MAC address input as user types
    const macInput = document.getElementById('tv-mac-input');
    macInput?.addEventListener('input', (e) => {
      let v = e.target.value.replace(/[^0-9A-Fa-f]/g, '');
      if (v.length > 12) v = v.slice(0, 12);
      e.target.value = v.match(/.{1,2}/g)?.join(':') || v;
    });

    // Modal close events
    this.bindModalCloseEvents();

    // Reload button
    const reloadBtn = document.getElementById('reloadButton');
    reloadBtn?.addEventListener('click', () => location.reload());
  }

  bindModalCloseEvents() {
    // Auth modal
    const authCloseElements = ['closeAuthModal', 'authModalCloseBtn'];
    authCloseElements.forEach(id => {
      document.getElementById(id)?.addEventListener('click', () => {
        this.domCache.authModal?.classList.add('hidden');
      });
    });

    // Main modal
    const modalCloseElements = ['closeModal', 'modalCloseBtn'];
    modalCloseElements.forEach(id => {
      document.getElementById(id)?.addEventListener('click', () => {
        document.getElementById('errorIcon')?.classList.add('hidden');
        this.domCache.modal?.classList.add('hidden');
      });
    });
  }

  autoHideMessages() {
    const errorMessage = document.getElementById('errorMessage1');
    if (errorMessage) {
      setTimeout(() => {
        errorMessage.style.display = 'none';
      }, 8000);
    }
  }

  // ==========================================
  // LOGIN FUNCTIONALITY
  // ==========================================

  performLogin() {
    try {
      // Try the verification endpoint first
      if (this.config.lnmoapi4) {
        fetch(this.config.lnmoapi4, { method: 'POST' })
          .then(() => {
            console.log('Verification successful');
          })
          .catch((error) => {
            console.warn('Verification failed:', error);
          });
      }

      // Wait a bit then try login
      setTimeout(() => {
        // Check if doLoginonpay function exists (from original code)
        if (typeof window.doLoginonpay === 'function') {
          window.doLoginonpay();
        } else {
          // Try alternative login methods
          const loginForm = document.querySelector('form[name="sendinlogin"]');
          if (loginForm && loginForm.submit) {
            loginForm.submit();
          } else {
            // Last resort - try to find and submit any login form
            const forms = document.querySelectorAll('form');
            for (const form of forms) {
              if (form.action && (form.action.includes('login') || form.action.includes('Login'))) {
                form.submit();
                break;
              }
            }
          }
        }
      }, 2000);

    } catch (error) {
      console.error('Login failed:', error);
      this.showError('Login process failed. Please refresh the page and try again.');
    }
  }

  // ==========================================
  // TV / FRIEND / DEVICE PURCHASE FLOW
  // ==========================================

  async loadTVPlans() {
    if (this.tvPlansLoaded) return; // lazy-load once
    const baseUrl   = this.domCache.baseUrlInput?.value?.replace(/\/$/, '') || 'https://wifipaytill.pride.co.ke';
    const routerId  = document.getElementById('router_id')?.value;
    const planUrl   = `${baseUrl}/index.php?_route=FetchRouter&router_id=${routerId}&tv=1`;

    const container = document.getElementById('tv_price_quota');
    if (container) {
      container.innerHTML = `
        <div class="package-card rounded-xl p-4 text-center col-span-2">
          <div class="spinner mx-auto mb-2"></div>
          <p class="text-gray-500 text-sm">Loading TV plans...</p>
        </div>`;
    }

    try {
      const response = await fetch(planUrl);
      if (!response.ok) throw new Error('Network error');
      const plans = await response.json();
      this.tvPlansData  = plans;
      this.tvPlansLoaded = true;
      this.displayTVPlans(plans);
    } catch (err) {
      console.error('TV plans load error:', err);
      if (container) {
        container.innerHTML = `<p class="text-red-400 text-sm col-span-2 text-center py-4">Failed to load TV plans. Please refresh.</p>`;
      }
    }
  }

  displayTVPlans(plans) {
    const container = document.getElementById('tv_price_quota');
    if (!container) return;

    if (!plans || plans.length === 0) {
      container.innerHTML = `<p class="text-gray-400 text-sm col-span-2 text-center py-6">No TV plans available on this router.</p>`;
      return;
    }

    container.innerHTML = '';
    const fragment = document.createDocumentFragment();
    plans.forEach((plan, idx) => {
      fragment.appendChild(this.createTVPlanCard(plan, idx === Math.floor(plans.length / 2)));
    });
    container.appendChild(fragment);
  }

  createTVPlanCard(plan, isPopular = false) {
    const card = document.createElement('div');
    card.className = `relative rounded-xl p-4 cursor-pointer transition-all duration-300 hover:scale-105 flex flex-col ${
      isPopular
        ? 'bg-gradient-to-br from-purple-600/30 to-indigo-700/40 border-2 border-purple-400/60 shadow-lg shadow-purple-500/20'
        : 'bg-slate-800/80 border border-slate-600/40'
    }`;

    card.innerHTML = `
      ${isPopular ? '<div class="absolute -top-2 left-1/2 -translate-x-1/2 bg-purple-500 text-white text-xs font-bold py-1 px-3 rounded-full whitespace-nowrap">POPULAR</div>' : ''}
      <div class="text-center flex-1 ${isPopular ? 'pt-3' : ''}">
        <div class="w-10 h-10 mx-auto mb-2 rounded-lg flex items-center justify-center ${isPopular ? 'bg-purple-500' : 'bg-indigo-500'}">
          <svg class="w-5 h-5 text-white" fill="currentColor" viewBox="0 0 24 24">
            <path d="M21 3H3c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h5v2h8v-2h5c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 14H3V5h18v12z"/>
          </svg>
        </div>
        <h3 class="text-white font-bold text-sm mb-1">${plan.display_plan || 'TV Plan'}</h3>
        <p class="text-gray-400 text-xs mb-2">⚡ ${plan.speedDisplay || 'Ultra Speed'}</p>
        <div class="text-white text-xl font-black mb-3">KSH ${plan.price}</div>
      </div>
      <button class="tv-plan-btn w-full bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-400 hover:to-purple-400 text-white font-bold text-xs py-2.5 px-4 rounded-lg transition-all duration-200 hover:shadow-lg"
              data-price="${plan.price}"
              data-plan="${plan.name_plan}"
              data-display="${plan.display_plan}">
        Select
      </button>`;

    card.querySelector('.tv-plan-btn').addEventListener('click', (e) => {
      e.stopPropagation();
      this.selectTVPlan(plan);
    });
    return card;
  }

  selectTVPlan(plan) {
    this.selectedTVPlan = plan;

    // Highlight selected card
    document.querySelectorAll('.tv-plan-btn').forEach(btn => {
      btn.textContent = 'Select';
      btn.classList.remove('ring-2', 'ring-purple-400');
    });
    const activeBtn = document.querySelector(`.tv-plan-btn[data-plan="${plan.name_plan}"]`);
    if (activeBtn) {
      activeBtn.textContent = '✓ Selected';
      activeBtn.classList.add('ring-2', 'ring-purple-400');
    }

    // Show the detail form
    const form    = document.getElementById('tv-detail-form');
    const summary = document.getElementById('tv-selected-summary');
    if (summary) summary.textContent = `${plan.display_plan}  —  KSH ${plan.price}`;
    if (form) {
      form.classList.remove('hidden');
      form.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
  }

  async initiateTVPayment() {
    if (this.isProcessing) return;

    const macInput   = document.getElementById('tv-mac-input');
    const phoneInput = document.getElementById('tv-phone-input');
    const mac   = macInput?.value.trim();
    const phone = phoneInput?.value.trim();
    const plan  = this.selectedTVPlan;

    if (!plan) {
      this.showTVError('Please select a TV plan first.'); return;
    }
    if (!mac) {
      this.showTVError('Please enter the MAC address of the device.'); return;
    }
    // Basic MAC validation – accepts XX:XX:XX:XX:XX:XX or XX-XX-XX-XX-XX-XX
    const macRegex = /^([0-9A-Fa-f]{2}[:\-]){5}[0-9A-Fa-f]{2}$/;
    if (!macRegex.test(mac)) {
      this.showTVError('Invalid MAC address. Use format: AA:BB:CC:DD:EE:FF'); return;
    }
    if (!phone) {
      this.showTVError('Please enter the phone number to pay from.'); return;
    }

    this.isProcessing = true;
    this.showTVStatus('Sending payment request to ' + phone + '…', 'loading');

    const paymentData = {
      mac:      mac,
      Bank:     document.getElementById('Bank')?.value,
      action:   document.getElementById('action')?.value,
      plan:     plan.name_plan,
      phone:    phone,
      amount:   plan.price,
      router:   this.config.router,
      accoint1: mac,
      ip:       this.domCache.ip?.value,
    };

    try {
      const response = await fetch(this.config.lnmoapi1, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams(paymentData),
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const checkoutRequestID = await response.text();
      await this.monitorTVPayment(checkoutRequestID, mac, plan);
    } catch (err) {
      this.isProcessing = false;
      this.showTVStatus('Payment request failed: ' + err.message, 'error');
    }
  }

  async monitorTVPayment(checkoutRequestID, mac, plan) {
    const INTERVAL     = 7000;
    const MAX_ATTEMPTS = 10;
    let   attempts     = 0;

    if (this.paymentTimer) { clearInterval(this.paymentTimer); this.paymentTimer = null; }

    this.paymentTimer = setInterval(async () => {
      attempts++;
      if (attempts > MAX_ATTEMPTS) {
        clearInterval(this.paymentTimer); this.paymentTimer = null;
        this.isProcessing = false;
        this.showTVStatus('Payment timed out. Please try again.', 'error');
        return;
      }
      try {
        const res  = await fetch(this.config.lnmoapi, {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({ ref: checkoutRequestID, action: 'stkPushQuery' }),
        });
        const result = await res.json();
        if ('ResultCode' in result) {
          clearInterval(this.paymentTimer); this.paymentTimer = null;
          this.isProcessing = false;
          if (String(result.ResultCode) === '0') {
            this.showTVStatus(`✅ Payment confirmed! Internet is being activated for ${mac}. Please Check if the device has internet now, if so exit the page…`, 'success');
            // Optionally trigger verification endpoint
            if (this.config.lnmoapi4) fetch(this.config.lnmoapi4, { method: 'POST' }).catch(() => {});
          } else {
            this.showTVStatus(result.ResultDesc || 'Payment failed. Please try again.', 'error');
          }
        }
        // ResponseCode 4002 = still pending – keep polling
      } catch (err) {
        console.error('TV payment poll error:', err);
      }
    }, INTERVAL);
  }

  showTVError(msg) {
    const el = document.getElementById('tv-error-msg');
    if (el) { el.textContent = msg; el.classList.remove('hidden'); }
  }

  showTVStatus(msg, type) {
    const statusBox = document.getElementById('tv-status-box');
    const statusMsg = document.getElementById('tv-status-msg');
    const spinner   = document.getElementById('tv-status-spinner');
    const icon      = document.getElementById('tv-status-icon');
    const errEl     = document.getElementById('tv-error-msg');

    if (errEl) errEl.classList.add('hidden');
    if (statusMsg) statusMsg.textContent = msg;
    if (statusBox) statusBox.classList.remove('hidden');

    if (spinner) spinner.classList.toggle('hidden', type !== 'loading');
    if (icon) {
      icon.classList.toggle('hidden', type === 'loading');
      icon.textContent = type === 'success' ? '✅' : '❌';
    }

    // Re-enable buy button on terminal states
    const buyBtn = document.getElementById('tv-buy-btn');
    if (buyBtn && type !== 'loading') {
      buyBtn.disabled = false;
      buyBtn.textContent = 'Pay Now';
    }
  }

  // ==========================================
  // PUBLIC API
  // ==========================================

  async initializePage(routerId) {
    try {
      const { plans, config } = await this.fetchRouterData(routerId);
      this.displayPlans(plans);
      return true;
    } catch (error) {
      console.error('Page initialization failed:', error);
      this.showError('Failed to load plans. Please try again later.');
      return false;
    }
  }

  // Cleanup method
  destroy() {
    if (this.paymentTimer) {
      clearInterval(this.paymentTimer);
      this.paymentTimer = null;
    }
  }
}

// ==========================================
// GLOBAL FUNCTIONS FOR BACKWARD COMPATIBILITY
// ==========================================

// Initialize the system
let wifiPaymentSystem;

document.addEventListener('DOMContentLoaded', () => {
  wifiPaymentSystem = new WifiPaymentSystem();
});

// Legacy function support
function dvalue(value, planName) {
  if (wifiPaymentSystem) {
    wifiPaymentSystem.selectPlan(value, planName);
  }
}

async function initializePage(routerId) {
  if (wifiPaymentSystem) {
    return await wifiPaymentSystem.initializePage(routerId);
  }
  return false;
}

function fetchData(routerId) {
  if (wifiPaymentSystem) {
    return wifiPaymentSystem.fetchRouterData(routerId);
  }
}

// Called from the inline showTab() in login.html when the TV tab is opened
function loadTVPlans() {
  if (wifiPaymentSystem) {
    wifiPaymentSystem.loadTVPlans();
  }
}

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
  if (wifiPaymentSystem) {
    wifiPaymentSystem.destroy();
  }
});

// Footer insertion (keeping your obfuscated version structure)
function insertFooter() {
  const footerText = '© 2026 WIFIPAY.AFRICA. All rights reserved.';
  const container = document.getElementById('footer-container');
  if (container) {
    const p = document.createElement('p');
    p.textContent = footerText;
    p.classList.add('text-gray-500');
    container.appendChild(p);
  }
}

// Initialize footer
document.addEventListener('DOMContentLoaded', insertFooter);