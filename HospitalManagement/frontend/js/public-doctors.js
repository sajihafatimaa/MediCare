(async function () {
  const STORAGE_KEY = "medicare_doctor_login_options";
  const DEPARTMENTS_STORAGE_KEY = "medicare_public_departments";

  function readDoctors() {
    try {
      const doctors = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(doctors)
        ? doctors.filter(doctor => doctor && doctor.full_name)
        : [];
    } catch (error) {
      console.error("Could not read the saved doctor list.", error);
      return [];
    }
  }

  function hasSavedDoctors() {
    try {
      return localStorage.getItem(STORAGE_KEY) !== null;
    } catch (error) {
      console.error("Could not check the saved doctor list.", error);
      return false;
    }
  }

  function readDepartments() {
    try {
      const saved = localStorage.getItem(DEPARTMENTS_STORAGE_KEY);
      if (saved === null) return null;
      const departments = JSON.parse(saved);
      return Array.isArray(departments)
        ? departments.filter(department => department && department.name)
        : [];
    } catch (error) {
      console.error("Could not read the saved department list.", error);
      return null;
    }
  }

  const api = window.MediCareAPI;
  let doctors = readDoctors();
  let hasDoctorSnapshot = hasSavedDoctors();
  const normalize = value => String(value || "").trim().toLowerCase();
  const departmentSlug = value => normalize(value).replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
  let savedDepartments = readDepartments();
  let liveCatalogLoaded = false;
  if (api) {
    try {
      const [doctorResult, departmentResult] = await Promise.all([
        api.get("/public/doctors/"),
        api.get("/public/departments/"),
      ]);
      doctors = api.records(doctorResult).filter(doctor => doctor && doctor.full_name);
      savedDepartments = api.records(departmentResult).filter(department => department && department.name);
      hasDoctorSnapshot = true;
      liveCatalogLoaded = true;
    } catch (error) {
      console.error("Could not load live public doctors and departments; using saved browser data.", error);
    }
  }
  const defaultDepartments = ["Cardiology", "Neurology", "Pediatrics", "Orthopedics"];
  const departments = savedDepartments === null
    ? defaultDepartments.map(name => ({ name, description: "" }))
    : savedDepartments.slice();
  doctors.forEach(doctor => {
    const name = String(doctor.department_name || "").trim();
    if (name && !departments.some(department => normalize(department.name) === normalize(name))) {
      departments.push({ name, description: "" });
    }
  });
  const hasDepartments = savedDepartments !== null || departments.length > defaultDepartments.length;
  const displayName = name => /^dr\.?\s/i.test(name) ? name : `Dr. ${name}`;
  const nameOf = doctor => String(doctor.full_name).trim();
  const hasId = doctor => doctor.id !== undefined && doctor.id !== null && doctor.id !== "";
  const doctorKey = doctor => String(hasId(doctor) ? doctor.id : doctor.username || nameOf(doctor))
    .replace(/[^a-zA-Z0-9_-]/g, "-");
  const knownDepartments = {
    cardiology: "cardiology",
    neurology: "neurology",
    pediatrics: "pediatrics",
    orthopedics: "orthopedics",
  };
  const knownDepartmentNames = {
    cardiology: "Cardiology",
    neurology: "Neurology",
    pediatrics: "Pediatrics",
    orthopedics: "Orthopedics",
    dermatologist: "Dermatology",
  };
  const departmentImages = {
    cardiology: "heart",
    neurology: "brain",
    pediatrics: "child",
    orthopedics: "bone",
    dermatologist: "skin",
  };
  const departmentClass = department => knownDepartments[normalize(department)] || departmentSlug(department);

  if (hasDepartments) {
    const departmentGrid = document.querySelector("#departments .grid-4");
    if (departmentGrid) {
      departmentGrid.replaceChildren();
      departments.forEach(department => {
        const name = String(department.name).trim();
        const slug = departmentSlug(name);
        const card = document.createElement("article");
        card.className = "card dept c-teal";
        const image = document.createElement("img");
        image.src = `images/${departmentImages[normalize(name)] ? `dept-${departmentImages[normalize(name)]}` : "doctor"}.svg`;
        image.alt = "";
        const heading = document.createElement("h3");
        heading.textContent = name;
        const description = document.createElement("p");
        description.textContent = department.description || `Specialist care and services in ${name}.`;
        const link = document.createElement("a");
        link.href = `pages/our-doctors.html#${slug}`;
        link.textContent = "View doctors";
        card.append(image, heading, description, link);
        departmentGrid.append(card);
      });
      if (!departments.length) {
        const empty = document.createElement("p");
        empty.textContent = "No active departments are available right now.";
        departmentGrid.append(empty);
      }
    }

    ["homepage-department", "appointment-department"].forEach(id => {
      const select = document.getElementById(id);
      if (!select) return;
      select.replaceChildren();
      departments.forEach((department, index) => {
        const option = document.createElement("option");
        option.value = department.id === undefined ? department.name : String(department.id);
        option.textContent = department.name;
        option.selected = index === 0;
        select.append(option);
      });
    });
  }

  const doctorList = document.querySelector(".doctor-list");
  if (doctorList) {
    Array.from(doctorList.querySelectorAll("article")).forEach(card => {
      const matchingClass = Array.from(card.classList).find(className => Object.values(knownDepartments).includes(className));
      if (matchingClass) {
        card.dataset.department = matchingClass;
        card.dataset.departmentName = knownDepartmentNames[matchingClass] || matchingClass;
      }
    });
    const cardsByName = new Map(
      Array.from(doctorList.querySelectorAll("article")).map(card => [
        normalize(card.querySelector("h3") && card.querySelector("h3").textContent),
        card,
      ])
    );

    doctors.forEach(doctor => {
      const name = nameOf(doctor);
      const existing = cardsByName.get(normalize(displayName(name)));
      if (existing) {
        existing.dataset.department = departmentClass(doctor.department_name);
        existing.dataset.departmentName = doctor.department_name || "";
        if (hasId(doctor) && !existing.querySelector(".doctor-id")) {
          const id = document.createElement("p");
          id.className = "doctor-id";
          id.textContent = `Doctor ID: #${doctor.id}`;
          existing.insertBefore(id, existing.querySelector(".btn"));
        }
        return;
      }

      const card = document.createElement("article");
      card.className = `card ${departmentClass(doctor.department_name)}`.trim();
      card.dataset.department = departmentClass(doctor.department_name);
      card.dataset.departmentName = doctor.department_name || "";
      const image = document.createElement("img");
      image.src = "../images/doctor.svg";
      image.alt = "";
      const heading = document.createElement("h3");
      heading.textContent = displayName(name);
      const details = document.createElement("p");
      details.textContent = `${doctor.specialization || "Doctor"}${doctor.department_name ? `\n${doctor.department_name}` : ""}`;
      const link = document.createElement("a");
      link.className = "btn";
      link.href = "book-appointment.html";
      link.textContent = "Book now";
      card.append(image, heading, details);
      if (hasId(doctor)) {
        const id = document.createElement("p");
        id.className = "doctor-id";
        id.textContent = `Doctor ID: #${doctor.id}`;
        card.append(id);
      }
      card.append(link);
      doctorList.append(card);
    });

    const filters = document.querySelector(".filters");
    if (filters) {
      const departmentNames = new Map();
      Object.entries(knownDepartmentNames).forEach(([slug, name]) => departmentNames.set(slug, name));
      (departments || []).forEach(department => departmentNames.set(departmentSlug(department.name), department.name));
      Array.from(doctorList.querySelectorAll("article")).forEach(card => {
        const department = card.dataset.department;
        if (department && !departmentNames.has(department)) {
          departmentNames.set(department, card.dataset.departmentName || department);
        }
      });
      const anchors = new Map(Array.from(document.querySelectorAll(".anchor")).map(anchor => [anchor.id, anchor]));
      filters.replaceChildren();
      const all = document.createElement("a");
      all.href = "#all";
      all.textContent = "All";
      filters.append(all);
      departmentNames.forEach((name, slug) => {
        const link = document.createElement("a");
        link.href = `#${slug}`;
        link.textContent = name;
        filters.append(link);
        if (!anchors.has(slug)) {
          const anchor = document.createElement("span");
          anchor.className = "anchor";
          anchor.id = slug;
          filters.before(anchor);
        }
      });
      const applyFilter = () => {
        const slug = decodeURIComponent(location.hash.slice(1));
        doctorList.querySelectorAll("article").forEach(card => {
          card.hidden = slug !== "all" && departmentSlug(card.dataset.department) !== slug;
        });
      };
      filters.addEventListener("click", event => {
        const link = event.target.closest("a");
        if (!link) return;
        event.preventDefault();
        if (location.hash === link.hash) applyFilter();
        else location.hash = link.hash;
      });
      window.addEventListener("hashchange", applyFilter);
      applyFilter();
    }
  }

  const homeDoctorSelect = document.getElementById("homepage-doctor");
  if (homeDoctorSelect) {
    if (hasDoctorSnapshot) {
      homeDoctorSelect.replaceChildren(new Option("Any doctor", ""));
      const groups = new Map();
      doctors.forEach(doctor => {
        const department = doctor.department_name || "Other";
        if (!groups.has(department)) groups.set(department, []);
        groups.get(department).push(doctor);
      });
      groups.forEach((groupDoctors, department) => {
        const group = document.createElement("optgroup");
        group.label = department;
        groupDoctors.forEach(doctor => {
          const option = document.createElement("option");
          option.value = String(hasId(doctor) ? doctor.id : doctor.username || nameOf(doctor));
          option.textContent = displayName(nameOf(doctor));
          group.append(option);
        });
        homeDoctorSelect.append(group);
      });
    }
    const existingNames = new Set(
      Array.from(homeDoctorSelect.options).map(option => normalize(option.textContent))
    );
    doctors.forEach(doctor => {
      const name = nameOf(doctor);
      const label = displayName(name);
      if (existingNames.has(normalize(label))) return;
      const option = document.createElement("option");
      option.value = String(hasId(doctor) ? doctor.id : doctor.username || name);
      option.textContent = hasId(doctor) ? `${label} (ID: #${doctor.id})` : label;
      homeDoctorSelect.append(option);
      existingNames.add(normalize(label));
    });
  }

  const flow = document.querySelector(".flow");
  if (!flow) return;

  const detailsForm = flow.querySelector(".details");
  const slotTitle = flow.querySelector(".slot-title");
  if (liveCatalogLoaded) {
    flow.querySelectorAll("input.dr, label.doc, input[name='slot'], label.slot, .additional-doctor-slots")
      .forEach(node => node.remove());
  }
  const staticDoctors = new Map(
    Array.from(flow.querySelectorAll("input.dr")).map(input => [
      normalize(input.value),
      input,
    ])
  );
  const availableSlots = ["09:00", "11:00", "14:30", "16:00"];
  const dynamicDoctorIds = new Set();
  let doctorField = detailsForm.querySelector("input[name='doctor']");
  if (!doctorField) {
    doctorField = document.createElement("input");
    doctorField.type = "hidden";
    doctorField.name = "doctor";
    detailsForm.append(doctorField);
  }

  function syncDoctorSelection(input) {
    doctorField.value = input.dataset.doctorId || "";
    const departmentSelect = detailsForm.querySelector("select[name='department']");
    if (input.dataset.departmentId && departmentSelect) {
      departmentSelect.value = input.dataset.departmentId;
      departmentSelect.disabled = true;
    }
    flow.querySelectorAll(".additional-doctor-slots").forEach(group => {
      group.classList.toggle("visible", group.dataset.doctorId === input.dataset.doctorKey);
    });
    flow.querySelector(".slot-title").style.display = "block";
    detailsForm.style.display = "none";
    flow.querySelector(".not-done").style.display = "none";
  }

  doctors.forEach(doctor => {
    const name = nameOf(doctor);
    const existing = staticDoctors.get(normalize(displayName(name)));
    if (existing) {
      existing.value = String(hasId(doctor) ? doctor.id : name);
      existing.dataset.doctorId = hasId(doctor) ? String(doctor.id) : "";
      existing.dataset.departmentId = doctor.department === undefined || doctor.department === null
        ? ""
        : String(doctor.department);
      existing.dataset.doctorKey = doctorKey(doctor);
      existing.addEventListener("change", () => syncDoctorSelection(existing));
      const label = flow.querySelector(`label[for="${existing.id}"]`);
      if (hasId(doctor) && label && !label.querySelector(".doctor-id")) {
        const id = document.createElement("small");
        id.className = "doctor-id";
        id.textContent = `ID: #${doctor.id}`;
        label.append(id);
      }
      return;
    }

    const id = doctorKey(doctor);
    if (!id || dynamicDoctorIds.has(id)) return;
    dynamicDoctorIds.add(id);

    const input = document.createElement("input");
    input.type = "radio";
    input.name = "doc";
    input.id = `additional-doctor-${id}`;
    input.className = "dr additional-doctor";
    input.value = String(hasId(doctor) ? doctor.id : name);
    input.dataset.doctorId = hasId(doctor) ? String(doctor.id) : "";
    input.dataset.departmentId = doctor.department === undefined || doctor.department === null
      ? ""
      : String(doctor.department);
    input.dataset.doctorKey = id;
    input.setAttribute("form", "book");
    const label = document.createElement("label");
    label.className = "doc";
    label.htmlFor = input.id;
    label.append(document.createTextNode(`${displayName(name)} `));
    const specialty = document.createElement("small");
    specialty.textContent = doctor.specialization || "Doctor";
    label.append(specialty);
    if (hasId(doctor)) {
      const doctorId = document.createElement("small");
      doctorId.className = "doctor-id";
      doctorId.textContent = `ID: #${doctor.id}`;
      label.append(doctorId);
    }
    flow.insertBefore(input, slotTitle);
    flow.insertBefore(label, slotTitle);

    const slotGroup = document.createElement("div");
    slotGroup.className = "additional-doctor-slots";
    slotGroup.dataset.doctorId = id;
    availableSlots.forEach((time, index) => {
      const slotInput = document.createElement("input");
      slotInput.type = "radio";
      slotInput.name = "slot";
      slotInput.id = `additional-slot-${id}-${index}`;
      slotInput.value = time;
      slotInput.setAttribute("form", "book");
      const slotLabel = document.createElement("label");
      slotLabel.className = "slot";
      slotLabel.htmlFor = slotInput.id;
      slotLabel.append(document.createTextNode(time));
      const available = document.createElement("small");
      available.textContent = "Available";
      slotLabel.append(available);
      slotGroup.append(slotInput, slotLabel);
      slotInput.addEventListener("change", () => {
        detailsForm.style.display = "block";
        flow.querySelector(".not-done").style.display = "none";
      });
    });
    flow.insertBefore(slotGroup, flow.querySelector(".not-done"));
    input.addEventListener("change", () => syncDoctorSelection(input));
  });

  flow.querySelectorAll("input.dr").forEach(input => {
    if (!input.dataset.doctorId) return;
    input.addEventListener("change", () => syncDoctorSelection(input));
  });

  const dateInput = detailsForm.querySelector("input[name='date']");
  if (dateInput) {
    const today = new Date();
    dateInput.min = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
  }

  detailsForm.addEventListener("submit", async event => {
    event.preventDefault();
    let feedback = detailsForm.querySelector("[data-booking-feedback]");
    if (!feedback) {
      feedback = document.createElement("p");
      feedback.dataset.bookingFeedback = "";
      feedback.setAttribute("role", "alert");
      detailsForm.prepend(feedback);
    }
    const selectedSlot = flow.querySelector("input[name='slot']:checked");
    const submit = detailsForm.querySelector("button[type='submit']");
    const body = {
      patient_name: detailsForm.elements.name.value.trim(),
      gender: detailsForm.elements.gender.value,
      phone: detailsForm.elements.phone.value.trim(),
      doctor: doctorField.value,
      department: detailsForm.elements.department.value,
      appointment_date: detailsForm.elements.date.value,
      appointment_time: selectedSlot ? selectedSlot.value : "",
    };
    if (!body.doctor || !body.department || !body.appointment_time) {
      feedback.textContent = "Please choose a doctor and an available time.";
      return;
    }
    if (!api) {
      feedback.textContent = "The appointment service is unavailable. Please try again later.";
      return;
    }

    feedback.textContent = "";
    submit.disabled = true;
    try {
      const result = await api.post("/public/appointments/", body);
      const appointment = result && result.data;
      const confirmation = document.querySelector("#done .confirm p");
      confirmation.textContent = appointment
        ? `Your appointment request is pending. Reference #${appointment.id}.`
        : "Your appointment request has been submitted.";
      location.hash = "done";
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      submit.disabled = false;
    }
  });
}());
