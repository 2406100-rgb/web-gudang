// Main JS file for Warehouse Inventory System

document.addEventListener("DOMContentLoaded", function () {
    // 1. Sidebar Toggle
    const toggleBtn = document.getElementById("sidebarCollapse");
    const sidebar = document.getElementById("sidebar");
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener("click", function () {
            sidebar.classList.toggle("show");
        });
    }

    // 2. Setup Notification Polling
    initNotifications();

    // 3. Client-Side Table Interactive Search, Filter, and Sort
    setupTableInteractions();

    // 4. Dynamic Stock Validation on Outgoing Transaction Form
    setupOutgoingTransactionValidation();
});

// ==========================================
// NOTIFICATION SYSTEM
// ==========================================
let knownNotifIds = new Set();
let isFirstLoad = true;

function initNotifications() {
    // Poll every 15 seconds for new notifications
    fetchNotifications();
    setInterval(fetchNotifications, 15000);

    // Bind mark all read
    const markAllBtn = document.getElementById("markAllRead");
    if (markAllBtn) {
        markAllBtn.addEventListener("click", function (e) {
            e.preventDefault();
            e.stopPropagation();
            fetch("/api/notifikasi/read-all", { method: "POST" })
                .then(res => res.json())
                .then(data => {
                    if (data.status === "success") {
                        fetchNotifications();
                        showToast("Notifikasi", "Semua notifikasi ditandai dibaca.", "success");
                    }
                });
        });
    }
}

function fetchNotifications() {
    fetch("/api/notifikasi")
        .then(res => res.json())
        .then(data => {
            if (data.status === "success") {
                updateNotificationUI(data.notifications, data.unread_count);
            }
        })
        .catch(err => console.error("Error fetching notifications:", err));
}

function updateNotificationUI(notifications, unreadCount) {
    // Update badge count
    const badge = document.getElementById("notifBadge");
    if (badge) {
        if (unreadCount > 0) {
            badge.textContent = unreadCount;
            badge.style.display = "inline-block";
        } else {
            badge.style.display = "none";
        }
    }

    // Update list in dropdown
    const listContainer = document.getElementById("notifList");
    if (!listContainer) return;

    if (notifications.length === 0) {
        listContainer.innerHTML = '<div class="p-3 text-center text-muted">Tidak ada notifikasi.</div>';
        return;
    }

    let html = "";
    notifications.forEach(n => {
        const isUnread = n.status === "belum_dibaca";
        const unreadClass = isUnread ? "unread" : "";
        html += `
            <div class="notif-item ${unreadClass}" onclick="markAsRead(${n.id_notifikasi})">
                <div>${n.pesan}</div>
                <span class="time"><i class="fas fa-clock me-1"></i>${n.waktu_notif}</span>
            </div>
        `;

        // Check if there are new unread notifications that we haven't seen yet to trigger a toast
        if (isUnread && !knownNotifIds.has(n.id_notifikasi)) {
            knownNotifIds.add(n.id_notifikasi);
            if (!isFirstLoad) {
                // Play subtle sound or trigger toast pop-up
                showToast("Peringatan Stok Minimum", n.pesan, "warning");
            }
        } else if (!isUnread) {
            knownNotifIds.add(n.id_notifikasi);
        }
    });

    listContainer.innerHTML = html;
    isFirstLoad = false;

    // Update low stock warning list in dashboards if it exists
    updateDashboardRestockList(notifications.filter(n => n.status === 'belum_dibaca'));
}

function markAsRead(id) {
    fetch(`/api/notifikasi/read/${id}`, { method: "POST" })
        .then(res => res.json())
        .then(data => {
            fetchNotifications();
        });
}

