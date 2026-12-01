/* MediCare admin portal: connects every portal page to the Django API.
 * Each page sets <body data-api-page="..."> and contains <div id="app"></div>.
 * RESOURCES below describes the table columns and the add/edit form of each page,
 * so the same code gives list + search + paging + add + edit + delete everywhere. */
(function () {
  const api = window.MediCareAPI;
  const page = document.body.dataset.apiPage;
  if (!api || !page) return;
  const DOCTOR_LOGIN_OPTIONS_KEY = "medicare_doctor_login_options";

  if (!api.isLoggedIn()) { location.replace("../pages/login.html"); return; }

  // ---------------------------------------------------------------- helpers
  const $ = (sel, root = document) => root.querySelector(sel);
  function el(tag, attrs = {}, ...kids) {
    const node = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (v === undefined || v === null || v === false) continue;
      if (k === "class") node.className = v;
      else if (k === "text") node.textContent = v;
      else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    }
    kids.flat().forEach(kid => { if (kid !== null && kid !== undefined) node.append(kid.nodeType ? kid : document.createTextNode(String(kid))); });
    return node;
  }
  function feedback(text, error = false) {
    let box = $("[data-api-feedback]");
    if (!box) {
      box = el("p", { "data-api-feedback": "" });
      const content = $(".content");
      if (content) content.prepend(box);
    }
    box.setAttribute("role", error ? "alert" : "status");
    box.textContent = text;
    box.style.cssText = `padding:12px 16px;margin:0 0 16px;border-radius:8px;background:${error ? "#fff0f0" : "#edf6ff"};color:${error ? "#9b2525" : "#173d73"}`;
    clearTimeout(feedback.t);
    if (!error) feedback.t = setTimeout(() => box.remove(), 4000);
  }
  const money = v => (v === null || v === undefined || v === "" ? "—" : "Rs " + Number(v).toLocaleString("en-US", { maximumFractionDigits: 2 }));
  const GOOD = ["Approved", "Paid", "Available", "Admitted", "Active"];
  const WARN = ["Pending", "Partial", "Maintenance"];
  const BAD = ["Rejected", "Cancelled", "Unpaid", "Occupied", "Inactive"];
  function pill(text) {
    const cls = GOOD.includes(text) ? "c-green" : WARN.includes(text) ? "c-orange" : BAD.includes(text) ? "c-red" : "c-blue";
    return el("span", { class: `pill ${cls}`, text });
  }

  // ------------------------------------------------------- field shortcuts
  const GENDER = ["Male", "Female", "Other"];
  const BLOOD = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"];
  const txt = (k, l, extra = {}) => ({ k, l, t: "text", ...extra });
  const fk = (k, l, source, label, extra = {}) => ({ k, l, t: "fk", source, label, ...extra });
  const dept = (extra = {}) => fk("department", "Department", "departments", d => d.name, { nullable: true, ...extra });
  const patientFk = () => fk("patient", "Patient", "patients", p => `${p.code} - ${p.full_name}`, { req: true });
  const doctorFk = (extra = {}) => fk("doctor", "Doctor", "doctors", d => `${d.full_name || d.username}${d.specialization ? " (" + d.specialization + ")" : ""}`, extra);

  const personFields = (extraFields = []) => [
    txt("first_name", "First name", { req: true }), txt("last_name", "Last name"),
    { k: "gender", l: "Gender", t: "select", o: GENDER }, txt("phone", "Phone", { t: "tel" }),
    txt("email", "Email", { t: "email" }), txt("address", "Address"),
    ...extraFields, dept(),
    txt("salary", "Salary (Rs)", { t: "number", step: "0.01", min: 0 }),
    txt("joining_date", "Joining date", { t: "date", nullable: true }),
    { k: "is_active", l: "Active", t: "checkbox", def: true },
  ];

  // ----------------------------------------------------------- resources
  const RESOURCES = {
    patients: {
      title: "Patients", one: "patient", color: "c-blue", addLabel: "+ Add Patient",
      cols: [["code", "ID"], ["full_name", "Name"], ["gender", "Gender"], ["age", "Age"], ["phone", "Phone"], ["blood_group", "Blood group"]],
      filters: [{ k: "gender", l: "All genders", o: GENDER }],
      fields: [
        txt("first_name", "First name", { req: true }), txt("last_name", "Last name"),
        { k: "gender", l: "Gender", t: "select", o: GENDER, req: true },
        txt("date_of_birth", "Date of birth", { t: "date", nullable: true }),
        txt("phone", "Phone", { t: "tel", req: true }), txt("email", "Email", { t: "email" }),
        { k: "blood_group", l: "Blood group", t: "select", o: BLOOD },
        txt("address", "Address", { t: "textarea" }),
        txt("emergency_contact_name", "Emergency contact name"), txt("emergency_contact_phone", "Emergency contact phone", { t: "tel" }),
        txt("allergies", "Allergies", { t: "textarea" }), txt("medical_history", "Medical history", { t: "textarea" }),
      ],
    },
    doctors: {
      title: "Doctors", one: "doctor", color: "c-teal", addLabel: "+ Add Doctor",
      cols: [["full_name", "Name"], ["username", "Username"], ["specialization", "Specialization"], ["department_name", "Department"], ["phone", "Phone"], ["consultation_fee", "Fee", "money"], ["is_active", "Status", "active"]],
      fields: [
        txt("username", "Username (login)", { req: true, lockOnEdit: true }),
        txt("password", "Password", { t: "password", reqOnCreate: true, hintEdit: "Leave blank to keep the current password" }),
        txt("email", "Email", { t: "email", req: true }),
        txt("first_name", "First name", { req: true }), txt("last_name", "Last name"),
        { k: "gender", l: "Gender", t: "select", o: GENDER }, txt("phone", "Phone", { t: "tel" }),
        dept(), txt("specialization", "Specialization", { req: true }),
        txt("qualification", "Qualification"),
        txt("experience_years", "Experience (years)", { t: "number", min: 0 }),
        txt("consultation_fee", "Consultation fee (Rs)", { t: "number", step: "0.01", min: 0 }),
        txt("available_days", "Available days (e.g. Mon,Tue,Wed)"),
        { k: "is_active", l: "Active (can log in)", t: "checkbox", def: true },
      ],
    },
    nurses: {
      title: "Nurses", one: "nurse", color: "c-teal", addLabel: "+ Add Nurse",
      cols: [["full_name", "Name"], ["department_name", "Department"], ["shift", "Shift"], ["phone", "Phone"], ["salary", "Salary", "money"], ["is_active", "Status", "active"]],
      filters: [{ k: "shift", l: "All shifts", o: ["Morning", "Evening", "Night"] }],
      fields: personFields([{ k: "shift", l: "Shift", t: "select", o: ["Morning", "Evening", "Night"], req: true }]),
    },
    staff: {
      title: "Staff", one: "staff member", color: "c-purple", addLabel: "+ Add Staff",
      cols: [["full_name", "Name"], ["role", "Role"], ["department_name", "Department"], ["phone", "Phone"], ["salary", "Salary", "money"], ["is_active", "Status", "active"]],
      fields: personFields([{ k: "role", l: "Role", t: "select", o: ["Cashier", "Receptionist", "Pharmacist", "Lab Technician", "Cleaner", "Security", "Other"], req: true }]),
    },
    cashiers: {
      title: "Cashiers", one: "cashier", color: "c-orange", addLabel: "+ Add Cashier",
      cols: [["full_name", "Name"], ["phone", "Phone"], ["email", "Email"], ["salary", "Salary", "money"], ["is_active", "Status", "active"]],
      fields: personFields(),
    },
    departments: {
      title: "Departments", one: "department", color: "c-teal", addLabel: "+ Add Department",
      cols: [["name", "Name"], ["location", "Location"], ["phone", "Phone"], ["doctors_count", "Doctors"], ["nurses_count", "Nurses"], ["rooms_count", "Rooms"], ["is_active", "Status", "active"]],
      fields: [
        txt("name", "Name", { req: true }), txt("description", "Description", { t: "textarea" }),
        txt("location", "Location"), txt("phone", "Phone", { t: "tel" }),
        { k: "is_active", l: "Active", t: "checkbox", def: true },
      ],
    },
    rooms: {
      title: "Rooms", one: "room", color: "c-blue", addLabel: "+ Add Room",
      cols: [["room_number", "Room"], ["room_type", "Type"], ["floor", "Floor"], ["capacity", "Beds"], ["available_beds", "Free beds"], ["price_per_day", "Per day", "money"], ["department_name", "Department"], ["status", "Status", "pill"]],
      filters: [{ k: "status", l: "All statuses", o: ["Available", "Occupied", "Maintenance"] }],
      fields: [
        txt("room_number", "Room number", { req: true }),
        { k: "room_type", l: "Type", t: "select", o: ["General", "Private", "Semi-Private", "ICU", "Emergency", "Operation Theatre"], req: true },
        txt("floor", "Floor", { t: "number" }), txt("capacity", "Beds in room", { t: "number", min: 1, req: true, def: 1 }),
        txt("price_per_day", "Price per day (Rs)", { t: "number", step: "0.01", min: 0 }), dept(),
        { k: "status", l: "Status", t: "select", o: ["Available", "Maintenance"], def: "Available", hint: "Occupied is set automatically from admissions" },
        txt("description", "Description", { t: "textarea" }),
      ],
    },
    appointments: {
      title: "Appointments", one: "appointment", color: "c-blue", addLabel: "+ Book Appointment", ordering: "-appointment_date",
      cols: [["id", "ID"], ["patient_name", "Patient"], ["doctor_name", "Doctor"], ["department_name", "Department"], ["appointment_date", "Date"], ["appointment_time", "Time", "time"], ["reason", "Reason"], ["status", "Status", "pill"]],
      filters: [{ k: "status", l: "All statuses", o: ["Pending", "Approved", "Rejected", "Cancelled", "Completed"] }],
      fields: [
        patientFk(), doctorFk({ req: true }),
        txt("appointment_date", "Date", { t: "date", req: true }), txt("appointment_time", "Time", { t: "time", req: true }),
        txt("reason", "Reason", { t: "textarea" }), txt("admin_remarks", "Admin remarks", { t: "textarea" }),
      ],
      actions: row => ({
        Pending: [["Approve", "approve"], ["Reject", "reject"], ["Cancel", "cancel"]],
        Approved: [["Complete", "status", { status: "Completed" }], ["Cancel", "cancel"]],
      }[row.status] || []),
    },
    admissions: {
      title: "Admissions", one: "admission", color: "c-blue", addLabel: "+ Admit Patient", ordering: "-id",
      cols: [["id", "ID"], ["patient_name", "Patient"], ["room_number", "Room"], ["doctor_name", "Doctor"], ["admission_date", "Admitted", "datetime"], ["discharge_date", "Discharged", "datetime"], ["status", "Status", "pill"]],
      filters: [{ k: "status", l: "All statuses", o: ["Admitted", "Discharged"] }],
      fields: [
        patientFk(), fk("room", "Room", "rooms", r => `${r.room_number} (${r.room_type}, ${r.available_beds} free)`, { req: true }),
        doctorFk({ nullable: true }),
        txt("admission_date", "Admission date", { t: "datetime-local" }),
        txt("reason", "Reason", { t: "textarea" }), txt("diagnosis", "Diagnosis", { t: "textarea" }), txt("notes", "Notes", { t: "textarea" }),
      ],
      actions: row => (row.status === "Admitted" ? [["Discharge", "discharge"]] : []),
    },
    medicines: {
      title: "Medicines", one: "medicine", color: "c-teal", addLabel: "+ Add Medicine",
      cols: [["name", "Name"], ["generic_name", "Generic"], ["category", "Category"], ["price", "Price", "money"], ["quantity", "In stock"], ["expiry_date", "Expiry"], ["is_low_stock", "Stock", "lowstock"], ["is_active", "Status", "active"]],
      fields: [
        txt("name", "Name", { req: true }), txt("generic_name", "Generic name"), txt("category", "Category"),
        txt("manufacturer", "Manufacturer"), txt("price", "Price (Rs)", { t: "number", step: "0.01", min: 0, req: true }),
        txt("quantity", "Stock quantity", { t: "number", min: 0 }), txt("low_stock_threshold", "Low-stock alert at", { t: "number", min: 0 }),
        txt("expiry_date", "Expiry date", { t: "date", nullable: true }), txt("description", "Description", { t: "textarea" }),
        { k: "is_active", l: "Active", t: "checkbox", def: true },
      ],
      actions: () => [["Add stock", "stock-add"], ["Remove stock", "stock-remove"]],
    },
    prescriptions: {
      title: "Prescriptions", one: "prescription", color: "c-teal", addLabel: "+ New Prescription", ordering: "-id",
      cols: [["id", "ID"], ["patient_name", "Patient"], ["doctor_name", "Doctor"], ["diagnosis", "Diagnosis"], ["items", "Medicines", "items"], ["created_at", "Date", "datetime"]],
      fields: [
        patientFk(), doctorFk({ req: true }),
        fk("appointment", "Appointment (optional)", "appointments", a => `#${a.id} ${a.patient_name} - ${a.appointment_date}`, { nullable: true }),
        txt("diagnosis", "Diagnosis", { t: "textarea" }), txt("notes", "Notes", { t: "textarea" }),
        {
          k: "items", l: "Medicines", t: "lines", addText: "+ Add medicine", min: 1,
          sub: [
            fk("medicine", "Medicine", "medicines", m => `${m.name} (${m.quantity} in stock)`, { req: true }),
            txt("dosage", "Dosage", { req: true, ph: "500mg" }), txt("frequency", "Frequency", { req: true, ph: "3 times a day" }),
            txt("duration_days", "Days", { t: "number", min: 1, def: 1 }), txt("quantity", "Qty", { t: "number", min: 1, def: 1 }),
            txt("instructions", "Instructions"),
          ],
        },
      ],
    },
    bills: {
      title: "Bills", one: "bill", color: "c-orange", addLabel: "+ Create Bill", ordering: "-id",
      cols: [["bill_number", "Bill"], ["patient_name", "Patient"], ["description", "Description"], ["total_amount", "Total", "money"], ["paid_amount", "Paid", "money"], ["balance", "Balance", "money"], ["due_date", "Due"], ["status", "Status", "pill"]],
      filters: [{ k: "status", l: "All statuses", o: ["Unpaid", "Partial", "Paid"] }],
      fields: [
        patientFk(),
        fk("appointment", "Appointment (optional)", "appointments", a => `#${a.id} ${a.patient_name} - ${a.appointment_date}`, { nullable: true }),
        fk("admission", "Admission (optional)", "admissions", a => `#${a.id} ${a.patient_name} - room ${a.room_number}`, { nullable: true }),
        txt("description", "Description"),
        txt("discount", "Discount (Rs)", { t: "number", step: "0.01", min: 0, def: 0 }), txt("tax", "Tax (Rs)", { t: "number", step: "0.01", min: 0, def: 0 }),
        txt("due_date", "Due date", { t: "date", nullable: true }),
        {
          k: "items", l: "Bill items", t: "lines", addText: "+ Add item", min: 1,
          sub: [txt("description", "Description", { req: true }), txt("quantity", "Qty", { t: "number", min: 1, def: 1 }), txt("unit_price", "Unit price", { t: "number", step: "0.01", min: 0, req: true })],
        },
      ],
      note: "Subtotal, total, paid amount, balance and status are calculated by the server.",
    },
    payments: {
      title: "Payments", one: "payment", color: "c-orange", addLabel: "+ Record Payment", ordering: "-id", noDelete: true,
      cols: [["id", "ID"], ["bill_number", "Bill"], ["patient_name", "Patient"], ["amount", "Amount", "money"], ["method", "Method"], ["payment_date", "Date"], ["reference", "Reference"], ["received_by_name", "Received by"]],
      fields: [
        fk("bill", "Bill", "bills", b => `${b.bill_number} - ${b.patient_name} (balance ${money(b.balance)})`, { req: true, lockOnEdit: true }),
        txt("amount", "Amount (Rs)", { t: "number", step: "0.01", min: 0.01, req: true }),
        { k: "method", l: "Method", t: "select", o: ["Cash", "Card", "Bank Transfer", "Cheque", "Online"], def: "Cash", req: true },
        txt("payment_date", "Payment date", { t: "date" }), txt("reference", "Reference / receipt no."), txt("notes", "Notes"),
      ],
    },
  };

  // ------------------------------------------------------------- list page
  const cache = {};                       // fk dropdown data
  async function fkOptions(field) {
    if (!cache[field.source]) {
      cache[field.source] = api.records(await api.get(`/admin/${field.source}/?page_size=100&ordering=-id`));
    }
    return cache[field.source];
  }

  function renderCell(row, [key, , kind]) {
    const v = row[key];
    if (kind === "pill") return v ? pill(v) : "—";
    if (kind === "active") return pill(v ? "Active" : "Inactive");
    if (kind === "lowstock") return el("span", { class: "pill " + (v ? "c-red" : "c-green"), text: v ? "Low" : "OK" });
    if (kind === "money") return money(v);
    if (kind === "time") return v ? String(v).slice(0, 5) : "—";
    if (kind === "datetime") return v ? String(v).replace("T", " ").slice(0, 16) : "—";
    if (kind === "items") return Array.isArray(v) ? v.map(i => i.medicine_name).join(", ") || "—" : "—";
    return v === null || v === undefined || v === "" ? "—" : String(v);
  }

  function modal(color, title, body, wide) {
    const box = el("div", { class: "modal-box" });
    if (wide) box.style.width = "720px";
    const root = el("div", { class: "modal " + (color || ""), style: "display:flex" },
      el("div", { class: "modal-bg", onclick: () => root.remove() }), box);
    box.append(el("h2", { text: title }), body);
    document.body.append(root);
    return { root, box, close: () => root.remove() };
  }

  function buildField(field, row, creating) {
    const wrap = el("label", { class: "field" }, field.l);
    let input;
    const val = row && row[field.k] !== undefined ? row[field.k] : field.def;
    if (field.t === "textarea") {
      input = el("textarea", { name: field.k, rows: 2 }); input.value = val ?? ""; input.style.width = "100%";
    } else if (field.t === "checkbox") {
      input = el("input", { type: "checkbox", name: field.k }); input.checked = val === undefined ? true : !!val;
      wrap.style.cssText = "display:flex;align-items:center;gap:8px"; wrap.prepend(input);
      return { wrap, input, field };
    } else if (field.t === "select" || field.t === "fk") {
      input = el("select", { name: field.k }, el("option", { value: "", text: field.t === "fk" ? "Loading…" : "Choose..." }));
      if (field.t === "select") { field.o.forEach(o => input.append(el("option", { value: o, text: o }))); input.value = val ?? ""; }
      else {
        fkOptions(field).then(list => {
          input.replaceChildren(el("option", { value: "", text: field.req ? "Choose..." : "— none —" }));
          list.forEach(o => input.append(el("option", { value: o.id, text: field.label(o) })));
          if (val !== undefined && val !== null && val !== "") {
            if (![...input.options].some(o => o.value === String(val))) input.append(el("option", { value: val, text: `#${val}` }));
            input.value = String(val);
          }
        }).catch(e => { input.firstChild.textContent = "Could not load: " + e.message; });
      }
    } else {
      input = el("input", { type: field.t || "text", name: field.k });
      if (field.step) input.step = field.step;
      if (field.min !== undefined) input.min = field.min;
      if (field.ph) input.placeholder = field.ph;
      if (field.t === "datetime-local") input.value = val ? String(val).slice(0, 16) : "";
      else if (field.t === "time") input.value = val ? String(val).slice(0, 5) : "";
      else if (field.t === "password") input.value = "";
      else input.value = val ?? "";
    }
    if (field.req || (field.reqOnCreate && creating)) input.required = true;
    if (field.lockOnEdit && !creating) input.disabled = true;
    wrap.append(input);
    const hint = (!creating && field.hintEdit) || field.hint;
    if (hint) wrap.append(el("span", { style: "display:block;color:#6b7686;font-size:12px;text-transform:none;font-weight:400", text: hint }));
    return { wrap, input, field };
  }

  // collect one set of fields into an object
  function collect(builders, creating) {
    const out = {};
    builders.forEach(b => {
      const f = b.field;
      if (b.getLines) { out[f.k] = b.getLines(); return; }
      const input = b.input;
      if (input.disabled && !creating) return;
      if (f.t === "checkbox") { out[f.k] = input.checked; return; }
      let v = input.value;
      if (f.t === "password" && v === "") return;               // keep current password on edit
      if (v === "") {
        if (["date", "time", "datetime-local", "number", "fk"].includes(f.t)) { if (!creating && f.nullable) out[f.k] = null; return; }
        if (f.t === "select" && !f.req) { if (!creating) out[f.k] = ""; return; }
      }
      if (f.t === "number" && v !== "") v = Number(v);
      if (f.t === "fk" && v !== "") v = Number(v);
      out[f.k] = v;
    });
    return out;
  }

  // repeating rows (bill items / prescription medicines)
  function buildLines(field, row) {
    const rowsBox = el("div");
    const rows = [];
    function addRow(values = {}) {
      const builders = field.sub.map(sf => buildField(sf, values, true));
      const line = el("div", { style: "border:1px solid #dfe5ee;border-radius:10px;padding:10px;margin-bottom:10px;display:grid;grid-template-columns:repeat(2,1fr);gap:0 12px" });
      builders.forEach(b => line.append(b.wrap));
      const entry = { builders };
      line.append(el("a", { href: "#", class: "act del", text: "Remove", onclick: e => {
        e.preventDefault();
        if (rows.length > (field.min || 0)) { rows.splice(rows.indexOf(entry), 1); line.remove(); }
      } }));
      rows.push(entry); rowsBox.append(line);
    }
    const existing = row && Array.isArray(row[field.k]) && row[field.k].length ? row[field.k] : [{}];
    existing.forEach(addRow);
    const wrap = el("div", { style: "grid-column:1 / -1" },
      el("div", { style: "text-transform:uppercase;font-size:12px;font-weight:700;color:#6b7686;margin-bottom:8px", text: field.l }), rowsBox,
      el("a", { href: "#", class: "act", text: field.addText, onclick: e => { e.preventDefault(); addRow(); } }));
    return { wrap, field, getLines: () => rows.map(r => collect(r.builders, true)) };
  }

  function formModal(cfg, row, onSaved) {
    const creating = !row;
    const builders = [];
    const hasLines = cfg.fields.some(f => f.t === "lines");
    const grid = el("div");
    if (hasLines) grid.style.cssText = "display:grid;grid-template-columns:repeat(2,1fr);gap:0 16px";
    cfg.fields.forEach(f => {
      const b = f.t === "lines" ? buildLines(f, row) : buildField(f, row, creating);
      if (hasLines && f.t === "textarea") b.wrap.style.gridColumn = "1 / -1";
      builders.push(b); grid.append(b.wrap);
    });
    const errorBox = el("p", { role: "alert", style: "display:none;padding:10px 14px;border-radius:8px;background:#fff0f0;color:#9b2525;margin:0 0 12px" });
    const save = el("button", { class: "btn", type: "submit", text: "Save" });
    const form = el("form", {}, errorBox, grid);
    if (cfg.note) form.append(el("p", { style: "color:#6b7686;font-size:12px", text: cfg.note }));
    const m = modal(cfg.color, (creating ? "Add " : "Edit ") + cfg.one, form, hasLines);
    form.append(el("div", { class: "modal-actions" },
      el("a", { class: "btn btn-light", href: "#", text: "Cancel", onclick: e => { e.preventDefault(); m.close(); } }), save));
    form.addEventListener("submit", async event => {
      event.preventDefault();
      errorBox.style.display = "none"; save.disabled = true; save.textContent = "Saving…";
      try {
        const payload = collect(builders, creating);
        if (creating) await api.post(`/admin/${cfg.key}/`, payload);
        else await api.patch(`/admin/${cfg.key}/${row.id}/`, payload);
        Object.keys(cache).forEach(k => delete cache[k]);
        m.close(); feedback(`${cap(cfg.one)} ${creating ? "added" : "updated"} successfully.`); onSaved();
      } catch (error) {
        errorBox.textContent = error.message; errorBox.style.display = "block"; errorBox.scrollIntoView({ block: "nearest" });
      } finally { save.disabled = false; save.textContent = "Save"; }
    });
  }
  const cap = s => s[0].toUpperCase() + s.slice(1);

  function confirmModal(title, text, okLabel, danger) {
    return new Promise(resolve => {
      let m;
      const body = el("div", {}, el("p", { text }), el("div", { class: "modal-actions" },
        el("a", { class: "btn btn-light", href: "#", text: "Cancel", onclick: e => { e.preventDefault(); m.close(); resolve(false); } }),
        el("a", { class: "btn" + (danger ? " btn-danger" : ""), href: "#", text: okLabel, onclick: e => { e.preventDefault(); m.close(); resolve(true); } })));
      m = modal("", title, body);
    });
  }

  function askNumber(title, label) {
    return new Promise(resolve => {
      let m;
      const input = el("input", { type: "number", min: 1, value: 10, required: true });
      const form = el("form", {}, el("label", { class: "field" }, label, input), el("div", { class: "modal-actions" },
        el("a", { class: "btn btn-light", href: "#", text: "Cancel", onclick: e => { e.preventDefault(); m.close(); resolve(null); } }),
        el("button", { class: "btn", type: "submit", text: "Apply" })));
      form.addEventListener("submit", e => { e.preventDefault(); m.close(); resolve(Number(input.value)); });
      m = modal("c-teal", title, form);
    });
  }

  async function rowAction(cfg, row, [label, act, extra], reload) {
    try {
      if (act === "stock-add" || act === "stock-remove") {
        const qty = await askNumber(`${label}: ${row.name}`, "Quantity");
        if (!qty) return;
        await api.post(`/admin/medicines/${row.id}/stock/`, { action: act === "stock-add" ? "add" : "remove", quantity: qty });
      } else if (act === "discharge") {
        if (!(await confirmModal("Discharge patient?", `${row.patient_name} will be discharged and room ${row.room_number} updated.`, "Discharge"))) return;
        await api.post(`/admin/admissions/${row.id}/discharge/`, {});
      } else {
        if (["reject", "cancel"].includes(act) && !(await confirmModal(`${label} appointment?`, "The appointment status will change.", label, true))) return;
        await api.post(`/admin/${cfg.key}/${row.id}/${act}/`, extra || {});
      }
      Object.keys(cache).forEach(k => delete cache[k]);
      feedback(`${label} done.`); reload();
    } catch (error) { feedback(error.message, true); }
  }

  function renderResource(key) {
    const cfg = { key, ...RESOURCES[key] };
    const app = $("#app");
    const state = { page: 1, search: "", filters: {} };
    app.className = cfg.color;

    const box = "padding:9px 12px;border:1px solid #dfe5ee;border-radius:9px";
    const searchBox = el("input", { type: "search", placeholder: `Search ${cfg.title.toLowerCase()}…`, "aria-label": "Search", style: box + ";min-width:200px" });
    let timer;
    searchBox.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => { state.search = searchBox.value.trim(); state.page = 1; load(); }, 300); });
    const tools = el("div", { style: "display:flex;gap:10px;flex-wrap:wrap;align-items:center" }, searchBox);
    (cfg.filters || []).forEach(f => {
      const sel = el("select", { style: box }, el("option", { value: "", text: f.l }));
      f.o.forEach(o => sel.append(el("option", { value: o, text: o })));
      sel.addEventListener("change", () => { state.filters[f.k] = sel.value; state.page = 1; load(); });
      tools.append(sel);
    });
    tools.append(el("a", { class: "btn", href: "#", text: cfg.addLabel, onclick: e => { e.preventDefault(); formModal(cfg, null, load); } }));

    const table = el("table");
    const pagerBox = el("div", { class: "head" });
    app.replaceChildren(el("div", { class: "head " + cfg.color }, el("h2", { text: cfg.title }), tools),
      el("div", { class: "card" }, el("div", { class: "table-wrap " + cfg.color }, table)), pagerBox);

    async function load() {
      const params = new URLSearchParams({ page: state.page, page_size: 10 });
      if (cfg.ordering) params.set("ordering", cfg.ordering);
      if (state.search) params.set("search", state.search);
      Object.entries(state.filters).forEach(([k, v]) => v && params.set(k, v));
      table.replaceChildren(el("tbody", {}, el("tr", {}, el("td", { text: "Loading…" }))));
      try {
        const result = await api.get(`/admin/${key}/?${params}`);
        const rows = api.records(result);
        if (key === "departments" && state.page === 1) {
          try {
            const departments = api.records(await api.get("/admin/departments/?page_size=100&ordering=name"))
              .filter(department => department.is_active !== false)
              .map(department => ({
                id: department.id,
                name: department.name || "",
                description: department.description || "",
              }))
              .filter(department => department.name);
            localStorage.setItem("medicare_public_departments", JSON.stringify(departments));
          } catch (error) {
            feedback(`Could not refresh public departments: ${error.message}`, true);
          }
        }
        if (key === "doctors" && state.page === 1) {
          try {
            const doctors = api.records(await api.get("/admin/doctors/?page_size=100&ordering=-id"));
            const options = doctors
              .filter(doctor => doctor.is_active !== false)
              .map(doctor => ({
                id: doctor.id,
                username: doctor.username,
                full_name: doctor.full_name || [doctor.first_name, doctor.last_name].filter(Boolean).join(" "),
                specialization: doctor.specialization || "",
                department_name: doctor.department_name || "",
              }))
              .filter(doctor => doctor.username && doctor.full_name);
            localStorage.setItem(DOCTOR_LOGIN_OPTIONS_KEY, JSON.stringify(options));
          } catch (error) {
            feedback(`Could not refresh doctor login options: ${error.message}`, true);
          }
        }
        const body = el("tbody");
        rows.forEach(row => {
          const tr = el("tr");
          cfg.cols.forEach((c, i) => tr.append(el("td", { class: i === 0 ? "id" : "" }, renderCell(row, c))));
          const acts = el("td");
          (cfg.actions ? cfg.actions(row) : []).forEach(a => acts.append(el("a", { class: "act", href: "#", text: a[0], onclick: e => { e.preventDefault(); rowAction(cfg, row, a, load); } })));
          acts.append(el("a", { class: "act", href: "#", text: "Edit", onclick: e => { e.preventDefault(); formModal(cfg, row, load); } }));
          if (!cfg.noDelete) acts.append(el("a", { class: "act del", href: "#", text: "Delete", onclick: async e => {
            e.preventDefault();
            if (!(await confirmModal(`Delete this ${cfg.one}?`, "This cannot be undone.", "Delete", true))) return;
            try {
              await api.remove(`/admin/${key}/${row.id}/`);
              Object.keys(cache).forEach(k => delete cache[k]);
              feedback(`${cap(cfg.one)} deleted.`);
              if (rows.length === 1 && state.page > 1) state.page--;
              load();
            } catch (err) { feedback(err.message, true); }
          } }));
          tr.append(acts); body.append(tr);
        });
        if (!rows.length) body.append(el("tr", {}, el("td", { colspan: cfg.cols.length + 1, text: `No ${cfg.title.toLowerCase()} found.` })));
        table.replaceChildren(el("thead", {}, el("tr", {}, cfg.cols.map(c => el("th", { text: c[1] })), el("th", { text: "Actions" }))), body);
        const p = result.pagination || {};
        pagerBox.replaceChildren(
          el("button", { class: "btn btn-light", type: "button", text: "Previous", disabled: !p.previous, onclick: () => { state.page--; load(); } }),
          el("span", { style: "padding:8px", text: `Page ${p.current_page || 1} of ${p.total_pages || 1} (${p.count ?? rows.length} total)` }),
          el("button", { class: "btn btn-light", type: "button", text: "Next", disabled: !p.next, onclick: () => { state.page++; load(); } }));
      } catch (error) { table.replaceChildren(); feedback(error.message, true); }
    }
    load();
  }

  // --------------------------------------------------------------- dashboard
  function isoDay(offset) { const d = new Date(); d.setDate(d.getDate() + offset); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }

  async function renderDashboard() {
    feedback("Loading your hospital dashboard…");
    const monday = -((new Date().getDay() + 6) % 7);          // this week: Monday .. Sunday
    try {
      const [d, appts, weekly] = await Promise.all([
        api.get("/admin/dashboard/"),
        api.get("/admin/appointments/?page_size=5&ordering=-appointment_date"),
        api.get(`/admin/reports/appointments/?period=daily&date_from=${isoDay(monday)}&date_to=${isoDay(monday + 6)}`),
      ]);
      const s = d.data || {};
      const metrics = [["Patients", s.total_patients], ["Appointments today", s.todays_appointments], ["Doctors", s.total_doctors], ["Total revenue", money(s.total_revenue)], ["Staff", s.total_staff]];
      const notes = ["", `${s.pending_appointments ?? 0} pending approval`, `${s.total_nurses ?? 0} nurses`, `${s.pending_bills ?? 0} bills pending`, ""];
      document.querySelectorAll(".cards .metric").forEach((card, i) => {
        if (!metrics[i]) return;
        card.querySelector("span").textContent = metrics[i][0]; card.querySelector("strong").textContent = metrics[i][1] ?? 0;
        const small = card.querySelector("small"); if (small) small.textContent = notes[i];
      });
      const avail = s.available_rooms ?? 0, occ = s.occupied_rooms ?? 0, total = avail + occ;
      const rows = document.querySelectorAll(".avail");
      [[avail, total], [occ, total], [total, total]].forEach(([n, t], i) => {
        if (!rows[i]) return;
        rows[i].querySelector("strong").textContent = n;
        rows[i].querySelector(".bar i").style.width = (t ? Math.round((n / t) * 100) : 0) + "%";
      });
      const totalLabel = rows[2]?.querySelector("span"); if (totalLabel) totalLabel.textContent = "Rooms in use or free";
      const chart = $(".chart");
      if (chart) {
        const byDate = Object.fromEntries(((weekly.data || {}).series || []).map(r => [r.date, r.total]));
        const days = Array.from({ length: 7 }, (_, i) => isoDay(monday + i));
        const max = Math.max(1, ...days.map(x => byDate[x] || 0));
        chart.replaceChildren(...days.map(day => {
          const n = byDate[day] || 0, label = new Date(day + "T00:00").toLocaleDateString("en-US", { weekday: "short" });
          return el("div", { class: n === max && n > 0 ? "top" : "" }, String(n), el("i", { style: `height:${Math.round((n / max) * 256)}px` }), el("span", { text: label }));
        }));
      }
      const upcoming = $(".content .table-wrap table");
      if (upcoming) {
        const list = api.records(appts), body = el("tbody");
        list.forEach(a => body.append(el("tr", {}, el("td", { class: "id", text: a.patient_name }), el("td", { text: a.doctor_name }),
          el("td", { text: `${a.appointment_date} ${String(a.appointment_time).slice(0, 5)}` }), el("td", {}, pill(a.status)))));
        if (!list.length) body.append(el("tr", {}, el("td", { colspan: 4, text: "No appointments yet." })));
        upcoming.replaceChildren(el("thead", {}, el("tr", {}, ["Patient", "Doctor", "When", "Status"].map(t => el("th", { text: t })))), body);
      }
      feedback("Dashboard loaded from the hospital API.");
    } catch (error) { feedback(error.message, true); }
  }

  // ------------------------------------------------------------------ admins
  async function renderAdmins() {
    const app = $("#app");
    const card = el("div", { class: "card" }, "Loading…");
    app.replaceChildren(el("div", { class: "head" }, el("h2", { text: "Signed-in administrator" })), card,
      el("p", { style: "color:#6b7686;margin-top:14px", text: "The API has no endpoint to list or create admin accounts. Create new administrators on the server with: python manage.py createsuperuser" }));
    try {
      const u = await api.currentUser();
      card.replaceChildren(el("div", { class: "table-wrap" }, el("table", {}, el("tbody", {},
        [["Username", u.username], ["Name", [u.first_name, u.last_name].filter(Boolean).join(" ") || "—"], ["Email", u.email || "—"], ["Role", u.role]]
          .map(([k, v]) => el("tr", {}, el("td", { class: "id", text: k }), el("td", { text: v })))))));
    } catch (error) { feedback(error.message, true); }
  }

  // --------------------------------------------- shell: user, logout, search
  async function setupShell() {
    document.querySelectorAll('.side-foot a[href="../index.html"]').forEach(link => {
      link.href = "#logout";
      link.addEventListener("click", async event => {
        event.preventDefault(); link.setAttribute("aria-disabled", "true");
        try { await api.logout(); } catch (_) { localStorage.removeItem(api.tokenKey); }
        location.href = "../pages/login.html";
      });
    });
    try {
      const u = await api.currentUser();
      const display = [u.first_name, u.last_name].filter(Boolean).join(" ") || u.username;
      const strong = $(".user strong");
      if (strong) { strong.textContent = display; if (strong.nextSibling) strong.nextSibling.textContent = u.role; }
      const avatar = $(".user .avatar"); if (avatar) avatar.textContent = display.slice(0, 2).toUpperCase();
      if (page === "dashboard") {
        const now = new Date(), hour = now.getHours();
        const greet = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";
        const h1 = $(".title h1"); if (h1) h1.textContent = `${greet}, ${display}`;
        const p = $(".title p"); if (p) p.textContent = `${now.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" })} - here is today at MediCare`;
      }
    } catch (_) { /* api.js handles an expired session */ }

    try {
      const [dash, low] = await Promise.all([api.get("/admin/dashboard/"), api.get("/admin/medicines/low-stock/")]);
      const s = dash.data || {};
      const counts = { "appointments.html": s.pending_appointments, "bills.html": s.pending_bills };
      document.querySelectorAll(".sidebar nav a").forEach(a => {
        const span = a.querySelector(".count"), n = counts[a.getAttribute("href")];
        if (span) { if (n) span.textContent = n; else span.remove(); }
      });
      const alerts = [];
      api.records(low).slice(0, 3).forEach(m => alerts.push(["medicines.html", `Low stock: ${m.name} (${m.quantity})`]));
      if (s.pending_appointments) alerts.push(["appointments.html", `${s.pending_appointments} appointment(s) waiting for approval`]);
      if (s.pending_bills) alerts.push(["bills.html", `${s.pending_bills} unpaid bill(s), Rs ${Number(s.pending_amount).toLocaleString("en-US")} due`]);
      const bell = $(".bell");
      if (bell) {
        bell.querySelector(".dropdown").replaceChildren(...(alerts.length ? alerts : [["#", "No alerts"]]).map(([h, t]) => el("a", { href: h, text: t })));
        const badge = bell.querySelector("button span"); if (badge) { if (alerts.length) badge.textContent = alerts.length; else badge.remove(); }
      }
    } catch (_) { /* non-critical */ }

    const input = $('.search input[type="search"]'), drop = $(".search .dropdown");
    if (input && drop) {
      let t;
      input.addEventListener("input", () => {
        clearTimeout(t);
        const q = input.value.trim();
        if (q.length < 2) return;
        t = setTimeout(async () => {
          try {
            const [p, d] = await Promise.all([api.get(`/admin/patients/?search=${encodeURIComponent(q)}&page_size=5`), api.get(`/admin/doctors/?search=${encodeURIComponent(q)}&page_size=5`)]);
            const links = [...api.records(p).map(x => ["patients.html", `${x.full_name} - ${x.code}`]), ...api.records(d).map(x => ["doctors.html", `Dr. ${x.full_name} - ${x.specialization}`])];
            drop.replaceChildren(...(links.length ? links : [["#", "No results"]]).map(([h, tx]) => el("a", { href: h, text: tx })));
          } catch (_) { /* ignore */ }
        }, 300);
      });
    }
  }

  setupShell();
  if (page === "dashboard") renderDashboard();
  else if (page === "admins") renderAdmins();
  else if (RESOURCES[page]) renderResource(page);
}());
