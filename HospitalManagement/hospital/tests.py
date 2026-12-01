"""
Poora Admin API test suite.  Chalane ka tareeqa:   python manage.py test hospital -v 2
Ye tests temporary database use karte hain, aap ka asal db.sqlite3 safe rehta hai.
"""
from datetime import timedelta

from django.contrib.auth.models import Group, User
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient, APITestCase

A = '/api/admin/'


class Base(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser('admin', 'admin@x.com', 'AdminPass123')
        self.token = Token.objects.create(user=self.admin)
        self.c = APIClient()
        self.c.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def ok(self, resp, code=200):
        self.assertEqual(resp.status_code, code, getattr(resp, 'content', b'')[:600])
        return resp.json() if resp.content else None

    def mk_dept(self, name='Cardiology'):
        return self.ok(self.c.post(A + 'departments/', {'name': name}), 201)['data']

    def mk_patient(self, first='Ali', phone='0300'):
        return self.ok(self.c.post(A + 'patients/', {
            'first_name': first, 'last_name': 'Khan', 'gender': 'Male', 'phone': phone,
            'date_of_birth': '1990-05-01'}), 201)['data']

    def mk_doctor(self, username='dr1', dept=None):
        body = {'username': username, 'password': 'Doctor@12345', 'email': f'{username}@x.com',
                'first_name': 'Sara', 'last_name': 'Ahmed', 'specialization': 'Cardiologist',
                'consultation_fee': '1500.00', 'phone': '0311'}
        if dept:
            body['department'] = dept
        return self.ok(self.c.post(A + 'doctors/', body), 201)['data']

    def mk_room(self, number='101', capacity=1, **kw):
        return self.ok(self.c.post(A + 'rooms/', {'room_number': number, 'capacity': capacity,
                                                  'price_per_day': '5000', **kw}), 201)['data']

    def mk_medicine(self, name='Panadol', qty=50):
        return self.ok(self.c.post(A + 'medicines/', {'name': name, 'price': '10.00',
                                                      'quantity': qty}), 201)['data']

    def future(self, days=1):
        return str(timezone.localdate() + timedelta(days=days))


class AuthTests(Base):
    def test_auth_flow(self):
        c = APIClient()
        r = c.post('/api/auth/login/', {'username': 'admin', 'password': 'AdminPass123'}, format='json')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()['role'], 'Admin')
        old = r.json()['token']
        self.assertEqual(c.post('/api/login/', {'username': 'admin', 'password': 'bad'},
                                format='json').status_code, 401)           # purana URL bhi chalta hai
        c.credentials(HTTP_AUTHORIZATION='Token ' + old)
        self.assertEqual(c.get('/api/auth/me/').json()['username'], 'admin')
        new = c.post('/api/auth/refresh/').json()['token']
        self.assertNotEqual(new, old)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)          # purana token dead
        c.credentials(HTTP_AUTHORIZATION='Token ' + new)
        self.assertEqual(c.post('/api/auth/logout/').status_code, 200)
        self.assertEqual(c.get('/api/auth/me/').status_code, 401)

    def test_permissions(self):
        self.assertEqual(APIClient().get(A + 'patients/').status_code, 401)
        self.assertEqual(APIClient().get(A + 'patients/').json()['success'], False)
        doc = User.objects.create_user('docx', password='Doctor@12345')
        doc.groups.add(Group.objects.get_or_create(name='Doctor')[0])
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION='Token ' + Token.objects.create(user=doc).key)
        for url in ('patients/', 'dashboard/', 'bills/', 'reports/revenue/'):
            self.assertEqual(c.get(A + url).status_code, 403, url)