function updateDashboardRestockList(lowStockNotifs) {
    const tableBody = document.getElementById("dashboardRestockBody");
    if (!tableBody) return;

    if (lowStockNotifs.length === 0) {
        tableBody.innerHTML = '<tr><td colspan="5" class="text-center text-success py-3"><i class="fas fa-check-circle me-1"></i> Semua stok dalam kondisi aman.</td></tr>';
        return;
    }

    let html = "";
    lowStockNotifs.forEach((n, idx) => {
        html += `
            <tr class="low-stock-row">
                <td>${idx + 1}</td>
                <td><span class="badge bg-danger">${n.kode_barang}</span></td>
                <td><strong>${n.nama_barang}</strong></td>
                <td><span class="text-danger font-monospace fw-bold">${n.stok}</span> / ${n.stok_minimum} ${n.satuan}</td>
                <td>
                    <span class="badge bg-warning text-dark"><i class="fas fa-exclamation-triangle me-1"></i> Butuh Restok</span>
                </td>
            </tr>
        `;
    });
    tableBody.innerHTML = html;
}

// ==========================================
// TOAST NOTIFICATIONS
// ==========================================
function showToast(title, message, type = "info") {
    const container = document.getElementById("toastContainer");
    if (!container) return;

    let iconClass = "fa-info-circle text-info";
    if (type === "warning") iconClass = "fa-exclamation-triangle text-warning";
    if (type === "success") iconClass = "fa-check-circle text-success";
    if (type === "danger") iconClass = "fa-times-circle text-danger";

    const toastId = "toast_" + Date.now();
    const html = `
        <div id="${toastId}" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="toast-header">
                <i class="fas ${iconClass} me-2"></i>
                <strong class="me-auto">${title}</strong>
                <small class="text-muted">Baru saja</small>
                <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">
                ${message}
            </div>
        </div>
    `;

    container.insertAdjacentHTML("beforeend", html);
    const toastEl = document.getElementById(toastId);
    const bsToast = new bootstrap.Toast(toastEl, { delay: 10000 });
    bsToast.show();

    // Auto remove element from DOM after hidden
    toastEl.addEventListener("hidden.bs.toast", function () {
        toastEl.remove();
    });
}

// ==========================================
// TABLE SEARCH, FILTER, AND SORTING
// ==========================================
function setupTableInteractions() {
    const searchInput = document.getElementById("tableSearch");
    const categoryFilter = document.getElementById("tableFilterCategory");
    const stockFilter = document.getElementById("tableFilterStock");
    const table = document.getElementById("interactiveTable");

    if (!table) return;

    const rows = Array.from(table.querySelectorAll("tbody tr"));
    const headers = Array.from(table.querySelectorAll("thead th"));

    // Filter Logic
    function filterTable() {
        const query = searchInput ? searchInput.value.toLowerCase() : "";
        const catId = categoryFilter ? categoryFilter.value : "";
        const stockStatus = stockFilter ? stockFilter.value : ""; // 'all', 'low', 'ok'

        rows.forEach(row => {
            const cells = Array.from(row.getElementsByTagName("td"));
            if (cells.length === 0) return;

            const textMatch = cells.some(cell => cell.textContent.toLowerCase().includes(query));
            
            // Category Match
            let catMatch = true;
            if (catId) {
                const rowCatId = row.getAttribute("data-kategori-id");
                catMatch = (rowCatId === catId);
            }

            // Stock Match
            let stockMatch = true;
            if (stockStatus) {
                const stok = parseInt(row.getAttribute("data-stok") || "0");
                const stokMin = parseInt(row.getAttribute("data-stok-min") || "0");
                if (stockStatus === "low") {
                    stockMatch = (stok <= stokMin);
                } else if (stockStatus === "ok") {
                    stockMatch = (stok > stokMin);
                }
            }

            if (textMatch && catMatch && stockMatch) {
                row.style.display = "";
            } else {
                row.style.display = "none";
            }
        });
    }

    if (searchInput) searchInput.addEventListener("input", filterTable);
    if (categoryFilter) categoryFilter.addEventListener("change", filterTable);
    if (stockFilter) stockFilter.addEventListener("change", filterTable);

    // Sorting Logic
    headers.forEach((header, index) => {
        // Only allow sorting on headers with class 'sortable'
        if (!header.classList.contains("sortable")) return;

        header.style.cursor = "pointer";
        header.innerHTML += ' <i class="fas fa-sort text-muted ms-1" style="font-size:0.8rem"></i>';

        let asc = true;
        header.addEventListener("click", () => {
            const tbody = table.querySelector("tbody");
            const sortedRows = rows.filter(r => r.style.display !== "none").sort((a, b) => {
                let aVal = a.cells[index].textContent.trim();
                let bVal = b.cells[index].textContent.trim();

                // If numeric comparison is required
                const aNum = parseFloat(aVal.replace(/[^0-9.-]+/g, ""));
                const bNum = parseFloat(bVal.replace(/[^0-9.-]+/g, ""));

                if (!isNaN(aNum) && !isNaN(bNum)) {
                    return asc ? aNum - bNum : bNum - aNum;
                }

                return asc ? aVal.localeCompare(bVal) : bVal.localeCompare(aVal);
            });

            // Re-append sorted rows to tbody
            sortedRows.forEach(row => tbody.appendChild(row));
            
            // Toggle direction
            asc = !asc;

            // Reset icons on other headers
            headers.forEach(h => {
                const icon = h.querySelector("i");
                if (icon) icon.className = "fas fa-sort text-muted ms-1";
            });

            const currentIcon = header.querySelector("i");
            if (currentIcon) {
                currentIcon.className = asc ? "fas fa-sort-up text-primary ms-1" : "fas fa-sort-down text-primary ms-1";
            }
        });
    });
}

