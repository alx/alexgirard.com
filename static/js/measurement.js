// Only load the existing analytics provider after an explicit choice.
(function () {
  'use strict';
  var key = 'analytics-opt-in';
  var id = 'G-RZD56V5JTK';
  var control = document.querySelector('#analytics-choice');
  var enabled = false;
  try {
    enabled = localStorage.getItem(key) === 'yes';
  } catch (_) { return; }
  if (control) {
    control.hidden = false;
    control.checked = enabled;
    control.addEventListener('change', function () {
      try {
        if (control.checked) localStorage.setItem(key, 'yes');
        else localStorage.removeItem(key);
      } catch (_) {
        control.checked = enabled;
        return;
      }
      window['ga-disable-' + id] = !control.checked;
      location.reload();
    });
  }
  if (!enabled || navigator.globalPrivacyControl || navigator.doNotTrack === '1') return;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', id, {
    page_location: location.origin + location.pathname,
    page_referrer: document.referrer ? new URL(document.referrer).origin : '',
    allow_google_signals: false,
    allow_ad_personalization_signals: false
  });
  var tag = document.createElement('script');
  tag.async = true;
  tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
  document.head.appendChild(tag);
})();
