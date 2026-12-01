MEDICARE - HOW TO RUN (one step)

1. Double-click  RUN_PROJECT.bat
   (first time it installs Django automatically - needs internet, takes ~1-2 minutes)
2. Your browser opens  http://127.0.0.1:8000/   -> the website. Keep the black window open.

LOGINS
  Admin  : noor / noor123      or   zainab / zainab12      (pages/login.html)
  Doctor : imran | farah | bilal | sana | doctor1   password: Doctor#12345

Everything (website + API) now runs from ONE address, so the "Could not reach the hospital API" /
CORS problem cannot happen any more. Do NOT open the HTML files by double-click or from another server.
If it ever says "server is not running": the black window was closed -> double-click RUN_PROJECT.bat again.
Health check: http://127.0.0.1:8000/api/health/