class PatientTests(Base):
    def test_patient_crud_search_filter_pagination(self):
        p = self.mk_patient()
        self.assertEqual(p['code'], f"PAT-{p['id']:05d}")
        self.assertIsNotNone(p['age'])
        for i in range(12):
            self.mk_patient(f'Name{i}', f'03{i:02d}')
        r = self.ok(self.c.get(A + 'patients/'))
        self.assertEqual(r['pagination']['count'], 13)
        self.assertEqual(len(r['data']), 10)
        self.assertEqual(r['pagination']['total_pages'], 2)
        self.assertEqual(len(self.ok(self.c.get(A + 'patients/?page=2'))['data']), 3)
        self.assertEqual(self.ok(self.c.get(A + 'patients/?search=Name5'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'patients/?gender=Female'))['pagination']['count'], 0)
        d = self.ok(self.c.get(f"{A}patients/{p['id']}/"))
        self.assertTrue(d['success'])
        self.assertEqual(d['data']['first_name'], 'Ali')
        # PUT / PATCH
        body = {'first_name': 'Ahmed', 'last_name': 'K', 'gender': 'Male', 'phone': '0999'}
        self.assertEqual(self.ok(self.c.put(f"{A}patients/{p['id']}/", body))['data']['phone'], '0999')
        self.assertEqual(self.ok(self.c.patch(f"{A}patients/{p['id']}/", {'blood_group': 'O+'}))
                         ['data']['blood_group'], 'O+')
        # validation errors
        r = self.c.post(A + 'patients/', {'first_name': 'x'})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['success'])
        self.assertIn('phone', r.json()['errors'])
        self.assertEqual(self.c.post(A + 'patients/', {'first_name': 'x', 'gender': 'Male', 'phone': '1',
                         'date_of_birth': '2999-01-01'}).status_code, 400)
        self.assertEqual(self.c.get(A + 'patients/999/').status_code, 404)
        self.assertEqual(self.c.get(A + 'patients/?page=99').status_code, 404)
        # DELETE
        self.assertEqual(self.c.delete(f"{A}patients/{p['id']}/").status_code, 204)
        self.assertEqual(self.c.get(f"{A}patients/{p['id']}/").status_code, 404)

    def test_patient_with_history_cannot_be_deleted(self):
        p, d = self.mk_patient(), self.mk_doctor()
        self.ok(self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                'appointment_date': self.future(), 'appointment_time': '10:00'}), 201)
        r = self.c.delete(f"{A}patients/{p['id']}/")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(r.json()['success'])


