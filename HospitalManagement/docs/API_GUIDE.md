# MediCare Hospital Management — Admin Backend API Guide
*(Roman Urdu + English)*

## 1. Setup (sirf pehli dafa)
```bash
# project folder mein (jahan manage.py hai), apna venv activate karein
python manage.py migrate        # naye hospital tables banata hai. Purana data (users/tokens) safe rehta hai
python manage.py runserver      # server http://127.0.0.1:8000 par chalega
python manage.py test hospital  # (optional) 15 automated tests chalata hai
```
> Naya package install karne ki zaroorat **nahi** — sirf Django + DRF jo pehle se hain.

## 1a. Frontend kholne se pehle API start karein (har dafa)
Windows PowerShell mein backend folder par ja kar chalayein:
```powershell
.\start_api.ps1
```
Script pehle check karta hai ke API pehle se chal rahi hai; warna Django ko background mein start karta hai aur ready hone tak wait karta hai. Frontend ko VS Code Live Server se kholein. Server logs `django-server.log` aur `django-server-error.log` mein milte hain.

Connection error aaye to pehle `http://127.0.0.1:8000/api/` browser mein kholein aur `django-server-error.log` dekhein. Error ka matlab hai backend start nahi hua ya band ho gaya; is project ki development settings mein CORS pehle se enabled hai. Agar `venv` ka Python path invalid ho, usay dobara banayein aur Django/DRF install karein, phir `start_api.ps1` chalayein.

## 2. Thunder Client mein sab APIs import karna
1. Thunder Client → **Collections** → ⋯ → **Import** → file chunein: `docs/MediCare_Admin_API.postman_collection.json`
2. Collection mein 116 ready requests hain (folders: Auth, Patients, Doctors, ... Reports).
3. Collection ke **variables** mein `base_url` = `http://127.0.0.1:8000` hai, aur `token` mein login se mila token paste karein.
4. Pehle **1 Auth → Login (Admin)** chalayein (username `zainab` + apna password), response ka `token` copy karke `token` variable mein daal dein.
5. Har request ke header mein `Authorization: Token {{token}}` pehle se laga hua hai.

> ⚠️ Header **`Token`** likhna hai, `Bearer` nahi (aap ka project DRF Token Authentication use karta hai).

## 3. Roles aur Security
| Cheez | Rule |
|---|---|
| Admin | Superuser account (aap ka `zainab`). Sab `/api/admin/...` APIs sirf Admin ke liye |
| Doctor | Admin API se banta hai (User + group `Doctor` + profile). Doctor `/api/admin/...` khole to **403** |
| Bina token | **401** |
| Nurse / Staff / Cashier | Sirf records, login nahi |

## 4. Response ka format (har API ka ek jaisa)
**Success**
```json
{ "success": true, "message": "Created successfully.", "data": { ... } }
```
**List (pagination ke saath)** — `?page=2&page_size=20`
```json
{ "success": true, "message": "...", "pagination": {"count": 13, "page_size": 10, "total_pages": 2,
  "current_page": 1, "next": "...", "previous": null}, "data": [ ... ] }
```
**Error**
```json
{ "success": false, "message": "Validation failed. Please check the data you sent.",
  "errors": { "phone": ["This field is required."] } }
```
Status codes: `200` OK, `201` Created, `204` Deleted (body khali), `400` galat data, `401` token nahi/galat, `403` permission nahi, `404` record nahi mila, `500` server error.

Delete par agar record kisi aur record se juda ho (e.g. patient ki appointments hain) to **400** milta hai, data safe rehta hai.

## 5. Auth APIs (`/api/...`)
| Method | URL | Kaam |
|---|---|---|
| POST | `/api/auth/login/` (purana `/api/login/` bhi chalta hai) | Login, token milta hai |
| GET | `/api/auth/me/` | Logged-in user ki info + role |
| POST | `/api/auth/refresh/` | Naya token, purana band |
| POST | `/api/auth/logout/` | Token revoke |

Login body: `{"username": "zainab", "password": "..."}`

## 6. Admin APIs — base `/api/admin/`
Har resource mein: `GET list`, `POST create`, `GET /<id>/`, `PUT /<id>/`, `PATCH /<id>/`, `DELETE /<id>/`, plus `?search=` aur `?ordering=` (e.g. `?ordering=-id`).

