
document.addEventListener("DOMContentLoaded", async function () {

    const page = document.getElementById("faultPage");

    if (!page) return;

    const faultType = document.getElementById("faultType");
    const faultTarget = document.getElementById("faultTarget");

    const simulateBtn = document.getElementById("simulateBtn");
    const resetBtn = document.getElementById("resetBtn");

    const messageBox = document.getElementById("faultMessage");

    let cy = null;
    let chart = null;
    let lastResult = null;
    let targetVersion = 0;
    let simulationVersion = 0;

    // THÔNG BÁO

    function showMessage(message, type = "info") {

        messageBox.replaceChildren();

        const alert = document.createElement("div");

        alert.className = `alert alert-${type}`;
        alert.textContent = message;

        messageBox.appendChild(alert);

    }

    // GỌI API

async function fetchJSON(url, options = {}) {

       const response = await fetch(url, options);

        if (!response.headers.get("content-type")?.includes("application/json")) {

            throw new Error(
                "Không nhận được dữ liệu JSON. Kiểm tra đăng nhập và quyền truy cập."
            );

        }

        const data = await response.json();

        if (!response.ok || data.success === false) {

            throw new Error(
                data.error || "Không tải được dữ liệu."
            );

        }

        return data;

    }

    // DANH SÁCH THIẾT BỊ

    async function loadTargets() {

        const version = ++targetVersion;

        faultTarget.disabled = true;
        simulateBtn.disabled = true;

        faultTarget.replaceChildren(
            new Option("Đang tải dữ liệu...", "")
        );

        try {

            const params = new URLSearchParams({
                type: faultType.value
            });

            const data = await fetchJSON(
                `${page.dataset.targetsUrl}?${params}`
            );

            if (version !== targetVersion) return;

            faultTarget.replaceChildren(
                new Option("-- Chọn đối tượng --", "")
            );

            data.targets.forEach(item => {

                const text =
                    `${item.code} - ${item.name} (${item.area})`;

                faultTarget.appendChild(
                    new Option(text, item.id)
                );

            });

        } catch (error) {

            if (version === targetVersion) {
                showMessage(error.message, "danger");
            }

        } finally {

            if (version === targetVersion) {

                faultTarget.disabled = false;
                simulateBtn.disabled = !cy;

            }

        }

    }

    // KHỞI TẠO SƠ ĐỒ

    async function loadTopology() {

        if (typeof cytoscape === "undefined") {

            throw new Error(
                "Không tải được thư viện Cytoscape.js."
            );

        }

        const data = await fetchJSON(
            page.dataset.topologyUrl
        );

        if (cy) cy.destroy();

        cy = cytoscape({

            container: document.getElementById("faultGraph"),

            elements: data.elements,

            style: [

                {
                    selector: "node",
                    style: {
                        "label": "data(label)",
                        "background-color": "#64748b",
                        "color": "#64748b",
                        "font-size": 9,
                        "text-valign": "bottom",
                        "text-margin-y": 5,
                        "width": 30,
                        "height": 30
                    }
                },

                {
                    selector: 'node[type="pon"]',
                    style: {
                        "background-color": "#2563eb",
                        "shape": "round-rectangle"
                    }
                },

                {
                    selector: 'node[type="odf"]',
                    style: {
                        "background-color": "#0f766e",
                        "shape": "rectangle"
                    }
                },

                {
                    selector: 'node[type="splitter"]',
                    style: {
                        "background-color": "#ea580c",
                        "shape": "diamond"
                    }
                },

                {
                    selector: 'node[type="ont"]',
                    style: {
                        "background-color": "#16a34a"
                    }
                },

                {
                    selector: "edge",
                    style: {
                        "width": 1.5,
                        "line-color": "#94a3b8",
                        "target-arrow-color": "#94a3b8",
                        "target-arrow-shape": "triangle",
                        "curve-style": "bezier"
                    }
                },

                {
                    selector: 'node[status != "active"]',
                    style: {
                        "background-color": "#64748b"
                    }
                },

                {
                    selector: 'edge[status != "active"]',
                    style: {
                        "line-color": "#64748b",
                        "line-style": "dashed"
                    }
                },

                {
                    selector: "node.affected",
                    style: {
                        "background-color": "#f97316",
                        "border-width": 2,
                        "border-color": "#ea580c"
                    }
                },

                {
                    selector: "edge.affected",
                    style: {
                        "line-color": "#f97316",
                        "target-arrow-color": "#f97316",
                        "width": 3
                    }
                },

                {
                    selector: "node.fault",
                    style: {
                        "background-color": "#dc2626",
                        "border-width": 3,
                        "border-color": "#991b1b"
                    }
                },

                {
                    selector: "edge.fault",
                    style: {
                        "line-color": "#dc2626",
                        "target-arrow-color": "#dc2626",
                        "line-style": "dashed",
                        "width": 5
                    }
                }

            ],

            layout: {
                name: "breadthfirst",
                directed: true,
                padding: 30,
                spacingFactor: 1.5,
                animate: false
            },

            autoungrabify: true,
            minZoom: 0.05,
            maxZoom: 4

        });

        cy.fit(undefined, 30);

    }

    // CẬP NHẬT THỐNG KÊ

    function updateStats(result) {

        document.getElementById("totalOnt").textContent =
            result.total_onts;

        document.getElementById("onlineOnt").textContent =
            result.online_after;

        document.getElementById("affectedOnt").textContent =
            result.affected_onts;

        document.getElementById("affectedSubscriber").textContent =
            result.affected_subscribers;

        document.getElementById("impactSummary").textContent =
            `Tỷ lệ ảnh hưởng: ${result.affected_percent}% số ONT ` +
            `đang kết nối trước sự cố. ` +
            `ONT mất kết nối từ trước: ${result.offline_before}.`;

    }

    // TÔ MÀU SƠ ĐỒ

    function highlightFault(result) {

        if (!cy) return;

        cy.elements().removeClass("affected fault");

        cy.batch(function () {

            result.affected_node_ids.forEach(id => {

                cy.getElementById(`n${id}`)
                    .addClass("affected");

            });

            result.affected_edge_ids.forEach(id => {

                cy.getElementById(`e${id}`)
                    .addClass("affected");

            });

            result.blocked_node_ids.forEach(id => {

                cy.getElementById(`n${id}`)
                    .addClass("fault");

            });

            result.blocked_edge_ids.forEach(id => {

                cy.getElementById(`e${id}`)
                    .addClass("fault");

            });

        });

        const affected = cy.elements(
            ".affected, .fault"
        );

        if (affected.length > 0) {

            cy.fit(affected, 60);

        }

    }

    // BIỂU ĐỒ

    function updateChart(online, affected, offline) {

        if (typeof Chart === "undefined") return;

        if (chart) chart.destroy();

        chart = new Chart(
            document.getElementById("faultChart"),
            {
                type: "doughnut",

                data: {
                    labels: [
                        "Còn kết nối",
                        "Mất kết nối do sự cố",
                        "Mất kết nối từ trước"
                    ],

                    datasets: [{
                        data: [
                            online,
                            affected,
                            offline
                        ],

                        backgroundColor: [
                            "#16a34a",
                            "#dc2626",
                            "#64748b"
                        ],

                        borderWidth: 0
                    }]
                },

                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "65%",

                    plugins: {
                        legend: {
                            position: "bottom"
                        }
                    }
                }
            }
        );

    }

    // BẢNG THUÊ BAO

    function updateSubscribers(subscribers) {

        const tbody = document.getElementById(
            "subscriberRows"
        );

        tbody.replaceChildren();

        if (!subscribers.length) {

            const row = tbody.insertRow();
            const cell = row.insertCell();

            cell.colSpan = 7;
            cell.className = "text-center";
            cell.textContent =
                "Không có thuê bao mới bị ảnh hưởng.";

            return;

        }

        subscribers.forEach((subscriber, index) => {

            const row = tbody.insertRow();

            const values = [
                index + 1,
                subscriber.code,
                subscriber.full_name,
                subscriber.ont,
                subscriber.area,
                subscriber.package
            ];

            values.forEach(value => {

                row.insertCell().textContent =
                    value ?? "";

            });

            const status = row.insertCell();

            const badge = document.createElement("span");

            badge.className = "badge bg-danger";

            badge.textContent = "Mất kết nối";

            status.appendChild(badge);

        });

    }

    // THỰC HIỆN MÔ PHỎNG

   
// THỰC HIỆN MÔ PHỎNG

simulateBtn.addEventListener("click", async function () {

    if (!faultTarget.value) {

        showMessage(
            "Vui lòng chọn thiết bị hoặc tuyến cáp.",
            "warning"
        );

        return;

    }

    const version = ++simulationVersion;

    simulateBtn.disabled = true;
    faultType.disabled = true;
    faultTarget.disabled = true;

    try {

        showMessage("Đang mô phỏng sự cố...");

        const params = new URLSearchParams({

            type: faultType.value,
            target: faultTarget.value

        });

        const csrfToken = document.querySelector(
            '#faultCsrfForm input[name="csrfmiddlewaretoken"]'
        ).value;

        const data = await fetchJSON(

            page.dataset.resultUrl,

            {
                method: "POST",

                headers: {

                    "X-CSRFToken": csrfToken,

                    "Content-Type":
                        "application/x-www-form-urlencoded"

                },

                body: params.toString()
            }

        );

        if (version !== simulationVersion) return;

        const result = data.result;

        lastResult = result;

        updateStats(result);

        highlightFault(result);

        updateSubscribers(result.subscribers);

        updateChart(
            result.online_after,
            result.affected_onts,
            result.offline_before
        );

        showMessage(

            `Sự cố tại ${result.target_code}: ` +
            `${result.affected_onts} ONT và ` +
            `${result.affected_subscribers} thuê bao ` +
            `bị ảnh hưởng. ` +
            `Đã lưu lịch sử #${data.history_id}.`,

            result.affected_onts > 0
                ? "danger"
                : "warning"

        );

    } catch (error) {

        if (version === simulationVersion) {

            showMessage(error.message, "danger");

        }

    } finally {

        if (version === simulationVersion) {

            simulateBtn.disabled = false;
            faultType.disabled = false;
            faultTarget.disabled = false;

        }

    }

});


    // KHÔI PHỤC MÔ PHỎNG

    resetBtn.addEventListener("click", function () {

        simulationVersion++;

        simulateBtn.disabled = !cy;
        faultType.disabled = false;
        faultTarget.disabled = false;

        if (cy) {

            cy.elements().removeClass("affected fault");

            cy.fit(undefined, 30);

        }

        if (lastResult) {

            const restored = {
                ...lastResult,
                online_after: lastResult.online_before,
                affected_onts: 0,
                affected_subscribers: 0,
                affected_percent: 0
            };

            updateStats(restored);

            updateChart(
                lastResult.online_before,
                0,
                lastResult.offline_before
            );

        }

        updateSubscribers([]);

        document.getElementById("impactSummary").textContent =
            "Đã xóa kịch bản sự cố mô phỏng.";

        showMessage(
            "Đã khôi phục trạng thái trước mô phỏng.",
            "success"
        );

        lastResult = null;

    });

    // VỪA KHUNG

    document.getElementById("fitFaultGraph")
        .addEventListener("click", function () {

            if (cy) cy.fit(undefined, 30);

        });

    faultType.addEventListener("change", loadTargets);

    // KHỞI ĐỘNG

    simulateBtn.disabled = true;

    try {

        await loadTopology();

        await loadTargets();

    } catch (error) {

        showMessage(error.message, "danger");

    }

});