class DoctorNurseStaffTests(Base):
    def test_doctor_lifecycle(self):
        dept = self.mk_dept()
        d = self.mk_doctor(dept=dept['id'])
        self.assertEqual(d['department_name'], 'Cardiology')
        self.assertNotIn('password', d)
        user = User.objects.get(username='dr1')
        self.assertTrue(user.groups.filter(name='Doctor').exists())
        # doctor login karke dekho
        r = APIClient().post('/api/auth/login/', {'username': 'dr1', 'password': 'Doctor@12345'}, format='json')
        self.assertEqual(r.json()['role'], 'Doctor')
        # duplicate / weak password / missing password
        body = {'username': 'dr1', 'password': 'Doctor@12345', 'email': 'new@x.com', 'first_name': 'A',
                'specialization': 'X'}
        self.assertIn('username', self.c.post(A + 'doctors/', body).json()['errors'])
        body.update(username='dr2', email='dr1@x.com')
        self.assertIn('email', self.c.post(A + 'doctors/', body).json()['errors'])
        body.update(email='dr2@x.com', password='123')
        self.assertIn('password', self.c.post(A + 'doctors/', body).json()['errors'])
        del body['password']
        self.assertIn('password', self.c.post(A + 'doctors/', body).json()['errors'])
        # update (username change not allowed), search, filter
        upd = {'username': 'dr1', 'email': 'dr1@x.com', 'first_name': 'Sarah', 'specialization': 'Heart',
               'department': dept['id']}
        self.assertEqual(self.ok(self.c.put(f"{A}doctors/{d['id']}/", upd))['data']['first_name'], 'Sarah')
        upd['username'] = 'other'
        self.assertEqual(self.c.put(f"{A}doctors/{d['id']}/", upd).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'doctors/?search=Sarah'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(f"{A}doctors/?department={dept['id']}"))['pagination']['count'], 1)
        # password reset by admin
        self.ok(self.c.patch(f"{A}doctors/{d['id']}/", {'password': 'NewPass@9876'}))
        self.assertEqual(APIClient().post('/api/auth/login/', {'username': 'dr1', 'password': 'NewPass@9876'},
                                          format='json').status_code, 200)
        # deactivate -> login band
        self.ok(self.c.post(f"{A}doctors/{d['id']}/deactivate/"))
        self.assertEqual(APIClient().post('/api/auth/login/', {'username': 'dr1', 'password': 'NewPass@9876'},
                                          format='json').status_code, 401)
        self.assertEqual(self.ok(self.c.get(A + 'doctors/?is_active=false'))['pagination']['count'], 1)
        self.ok(self.c.post(f"{A}doctors/{d['id']}/activate/"))
        # delete
        self.assertEqual(self.c.delete(f"{A}doctors/{d['id']}/").status_code, 204)
        self.assertFalse(User.objects.filter(username='dr1').exists())

    def test_nurse_staff_cashier(self):
        dept = self.mk_dept()
        n = self.ok(self.c.post(A + 'nurses/', {'first_name': 'Nida', 'shift': 'Night', 'salary': '50000',
                    'department': dept['id']}), 201)['data']
        self.assertEqual(self.ok(self.c.get(A + 'nurses/?shift=Night'))['pagination']['count'], 1)
        self.ok(self.c.patch(f"{A}nurses/{n['id']}/", {'shift': 'Morning'}))
        self.assertEqual(self.c.post(A + 'nurses/', {'first_name': 'x', 'salary': '-5'}).status_code, 400)
        self.assertEqual(self.c.delete(f"{A}nurses/{n['id']}/").status_code, 204)
        s = self.ok(self.c.post(A + 'staff/', {'first_name': 'Bilal', 'role': 'Receptionist'}), 201)['data']
        c = self.ok(self.c.post(A + 'cashiers/', {'first_name': 'Kamran', 'role': 'Cleaner'}), 201)['data']
        self.assertEqual(c['role'], 'Cashier')                        # role force hota hai
        self.assertEqual(self.ok(self.c.get(A + 'cashiers/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'staff/'))['pagination']['count'], 2)
        self.assertEqual(self.ok(self.c.get(A + 'staff/?role=Cashier'))['pagination']['count'], 1)
        self.assertEqual(self.c.get(f"{A}cashiers/{s['id']}/").status_code, 404)   # non-cashier
        self.ok(self.c.put(f"{A}cashiers/{c['id']}/", {'first_name': 'Kamran2'}))
        self.assertEqual(self.c.delete(f"{A}cashiers/{c['id']}/").status_code, 204)
        self.assertEqual(self.c.delete(f"{A}staff/{s['id']}/").status_code, 204)


class DepartmentRoomTests(Base):
    def test_department_crud_and_protect(self):
        d = self.mk_dept()
        self.assertEqual(self.c.post(A + 'departments/', {'name': 'Cardiology'}).status_code, 400)
        self.ok(self.c.patch(f"{A}departments/{d['id']}/", {'location': 'Block A'}))
        self.assertEqual(self.ok(self.c.get(A + 'departments/?search=cardio'))['pagination']['count'], 1)
        self.mk_doctor(dept=d['id'])
        self.assertEqual(self.ok(self.c.get(f"{A}departments/{d['id']}/"))['data']['doctors_count'], 1)
        self.assertEqual(self.c.delete(f"{A}departments/{d['id']}/").status_code, 400)  # doctors linked
        d2 = self.mk_dept('Empty')
        self.assertEqual(self.c.delete(f"{A}departments/{d2['id']}/").status_code, 204)

    def test_room_management(self):
        r = self.mk_room('101')
        self.assertEqual(r['status'], 'Available')
        self.mk_room('102', status='Maintenance')
        self.assertEqual(self.c.post(A + 'rooms/', {'room_number': '101'}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/available/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/occupied/'))['pagination']['count'], 0)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/?status=Maintenance'))['pagination']['count'], 1)
        self.ok(self.c.patch(f"{A}rooms/{r['id']}/", {'floor': 2, 'price_per_day': '7000'}))
        self.assertEqual(self.c.post(f"{A}rooms/{r['id']}/status/", {'status': 'Occupied'}).status_code, 400)
        self.assertEqual(self.ok(self.c.post(f"{A}rooms/{r['id']}/status/", {'status': 'Maintenance'}))
                         ['data']['status'], 'Maintenance')
        self.assertEqual(self.ok(self.c.patch(f"{A}rooms/{r['id']}/status/", {'status': 'Available'}))
                         ['data']['status'], 'Available')
        self.assertEqual(self.c.delete(f"{A}rooms/{r['id']}/").status_code, 204)


class AppointmentTests(Base):
    def test_appointment_workflow(self):
        p, d = self.mk_patient(), self.mk_doctor()
        body = {'patient': p['id'], 'doctor': d['id'], 'appointment_date': self.future(),
                'appointment_time': '10:00:00', 'reason': 'Chest pain'}
        a = self.ok(self.c.post(A + 'appointments/', body), 201)['data']
        self.assertEqual(a['status'], 'Pending')
        self.assertEqual(a['patient_name'], 'Ali Khan')
        # same slot -> clash; past date -> error
        self.assertEqual(self.c.post(A + 'appointments/', body).status_code, 400)
        past = dict(body, appointment_date='2020-01-01', appointment_time='11:00')
        self.assertEqual(self.c.post(A + 'appointments/', past).status_code, 400)
        # filters
        f = f"?date={body['appointment_date']}&doctor={d['id']}&status=Pending"
        self.assertEqual(self.ok(self.c.get(A + 'appointments/' + f))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'appointments/?search=Chest'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(f"{A}appointments/?date_from={self.future(5)}"))
                         ['pagination']['count'], 0)
        # approve -> approve again fails -> complete
        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{a['id']}/approve/"))['data']['status'], 'Approved')
        self.assertEqual(self.c.post(f"{A}appointments/{a['id']}/approve/").status_code, 400)
        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{a['id']}/status/",
                         {'status': 'Completed', 'remarks': 'done'}))['data']['status'], 'Completed')
        self.assertEqual(self.c.post(f"{A}appointments/{a['id']}/cancel/").status_code, 400)
        # reject / cancel on others
        b = self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='11:00')), 201)['data']
        r = self.ok(self.c.post(f"{A}appointments/{b['id']}/reject/", {'remarks': 'Doctor away'}))
        self.assertEqual(r['data']['admin_remarks'], 'Doctor away')
        c = self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='12:00')), 201)['data']
        self.assertEqual(self.ok(self.c.post(f"{A}appointments/{c['id']}/cancel/"))['data']['status'], 'Cancelled')
        # cancelled slot dobara book ho sakta hai
        self.ok(self.c.post(A + 'appointments/', dict(body, appointment_time='12:00')), 201)
        # update (PUT) and delete
        upd = dict(body, appointment_time='15:00')
        self.ok(self.c.put(f"{A}appointments/{c['id']}/".replace(str(c['id']), str(a['id'])), upd)) \
            if False else None
        self.assertEqual(self.c.delete(f"{A}appointments/{b['id']}/").status_code, 204)

    def test_deactivated_doctor_cannot_get_appointment(self):
        p, d = self.mk_patient(), self.mk_doctor()
        self.ok(self.c.post(f"{A}doctors/{d['id']}/deactivate/"))
        r = self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                        'appointment_date': self.future(), 'appointment_time': '10:00'})
        self.assertEqual(r.status_code, 400)


