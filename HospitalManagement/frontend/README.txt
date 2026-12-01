
QUICK START (Windows)   -> double-click start_all.bat (in the folder that holds both projects)
  It opens the backend (auto-restarting) and the frontend, then the login page.
  Keep BOTH black windows open while you use the site.

IF YOU SEE "server is not running"  -> the Django window was closed/stopped. Run start_backend.bat again.
IF YOU SEE "blocked ... CORS/host" -> open the site via http://127.0.0.1:5500 (not file://, not a different port).
IF LOGIN SAYS "Invalid username or password" -> the password is wrong. Reset it (backend folder):
    venv\Scripts\python manage.py repair_accounts --admin zainab --admin-password "NewPass#123"
    venv\Scripts\python manage.py repair_accounts --doctor doctor1 --doctor-password "NewPass#123"
  Demo doctors for the 4 doctor-login pages (imran, farah, bilal, sana):
    venv\Scripts\python manage.py repair_accounts --seed-demo --demo-password "Doctor#12345"
  Health check any time:  http://127.0.0.1:8000/api/health/   ->  {"status": "ok"}

MediCare - Hospital Management System (frontend connected to Django API)

HOW TO RUN
  1) Backend (the separate Django project folder, named HospitalManagement in the original setup):
       Open a terminal in the folder containing manage.py. This frontend checkout does not include
       the Django project, so the backend must be present separately.
       python manage.py migrate
       python manage.py runserver        -> http://127.0.0.1:8000
     For access from another device, run: python manage.py runserver 0.0.0.0:8000
  2) Frontend (this folder): open with VS Code "Live Server" (or: python -m http.server 5500)
       then open  http://127.0.0.1:5500/pages/login.html
     Do NOT open the HTML files by double-click (file://), the API needs a web origin.
  3) Login with your Django superuser (e.g. zainab). Doctors use pages/doctor-login.html.

  API address: http://<frontend-host>:8000/api by default (for example, http://127.0.0.1:8000/api).
  To use a different backend host, define window.MEDICARE_API_URL before js/api.js.
  When testing from another device, run Django bound to 0.0.0.0 and set MEDICARE_API_URL to the
  computer's reachable address; 127.0.0.1 always refers to the device running the browser.
  The API connection error means the browser could not complete the request. The most common cause
  is Django not running (or stopping); a CORS rejection is also possible. Keep the Django runserver
  terminal open while using the site. This frontend cannot restart Django or change its CORS settings.

WHAT IS CONNECTED (portal/ pages, admin only)
  Dashboard      live counts, weekly appointment chart, room availability, upcoming appointments,
                 sidebar counters and alert bell (low stock, pending approvals, unpaid bills)
  Patients, Doctors, Nurses, Staff, Cashiers, Departments, Rooms, Appointments, Admissions,
  Medicines, Prescriptions, Bills, Payments:
                 list + search + filters + paging + Add + Edit + Delete (server validation errors are shown)
  Appointments   Approve / Reject / Cancel / Complete buttons
  Admissions     Discharge button
  Medicines      Add stock / Remove stock buttons
  Bills          items list; totals, balance and status are calculated by the server
  Prescriptions  medicine rows (dosage, frequency, days, quantity)
  Admins         shows the signed-in administrator
  Login / Logout token login, role check (admin vs doctor), logout revokes the token
  Doctor login   pages/doctor-login-*.html sign in with the real doctor account (created in Doctors page).
                 Additional doctors appear on the doctor login page after the admin opens the Doctors page;
                 their credentials lead to the shared doctor dashboard. The dashboard shows the signed-in
                 doctor's profile, appointments, linked patients, admissions, prescriptions and summary counts
                 using read-only, doctor-scoped API endpoints.
  Public pages   Active departments and doctors load from public read-only API endpoints. Appointment
                 requests create a patient record and a Pending appointment visible to admins and the
                 assigned doctor's dashboard. The Doctor Panels page lists active doctors from the admin API.

NOT CONNECTED (the backend has no endpoint for it)
  - doctor/imran.html, farah.html, bilal.html and sana.html remain old sample-data pages; doctor logins now
    open doctor/dashboard.html instead
  - portal/doctor-*.html "Doctor Panels" preview pages, Help page
  - pages/create-account.html (the API cannot create admin accounts; use: python manage.py createsuperuser)

FILES
  js/api.js      API client (token, errors, GET/POST/PATCH/DELETE helpers)
  js/portal.js   one engine for all portal pages; each page is described by a small config
  js/doctor.js   session guard + logout for doctor panel pages
