(function () {
const form = document.getElementById("upload-form");
const input = document.getElementById("file-input");
const btn = document.getElementById("upload-btn");
const err = document.getElementById("file-error");
const MAX = 5 * 1024 * 1024; // 5 MB
const okExt = [".csv", ".xlsx"];

function showError(msg) {
    err.textContent = msg;
    err.style.display = "block";
    btn.disabled = true;
}
function clearError() {
    err.textContent = "";
    err.style.display = "none";
}

function validateFile(file) {
    if (!file) return { ok: false, msg: "Please select a file." };
    const name = file.name.toLowerCase();
    const ext = name.slice(name.lastIndexOf("."));
    if (!okExt.includes(ext)) return { ok: false, msg: "Unsupported file type. Use .csv or .xlsx." };
    if (file.size > MAX) return { ok: false, msg: "File is too large. Max allowed is 5 MB." };
    return { ok: true };
}

input.addEventListener("change", () => {
    clearError();
    const file = input.files && input.files[0];
    const res = validateFile(file);
    btn.disabled = !res.ok;
    if (!res.ok) showError(res.msg);
});

form.addEventListener("submit", (e) => {
e.preventDefault();
clearError();

const file = input.files && input.files[0];
const res = validateFile(file);
if (!res.ok) {
    showError(res.msg);
    return;
}

const wrap = document.getElementById("progress-wrap");
const bar = document.querySelector("#progress > div");
const lab = document.getElementById("progress-label");
wrap.style.display = "block";
bar.style.width = "0%";
lab.textContent = "0%";

if (typeof showLoading === "function") showLoading("Uploading…");

  // Build form data
const fd = new FormData(form);
const xhr = new XMLHttpRequest();

xhr.upload.addEventListener("progress", (ev) => {
    if (ev.lengthComputable) {
      const pct = Math.round((ev.loaded / ev.total) * 100);
    bar.style.width = pct + "%";
    lab.textContent = pct + "%";
    }
});

xhr.addEventListener("load", () => {
    if (xhr.status >= 200 && xhr.status < 300) {
      // Server returns the rendered upload.html page again (with preview)
    document.open();
    document.write(xhr.responseText);
    document.close();
    } else {
    showError(`Upload failed (${xhr.status}). Try again.`);
    if (typeof hideLoading === "function") hideLoading();
    }
});

xhr.addEventListener("error", () => {
    showError("Network error during upload.");
    if (typeof hideLoading === "function") hideLoading();
});

xhr.open("POST", form.action);
xhr.send(fd);
});

})();
