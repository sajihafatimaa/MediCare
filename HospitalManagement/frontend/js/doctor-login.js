(function () {
  const target = document.getElementById("additional-doctors");
  if (!target) return;

  const api = window.MediCareAPI;
  const STORAGE_KEY = "medicare_doctor_login_options";
  const builtInNames = new Set([
    "dr. imran qureshi", "dr. farah siddiqui", "dr. bilal ahmed", "dr. sana malik",
    "imran qureshi", "farah siddiqui", "bilal ahmed", "sana malik",
  ]);

  function readSaved() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]");
      return Array.isArray(saved) ? saved : [];
    } catch (_) { return []; }
  }

  function render(doctors) {
    const additions = doctors.filter(d => d && d.username && d.full_name &&
      !builtInNames.has(d.full_name.trim().toLowerCase()));
    target.replaceChildren();
    additions.forEach(doctor => {
      const name = doctor.full_name.trim();
      const params = new URLSearchParams({ username: doctor.username, name, specialization: doctor.specialization || "" });
      const link = document.createElement("a");
      link.className = "choice";
      link.href = `doctor-login-user.html?${params}`;
      const heading = document.createElement("b");
      heading.textContent = /^dr\.?\s/i.test(name) ? name : `Dr. ${name}`;
      const specialty = document.createElement("span");
      specialty.textContent = doctor.specialization || "Doctor";
      link.append(heading, specialty);
      target.append(link);
    });
  }

  // Show the saved list instantly, then refresh from the server (public endpoint: no login needed).
  render(readSaved());
  if (!api) return;
  api.get("/public/doctors/").then(result => {
    const doctors = api.records(result);
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(doctors)); } catch (_) {}
    render(doctors);
  }).catch(error => {
    if (!readSaved().length) {
      target.textContent = error.message;
      target.setAttribute("role", "alert");
    }
  });
}());