// ==========================================
// OUTGOING TRANSACTION FORM VALIDATION
// ==========================================
function setupOutgoingTransactionValidation() {
    const barangSelect = document.getElementById("txKeluarBarang");
    const jumlahInput = document.getElementById("txKeluarJumlah");
    const stockWarning = document.getElementById("txKeluarStockWarning");
    const submitBtn = document.getElementById("txKeluarSubmitBtn");

    if (!barangSelect || !jumlahInput) return;

    function checkStockLimit() {
        const idBarang = barangSelect.value;
        const jumlah = parseInt(jumlahInput.value || "0");

        if (!idBarang || jumlah <= 0) {
            stockWarning.style.display = "none";
            submitBtn.removeAttribute("disabled");
            return;
        }

        fetch(`/api/barang/${idBarang}`)
            .then(res => res.json())
            .then(data => {
                if (data.status === "success") {
                    const currentStock = data.barang.stok;
                    const satuan = data.barang.satuan;
                    
                    if (jumlah > currentStock) {
                        stockWarning.innerHTML = `<i class="fas fa-exclamation-triangle me-1"></i> Stok tidak mencukupi! Stok saat ini: <strong>${currentStock} ${satuan}</strong>.`;
                        stockWarning.style.display = "block";
                        submitBtn.setAttribute("disabled", "true");
                    } else {
                        stockWarning.style.display = "none";
                        submitBtn.removeAttribute("disabled");
                    }
                }
            });
    }

    barangSelect.addEventListener("change", checkStockLimit);
    jumlahInput.addEventListener("input", checkStockLimit);
}

// ==========================================
// EXPORT FUNCTIONS (EXCEL & PDF)
// ==========================================
function exportLaporanExcel(tableId, title) {
    const table = document.getElementById(tableId);
    if (!table) {
        alert("Tabel laporan tidak ditemukan.");
        return;
    }
    
    // Check if SheetJS is loaded
    if (typeof XLSX === "undefined") {
        alert("Library Excel Export (SheetJS) belum selesai dimuat.");
        return;
    }

    const today = new Date().toISOString().slice(0, 10);
    const filename = `${title.replace(/\s+/g, '_')}_${today}.xlsx`;
    
    const wb = XLSX.utils.table_to_book(table, { sheet: "Laporan Inventaris" });
    XLSX.writeFile(wb, filename);
}

function exportLaporanPDF() {
    window.print();
}
