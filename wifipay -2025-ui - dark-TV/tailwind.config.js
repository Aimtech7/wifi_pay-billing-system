/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './*.{html,js}', // for root directory files
    './wifipayhotspot/**/*.{html,js}', // for files in wifipayhotspot folder
  ],
  theme: {
    extend: {},
  },
  plugins: [],
};