| Resource | URL | Filters (`?key=value`) | Extra endpoints |
|---|---|---|---|
| Dashboard | `dashboard/` | — | GET only |
| Patients | `patients/` | `gender`, `blood_group` | — |
| Doctors | `doctors/` | `department`, `specialization`, `gender`, `is_active` | `POST <id>/deactivate/`, `POST <id>/activate/` |
| Nurses | `nurses/` | `department`, `shift`, `gender`, `is_active` | — |
| Staff | `staff/` | `role`, `department`, `gender`, `is_active` | — |
| Cashiers | `cashiers/` | `department`, `gender`, `is_active` | role khud `Cashier` set hota hai |
| Departments | `departments/` | `is_active` | — |
| Rooms | `rooms/` | `status`, `room_type`, `floor`, `department` | `GET available/`, `GET occupied/`, `POST <id>/status/` |
| Appointments | `appointments/` | `status`, `doctor`, `patient`, `date`, `date_from`, `date_to`, `department` | `POST <id>/approve/`, `reject/`, `cancel/`, `status/` |
| Admissions | `admissions/` | `status`, `patient`, `room`, `doctor`, `date_from`, `date_to` | `POST <id>/discharge/`, `POST <id>/assign-room/` |
| Prescriptions | `prescriptions/` | `patient`, `doctor`, `appointment`, `date_from`, `date_to` | medicines `items` ke andar |
| Medicines | `medicines/` | `category`, `is_active` | `GET low-stock/`, `POST <id>/stock/` |
| Bills | `bills/` | `status`, `patient`, `appointment`, `admission`, `date_from`, `date_to` | `GET pending/` |
| Payments | `payments/` | `bill`, `method`, `patient`, `date`, `date_from`, `date_to` | `GET pending/` (DELETE nahi hota) |

### Reports (sab GET)
| URL | Kaam |
|---|---|
| `reports/appointments/?period=daily` ya `monthly` (`date_from`, `date_to` optional) | Appointments count + status breakdown |
| `reports/revenue/?period=daily` ya `monthly` | Revenue (receive hui payments) |
| `reports/payments/` | Payment methods ka hisaab + pending amount |
| `reports/rooms/` | Room/bed occupancy |
| `reports/departments/` | Department-wise doctors, nurses, rooms, appointments |
| `reports/recent-activities/?limit=20` | Recent activity log |

## 7. Business rules (jo API khud check karti hai)
- **Doctor create**: `username`, `password` (strong, 8+), `email`, `first_name`, `specialization` zaroori. `username` baad mein change nahi hota. Password admin `PATCH` se reset kar sakta hai (purana token khatam). Deactivate karne par doctor login nahi kar sakta.
- **Appointment**: past date nahi; same doctor ke same date+time par Pending/Approved dobara nahi; deactivated doctor ke saath nahi.
  Status flow: `Pending → Approved/Rejected/Cancelled`, `Approved → Completed/Cancelled`.
- **Room status**: `Occupied` khud admission se set hota hai. Admin sirf `Available` ya `Maintenance` set kar sakta hai (occupied room Maintenance mein nahi ja sakta).
- **Admission**: ek patient ek waqt mein ek hi admission; room full ya maintenance ho to reject. Discharge / room change par room status khud update hota hai.
- **Bill**: `items` bhejein (`description`, `quantity`, `unit_price`). `subtotal`, `total_amount`, `paid_amount`, `balance`, `status (Unpaid/Partial/Paid)` **khud calculate** hote hain. `total = subtotal − discount + tax`. Payment ho chuki ho to bill delete nahi hota, aur total paid amount se kam nahi ho sakta.
- **Payment**: amount > 0 aur bill ke balance se zyada nahi. Payment add/edit hone par bill ka status khud update.
- **Prescription**: kam az kam 1 medicine item; `PATCH` mein `items` bhejein to purani list replace hoti hai. Agar `appointment` diya to patient/doctor wahi hon.
- **Medicine stock**: `POST medicines/<id>/stock/` body `{"action": "add"|"remove"|"set", "quantity": 50}`. Low stock = `quantity <= low_stock_threshold`.

## 8. Example: pehla complete flow (Thunder Client)
1. `POST /api/auth/login/` → token copy.
2. `POST /api/admin/departments/` `{"name":"Cardiology"}`
3. `POST /api/admin/doctors/` (body collection mein hai) → doctor + login account ban gaya.
4. `POST /api/admin/patients/` → `code` jaise `PAT-00001` khud ban jata hai.
5. `POST /api/admin/appointments/` → `POST /api/admin/appointments/1/approve/`
6. `POST /api/admin/bills/` → `POST /api/admin/payments/` → `GET /api/admin/dashboard/`

## 9. Common errors
| Error | Matlab / Hal |
|---|---|
| 401 `Authentication credentials were not provided` | Header `Authorization: Token <token>` lagayein (Bearer nahi) |
| 401 jab pehle chal raha tha | Token refresh/logout se purana ho gaya — dobara login |
| 403 | Aap Doctor account se Admin API chala rahe hain |
| 400 + `errors` | `errors` mein field-wise wajah likhi hoti hai |
| 400 "cannot be deleted..." | Record doosre records se juda hai; pehle woh hatayein ya Doctor ko deactivate karein |
| 404 on list `?page=99` | Us page par data hi nahi |
| `no such table: hospital_...` | `python manage.py migrate` chalana bhool gaye |
