function showToast(message) {
  const box = document.getElementById("toast");
  if (!box) return;
  box.textContent = message;
  box.classList.add("show");
  setTimeout(() => box.classList.remove("show"), 2500);
}

document.querySelectorAll(".save").forEach(button => {
  button.addEventListener("click", async () => {
    const response = await fetch("/jobs/save", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        company: button.dataset.company,
        role: button.dataset.role
      })
    });
    const data = await response.json();
    if (data.ok) {
      button.textContent = data.action === "saved" ? "♥" : "♡";
      showToast(data.action === "saved" ? "Opportunity saved." : "Opportunity removed.");
    }
  });
});

const search = document.getElementById("siteSearch");
if (search) {
  search.addEventListener("keydown", event => {
    if (event.key === "Enter" && search.value.trim()) {
      window.location.href = "/jobs";
    }
  });
}

const jobSearch = document.getElementById("jobSearch");
const locationFilter = document.getElementById("locationFilter");

function filterJobs() {
  if (!jobSearch) return;

  const keyword = jobSearch.value.toLowerCase();
  const location = locationFilter.value.toLowerCase();

  document.querySelectorAll(".searchable-job").forEach(card => {
    const text = card.dataset.search.toLowerCase();
    const matchesKeyword = text.includes(keyword);
    const matchesLocation = !location || text.includes(location);
    card.style.display = matchesKeyword && matchesLocation ? "flex" : "none";
  });
}

jobSearch?.addEventListener("input", filterJobs);
locationFilter?.addEventListener("change", filterJobs);
