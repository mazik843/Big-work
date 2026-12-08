// Простой JavaScript для работы со всеми 4 страницами (index, apply, applications, manage)

const STATUS_NAMES = {
  "new": "Новая",
  "in review": "На рассмотрении",
  "Approved": "Одобрена",
  "declined": "Отклонена"
};

const STATUS_CLASS = {
  "new": "b-new",
  "in review": "b-review",
  "Approved": "b-approved",
  "declined": "b-declined"
};

function showMsg(box, text, isError) {
  box.textContent = text;
  box.style.padding = "10px";
  box.style.marginBottom = "12px";
  box.style.borderRadius = "6px";
  box.style.fontSize = "14px";
  box.style.background = isError ? "#fee2e2" : "#d1fae5";
  box.style.color = isError ? "#991b1b" : "#065f46";
}

// 1. Главная страница: загрузка счётчиков
async function loadStats() {
  const counts = document.querySelectorAll(".stats-line strong");
  if (counts.length !== 5) return;
  const res = await fetch("/api/applications");
  const list = await res.json();
  counts[0].textContent = list.length;
  counts[1].textContent = list.filter((x) => x.status === "new").length;
  counts[2].textContent = list.filter((x) => x.status === "in review").length;
  counts[3].textContent = list.filter((x) => x.status === "Approved").length;
  counts[4].textContent = list.filter((x) => x.status === "declined").length;
}

// 2. Страница подачи заявки (/apply)
const applyForm = document.querySelector("#apply form");
if (applyForm) {
  const applyMsg = document.createElement("div");
  applyForm.insertBefore(applyMsg, applyForm.querySelector(".button-row"));

  applyForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = applyForm.querySelector('button[type="submit"]');
    btn.disabled = true;

    const bodyData = {
      full_name: document.getElementById("full_name").value.trim(),
      group_name: document.getElementById("group_name").value.trim(),
      birth_year: Number(document.getElementById("birth_year").value),
      phone: document.getElementById("phone").value.trim()
    };

    try {
      const res = await fetch("/api/applications", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(bodyData)
      });
      const data = await res.json();
      if (!res.ok) {
        showMsg(applyMsg, "Ошибка: " + (data.error || "проверьте данные"), true);
      } else {
        showMsg(applyMsg, `Заявка #${data.id} успешно отправлена!`, false);
        applyForm.reset();
      }
    } catch (err) {
      showMsg(applyMsg, "Нет связи с сервером", true);
    } finally {
      btn.disabled = false;
    }
  });
}

// 3. Страница списка заявок (/applications)
async function loadList() {
  const tbody = document.querySelector("#applications tbody");
  if (!tbody) return;

  const search = document.getElementById("search-input").value.trim();
  const status = document.getElementById("status-filter").value;
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (status) params.set("status", status);

  const res = await fetch("/api/applications?" + params.toString());
  const list = await res.json();
  tbody.innerHTML = "";

  for (const item of list) {
    const badgeClass = STATUS_CLASS[item.status] || "";
    const statusText = STATUS_NAMES[item.status] || item.status;
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>#${item.id}</td>
      <td><strong>${item.full_name}</strong></td>
      <td>${item.group_name}</td>
      <td>${item.phone}</td>
      <td><span class="badge ${badgeClass}">${statusText}</span></td>
      <td>${item.staff_comment || "—"}</td>
      <td><a href="/manage?id=${item.id}" class="link-action">Изменить</a></td>
    `;
    tbody.appendChild(tr);
  }
}

const filterForm = document.querySelector("#applications form");
if (filterForm) {
  filterForm.addEventListener("submit", (e) => {
    e.preventDefault();
    loadList();
  });
  filterForm.addEventListener("reset", () => {
    setTimeout(loadList, 0);
  });
  loadList();
}

// 4. Страница управления заявками (/manage)
async function loadCard(id) {
  if (!id) return;
  const res = await fetch("/api/applications/" + id);
  if (!res.ok) return;
  const item = await res.json();

  const meta = document.querySelectorAll("#manage .meta-grid > div");
  meta[0].querySelector("strong").textContent = item.full_name;
  meta[1].querySelector("span").textContent = item.group_name;
  meta[2].querySelector("span").textContent = item.phone;
  meta[3].querySelector("span").textContent = item.birth_year;
  meta[4].querySelector("span").textContent = item.created_at || "—";
  meta[5].querySelector("span").textContent = item.decision_date || "—";

  document.getElementById("m-status").value = item.status;
  document.getElementById("m-comment").value = item.staff_comment || "";
}

async function initManage() {
  const sel = document.getElementById("manage-select");
  if (!sel) return;

  const res = await fetch("/api/applications");
  const list = await res.json();
  sel.innerHTML = "";
  for (const item of list) {
    const opt = document.createElement("option");
    opt.value = item.id;
    opt.textContent = `#${item.id} — ${item.full_name} (${item.group_name})`;
    sel.appendChild(opt);
  }

  const urlId = new URLSearchParams(window.location.search).get("id");
  if (urlId) sel.value = urlId;
  if (sel.value) loadCard(sel.value);

  sel.addEventListener("change", (e) => loadCard(e.target.value));
}

const manageForm = document.querySelector("#manage form");
if (manageForm) {
  const manageMsg = document.createElement("div");
  manageForm.insertBefore(manageMsg, manageForm.querySelector('button[type="submit"]'));

  manageForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("manage-select").value;
    if (!id) return;

    const bodyData = {
      status: document.getElementById("m-status").value,
      staff_comment: document.getElementById("m-comment").value.trim()
    };

    const res = await fetch(`/api/applications/${id}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(bodyData)
    });
    const data = await res.json();

    if (!res.ok) {
      showMsg(manageMsg, "Ошибка: " + (data.error || "не удалось сохранить"), true);
    } else {
      showMsg(manageMsg, `Статус заявки #${id} обновлён на «${data.status}»`, false);
      loadCard(id);
    }
  });

  initManage();
}

// Загрузка счётчиков на главной
if (document.getElementById("home")) {
  loadStats();
}
