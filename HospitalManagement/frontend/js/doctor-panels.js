(function () {
  const api = window.MediCareAPI;
  const panelList = document.getElementById("doctor-panels");
  if (!api || !panelList) return;

  if (!api.isLoggedIn()) {
    location.replace("../pages/login.html");
    return;
  }

  function makeDoctorCard(doctor) {
    const card = document.createElement("a");
    card.className = "card";
    card.href = "doctors.html";
    const name = document.createElement("h3");
    name.textContent = `Dr. ${doctor.full_name}`;
    const detail = document.createElement("p");
    detail.textContent = [
      doctor.specialization || "Doctor",
      doctor.department_name || "Department not assigned",
    ].join(" | ");
    const action = document.createElement("p");
    action.textContent = "Manage doctor record";
    card.append(name, detail, action);
    return card;
  }

  async function loadDoctors() {
    panelList.textContent = "Loading doctors…";
    try {
      const result = await api.get("/admin/doctors/?page_size=100&ordering=-id");
      const doctors = api.records(result).filter(doctor => doctor.is_active !== false);
      if (!doctors.length) {
        panelList.textContent = "No active doctors found.";
        return;
      }
      panelList.replaceChildren(...doctors.map(makeDoctorCard));
    } catch (error) {
      panelList.setAttribute("role", "alert");
      panelList.textContent = `Could not load doctors: ${error.message}`;
    }
  }

  loadDoctors();
}());