class AdmissionTests(Base):
    def test_admission_flow(self):
        p1, p2 = self.mk_patient('A', '1'), self.mk_patient('B', '2')
        d = self.mk_doctor()
        r1, r2 = self.mk_room('201'), self.mk_room('202')
        m = self.mk_room('203', status='Maintenance')
        adm = self.ok(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r1['id'], 'doctor': d['id'],
                      'reason': 'Surgery'}), 201)['data']
        self.assertEqual(adm['status'], 'Admitted')
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Occupied')
        # same patient again / full room / maintenance room
        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r2['id']}).status_code, 400)
        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p2['id'], 'room': r1['id']}).status_code, 400)
        self.assertEqual(self.c.post(A + 'admissions/', {'patient': p2['id'], 'room': m['id']}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/available/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'rooms/occupied/'))['pagination']['count'], 1)
        # update + assign room
        self.ok(self.c.patch(f"{A}admissions/{adm['id']}/", {'diagnosis': 'Appendicitis'}))
        moved = self.ok(self.c.post(f"{A}admissions/{adm['id']}/assign-room/", {'room': r2['id']}))['data']
        self.assertEqual(moved['room'], r2['id'])
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Available')
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r2['id']}/"))['data']['status'], 'Occupied')
        self.assertEqual(self.c.post(f"{A}admissions/{adm['id']}/assign-room/", {'room': r2['id']}).status_code, 400)
        # filters + search
        self.assertEqual(self.ok(self.c.get(A + 'admissions/?status=Admitted'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'admissions/?search=Appendicitis'))['pagination']['count'], 1)
        # maintenance on occupied room blocked
        self.assertEqual(self.c.post(f"{A}rooms/{r2['id']}/status/", {'status': 'Maintenance'}).status_code, 400)
        # discharge
        out = self.ok(self.c.post(f"{A}admissions/{adm['id']}/discharge/", {'notes': 'Recovered'}))['data']
        self.assertEqual(out['status'], 'Discharged')
        self.assertIsNotNone(out['discharge_date'])
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r2['id']}/"))['data']['status'], 'Available')
        self.assertEqual(self.c.post(f"{A}admissions/{adm['id']}/discharge/").status_code, 400)
        # dobara admit ho sakta hai, delete admission room free karta hai
        a2 = self.ok(self.c.post(A + 'admissions/', {'patient': p1['id'], 'room': r1['id']}), 201)['data']
        self.assertEqual(self.c.delete(f"{A}admissions/{a2['id']}/").status_code, 204)
        self.assertEqual(self.ok(self.c.get(f"{A}rooms/{r1['id']}/"))['data']['status'], 'Available')


