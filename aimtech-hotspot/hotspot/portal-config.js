/**
 * Aimtech WiFiPay Captive Portal Configuration
 * Safe public configuration object. NO secrets or credentials allowed.
 */
window.AIMTECH_PORTAL_CONFIG = {
  // Base URL of Aimtech WiFiPay Backend API
  WIFIPAY_API_BASE_URL: "http://localhost:8000",
  
  // Public Portal Branding & Contacts
  PORTAL_TITLE: "Aimtech High-Speed Wi-Fi",
  CUSTOMER_CARE_PHONE: "0705823941",
  CURRENCY: "KES",
  
  // Polling Configuration (in milliseconds)
  POLL_INTERVALS: [2000, 3000, 5000, 5000, 10000],
  MAX_POLL_ATTEMPTS: 12
};