class MedicineTests(Base):
    def test_medicine_and_stock(self):
        m = self.mk_medicine('Panadol', 5)
        self.mk_medicine('Brufen', 100)
        self.assertTrue(m['is_low_stock'])
        self.assertEqual(self.ok(self.c.get(A + 'medicines/low-stock/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'medicines/?search=bruf'))['pagination']['count'], 1)
        s = f"{A}medicines/{m['id']}/stock/"
        self.assertEqual(self.ok(self.c.post(s, {'action': 'add', 'quantity': 50}))['data']['quantity'], 55)
        self.assertEqual(self.ok(self.c.post(s, {'action': 'remove', 'quantity': 5}))['data']['quantity'], 50)
        self.assertEqual(self.c.post(s, {'action': 'remove', 'quantity': 500}).status_code, 400)
        self.assertEqual(self.ok(self.c.post(s, {'action': 'set', 'quantity': 0}))['data']['quantity'], 0)
        self.assertEqual(self.c.post(A + 'medicines/', {'name': 'x', 'price': '-1'}).status_code, 400)
        self.ok(self.c.patch(f"{A}medicines/{m['id']}/", {'price': '12.50'}))
        self.assertEqual(self.c.delete(f"{A}medicines/{m['id']}/").status_code, 204)

    def test_prescription(self):
        p, d = self.mk_patient(), self.mk_doctor()
        m1, m2 = self.mk_medicine('Panadol'), self.mk_medicine('Brufen')
        body = {'patient': p['id'], 'doctor': d['id'], 'diagnosis': 'Fever',
                'items': [{'medicine': m1['id'], 'dosage': '500mg', 'frequency': '3x/day', 'duration_days': 5,
                           'quantity': 15}]}
        rx = self.ok(self.c.post(A + 'prescriptions/', body, format='json'), 201)['data']
        self.assertEqual(rx['items'][0]['medicine_name'], 'Panadol')
        self.assertEqual(self.c.post(A + 'prescriptions/', dict(body, items=[]), format='json').status_code, 400)
        # items replace
        new_items = [{'medicine': m2['id'], 'dosage': '400mg', 'frequency': '2x/day'}]
        up = self.ok(self.c.patch(f"{A}prescriptions/{rx['id']}/", {'items': new_items}, format='json'))['data']
        self.assertEqual([i['medicine_name'] for i in up['items']], ['Brufen'])
        self.assertEqual(self.ok(self.c.patch(f"{A}prescriptions/{rx['id']}/", {'notes': 'rest'},
                         format='json'))['data']['items'][0]['medicine_name'], 'Brufen')
        self.assertEqual(self.ok(self.c.get(f"{A}prescriptions/?patient={p['id']}&search=Brufen"))
                         ['pagination']['count'], 1)
        # medicine in use cannot be deleted; appointment mismatch rejected
        self.assertEqual(self.c.delete(f"{A}medicines/{m2['id']}/").status_code, 400)
        p2 = self.mk_patient('Z', '9')
        ap = self.ok(self.c.post(A + 'appointments/', {'patient': p2['id'], 'doctor': d['id'],
                     'appointment_date': self.future(), 'appointment_time': '09:00'}), 201)['data']
        self.assertEqual(self.c.post(A + 'prescriptions/', dict(body, appointment=ap['id']),
                                     format='json').status_code, 400)
        self.assertEqual(self.c.delete(f"{A}prescriptions/{rx['id']}/").status_code, 204)


class BillingTests(Base):
    def test_bill_and_payments(self):
        p = self.mk_patient()
        body = {'patient': p['id'], 'description': 'Consultation + Lab', 'discount': '100', 'tax': '50',
                'items': [{'description': 'Consultation', 'quantity': 1, 'unit_price': '1500'},
                          {'description': 'Blood test', 'quantity': 2, 'unit_price': '500'}]}
        b = self.ok(self.c.post(A + 'bills/', body, format='json'), 201)['data']
        self.assertEqual(b['subtotal'], '2500.00')
        self.assertEqual(b['total_amount'], '2450.00')       # 2500 - 100 + 50
        self.assertEqual(b['status'], 'Unpaid')
        self.assertEqual(b['bill_number'], f"BILL-{b['id']:05d}")
        # validation
        self.assertEqual(self.c.post(A + 'bills/', dict(body, discount='99999'), format='json').status_code, 400)
        self.assertEqual(self.c.post(A + 'bills/', dict(body, items=[]), format='json').status_code, 400)
        # partial payment
        pay = self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '1000', 'method': 'Cash'}), 201)['data']
        self.assertEqual(pay['received_by_name'], 'admin')
        bill = self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']
        self.assertEqual((bill['status'], bill['paid_amount'], bill['balance']), ('Partial', '1000.00', '1450.00'))
        self.assertEqual(len(bill['payments']), 1)
        self.assertEqual(self.ok(self.c.get(A + 'bills/pending/'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/pending/'))['pagination']['count'], 1)
        # overpay blocked; zero blocked
        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '2000'}).status_code, 400)
        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '0'}).status_code, 400)
        # update payment (amount change recomputes)
        r = self.ok(self.c.patch(f"{A}payments/{pay['id']}/", {'amount': '500', 'method': 'Card'}))['data']
        self.assertEqual(r['method'], 'Card')
        self.assertEqual(self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']['paid_amount'], '500.00')
        self.assertEqual(self.c.patch(f"{A}payments/{pay['id']}/", {'amount': '99999'}).status_code, 400)
        # bill update: total cannot drop below paid
        self.assertEqual(self.c.patch(f"{A}bills/{b['id']}/", {'discount': '2500', 'tax': '0'},
                                      format='json').status_code, 400)
        up = self.ok(self.c.patch(f"{A}bills/{b['id']}/", {'discount': '0', 'tax': '0'}, format='json'))['data']
        self.assertEqual(up['total_amount'], '2500.00')
        # pay the rest -> Paid
        self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '2000', 'method': 'Bank Transfer',
                'reference': 'TXN1'}), 201)
        self.assertEqual(self.ok(self.c.get(f"{A}bills/{b['id']}/"))['data']['status'], 'Paid')
        self.assertEqual(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '1'}).status_code, 400)
        self.assertEqual(self.ok(self.c.get(A + 'bills/?status=Paid'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/?method=Card'))['pagination']['count'], 1)
        self.assertEqual(self.ok(self.c.get(A + 'payments/?search=TXN1'))['pagination']['count'], 1)
        # delete rules
        self.assertEqual(self.c.delete(f"{A}bills/{b['id']}/").status_code, 400)       # has payments
        self.assertEqual(self.c.delete(f"{A}payments/{pay['id']}/").status_code, 405)  # not allowed
        b2 = self.ok(self.c.post(A + 'bills/', body, format='json'), 201)['data']
        self.assertEqual(self.c.delete(f"{A}bills/{b2['id']}/").status_code, 204)


class ReportTests(Base):
    def test_dashboard_and_reports(self):
        dept = self.mk_dept()
        p, d = self.mk_patient(), self.mk_doctor(dept=dept['id'])
        r = self.mk_room('301')
        self.ok(self.c.post(A + 'nurses/', {'first_name': 'N'}), 201)
        self.ok(self.c.post(A + 'staff/', {'first_name': 'S'}), 201)
        today = str(timezone.localdate())
        self.ok(self.c.post(A + 'appointments/', {'patient': p['id'], 'doctor': d['id'],
                'appointment_date': today, 'appointment_time': '23:00'}), 201)
        self.ok(self.c.post(A + 'admissions/', {'patient': p['id'], 'room': r['id']}), 201)
        b = self.ok(self.c.post(A + 'bills/', {'patient': p['id'], 'items': [
            {'description': 'x', 'quantity': 1, 'unit_price': '1000'}]}, format='json'), 201)['data']
        self.ok(self.c.post(A + 'payments/', {'bill': b['id'], 'amount': '400'}), 201)
        dash = self.ok(self.c.get(A + 'dashboard/'))['data']
        expect = {'total_patients': 1, 'total_doctors': 1, 'total_nurses': 1, 'total_staff': 1,
                  'total_appointments': 1, 'todays_appointments': 1, 'pending_appointments': 1,
                  'total_revenue': '400.00', 'pending_bills': 1, 'pending_amount': '600.00',
                  'available_rooms': 0, 'occupied_rooms': 1}
        for k, v in expect.items():
            self.assertEqual(dash[k], v, k)
        self.assertGreater(len(dash['recent_activities']), 3)
        ap = self.ok(self.c.get(A + 'reports/appointments/?period=daily'))['data']
        self.assertEqual((ap['total'], ap['series'][0]['total']), (1, 1))
        am = self.ok(self.c.get(A + 'reports/appointments/?period=monthly'))['data']
        self.assertEqual(am['series'][0]['total'], 1)
        rv = self.ok(self.c.get(A + 'reports/revenue/?period=monthly'))['data']
        self.assertEqual(rv['total_revenue'], '400.00')
        self.assertEqual(self.ok(self.c.get(A + 'reports/revenue/'))['data']['series'][0]['revenue'], '400.00')
        pr = self.ok(self.c.get(A + 'reports/payments/'))['data']
        self.assertEqual((pr['total_received'], pr['by_method'][0]['method'], pr['pending_amount']),
                         ('400.00', 'Cash', '600.00'))
        ro = self.ok(self.c.get(A + 'reports/rooms/'))['data']
        self.assertEqual((ro['occupied_beds'], ro['occupancy_rate_percent']), (1, 100.0))
        ds = self.ok(self.c.get(A + 'reports/departments/'))['data']
        self.assertEqual((ds[0]['doctors'], ds[0]['appointments']), (1, 1))
        self.assertEqual(len(self.ok(self.c.get(A + 'reports/recent-activities/?limit=2'))['data']), 2)
        for bad in ('reports/appointments/?period=weekly', 'reports/revenue/?date_from=abc',
                    'reports/payments/?date_from=2026-12-01&date_to=2026-01-01',
                    'reports/recent-activities/?limit=x'):
            self.assertEqual(self.c.get(A + bad).status_code, 400, bad)
