
document.addEventListener("DOMContentLoaded", function () {

    const container = document.getElementById("cy");

    if (!container) return;

    let cy = null;
    let selectedNode = null;
    let requestVersion = 0;

    const areaFilter = document.getElementById("areaFilter");
    const deviceInfo = document.getElementById("deviceInfo");
    const highlightButton = document.getElementById("highlightPath");

    const statusNames = {
        active: "Hoạt động",
        inactive: "Ngừng hoạt động",
        fault: "Sự cố",
        broken: "Đứt cáp",
        maintenance: "Bảo trì"
    };

    const typeNames = {
        pon: "Cổng PON của OLT",
        odf: "Cổng ODF",
        splitter: "Cổng Splitter",
        ont: "Thiết bị ONT",
        unknown: "Không xác định"
    };

    function notify(message, success = true) {

        const box = document.getElementById("graphMessage");

        box.replaceChildren();

        const alert = document.createElement("div");

        alert.className = success
            ? "alert alert-success"
            : "alert alert-danger";

        alert.textContent = message;

        box.appendChild(alert);

    }

    // Hiển thị thông tin an toàn

    function showInfo(items) {

        deviceInfo.replaceChildren();

        items.forEach(([label, value]) => {

            const row = document.createElement("div");
            row.className = "info-row";

            const title = document.createElement("small");
            title.textContent = label;

            const content = document.createElement("strong");
            content.textContent = value ?? "—";

            row.append(title, content);
            deviceInfo.appendChild(row);

        });

    }

    // Tự động sắp xếp sơ đồ

    function runLayout() {

        if (!cy) return;

        cy.layout({
            name: "breadthfirst",
            directed: true,
            roots: cy.nodes('[type = "pon"]'),
            padding: 40,
            spacingFactor: 1.5,
            avoidOverlap: true,
            animate: false
        }).run();

    }

    // Tải dữ liệu từ Django

    async function loadGraph() {

        const version = ++requestVersion;

        try {

            const url = new URL(
                container.dataset.url,
                window.location.origin
            );

            url.searchParams.set(
                "area",
                areaFilter.value
            );

            const response = await fetch(url);

            if (!response.ok) {
                throw new Error("Không tải được sơ đồ.");
            }

            const data = await response.json();

            if (version !== requestVersion) return;

            if (cy) cy.destroy();

            selectedNode = null;

            highlightButton.disabled = true;

            deviceInfo.textContent =
                "Chọn một thiết bị để xem thông tin.";

            document.getElementById("nodeCount")
                .textContent = data.total_nodes;

            document.getElementById("edgeCount")
                .textContent = data.total_connections;

            cy = cytoscape({

                container: container,

                elements: data.elements,

                autoungrabify: !data.can_edit,

                minZoom: 0.03,
                maxZoom: 4,

                layout: {
                    name: "preset"
                },

                style: [

                    {
                        selector: "node",

                        style: {
                            "label": "data(label)",
                            "background-color": "#64748b",
                            "color": "#ffffff",
                            "font-size": 10,
                            "text-wrap": "wrap",
                            "text-max-width": 130,
                            "text-valign": "center",
                            "text-halign": "center",
                            "shape": "round-rectangle",
                            "width": 145,
                            "height": 55,
                            "border-width": 2,
                            "border-color": "#ffffff"
                        }
                    },

                    {
                        selector: 'node[type = "pon"]',
                        style: {
                            "background-color": "#2563eb"
                        }
                    },

                    {
                        selector: 'node[type = "odf"]',
                        style: {
                            "background-color": "#0f766e"
                        }
                    },

                    {
                        selector: 'node[type = "splitter"]',
                        style: {
                            "background-color": "#ea580c"
                        }
                    },

                    {
                        selector: 'node[type = "ont"]',
                        style: {
                            "background-color": "#16a34a",
                            "width": 100
                        }
                    },

                    {
                        selector: 'node[status = "fault"]',
                        style: {
                            "background-color": "#dc2626"
                        }
                    },

                    {
                        selector: 'node[status = "inactive"]',
                        style: {
                            "background-color": "#64748b"
                        }
                    },

                    {
                        selector: 'node[status = "maintenance"]',
                        style: {
                            "background-color": "#ca8a04"
                        }
                    },

                    {
                        selector: "edge",

                        style: {
                            "width": 2,
                            "line-color": "#94a3b8",
                            "target-arrow-color": "#94a3b8",
                            "target-arrow-shape": "triangle",
                            "curve-style": "bezier",
                            "label": "data(label)",
                            "font-size": 9,
                            "color": "#475569",
                            "text-background-color": "#ffffff",
                            "text-background-opacity": 1,
                            "text-background-padding": 3
                        }
                    },

                    {
                        selector: 'edge[status != "active"]',

                        style: {
                            "line-color": "#dc2626",
                            "target-arrow-color": "#dc2626",
                            "line-style": "dashed"
                        }
                    },

                    {
                        selector: ":selected",

                        style: {
                            "border-color": "#facc15",
                            "border-width": 4
                        }
                    },

                    {
                        selector: ".highlighted",

                        style: {
                            "border-color": "#facc15",
                            "border-width": 4,
                            "line-color": "#facc15",
                            "target-arrow-color": "#facc15",
                            "width": 5
                        }
                    },

                    {
                        selector: "node.highlighted",
                        style: {
                            "width": 145
                        }
                    },

                    {
                        selector: ".dimmed",
                        style: {
                            "opacity": 0.15
                        }
                    }

                ]

            });

            const hasPositions = cy.nodes().some(node => {

                const position = node.position();

                return position.x !== 0 || position.y !== 0;

            });

            if (!hasPositions) {

                runLayout();

            } else {

                cy.fit(undefined, 40);

            }

            // Nhấn vào thiết bị

            cy.on("tap", "node", function (event) {

                selectedNode = event.target;

                const data = selectedNode.data();

                showInfo([
                    ["Mã nút", data.code],
                    ["Tên", data.name],
                    ["Loại", typeNames[data.type]],
                    ["Thiết bị", data.label],
                    ["Trạng thái", statusNames[data.status]]
                ]);

                highlightButton.disabled = false;

            });

            // Nhấn vào tuyến cáp

            cy.on("tap", "edge", function (event) {

                const data = event.target.data();

                selectedNode = null;
                highlightButton.disabled = true;

                showInfo([
                    ["Mã tuyến", data.fiber_code],
                    ["Chiều dài", data.length + " km"],
                    [
                        "Suy hao Downstream",
                        data.downstream_loss + " dB"
                    ],
                    [
                        "Suy hao Upstream",
                        data.upstream_loss + " dB"
                    ],
                    ["Trạng thái", statusNames[data.status]]
                ]);

            });

        } catch (error) {

            if (version === requestVersion) {
                notify(error.message, false);
            }

        }

    }

    // Phóng to

    document.getElementById("zoomIn").onclick = () => {

        if (!cy) return;

        cy.zoom({
            level: Math.min(cy.zoom() * 1.2, 4),
            renderedPosition: {
                x: cy.width() / 2,
                y: cy.height() / 2
            }
        });

    };

    // Thu nhỏ

    document.getElementById("zoomOut").onclick = () => {

        if (!cy) return;

        cy.zoom({
            level: Math.max(cy.zoom() / 1.2, 0.03),
            renderedPosition: {
                x: cy.width() / 2,
                y: cy.height() / 2
            }
        });

    };

    document.getElementById("fitGraph").onclick = () => {

        if (cy) cy.fit(undefined, 40);

    };

    document.getElementById("autoLayout").onclick = runLayout;

    areaFilter.addEventListener("change", loadGraph);

    // Làm nổi bật đường truyền về OLT

    highlightButton.onclick = function () {

        if (!cy || !selectedNode) return;

        cy.elements().removeClass("highlighted dimmed");

        const path = selectedNode.predecessors()
            .union(selectedNode);

        cy.elements().not(path).addClass("dimmed");

        path.addClass("highlighted");

    };

    document.getElementById("clearHighlight").onclick = () => {

        if (!cy) return;

        cy.elements().removeClass("highlighted dimmed");

    };

    // Lưu vị trí các nút

    const saveButton = document.getElementById("savePositions");

    if (saveButton) {

        saveButton.onclick = async function () {

            if (!cy) return;

            const positions = cy.nodes().map(node => ({

                id: node.data("db_id"),
                x: node.position("x"),
                y: node.position("y")

            }));

            const csrf = document.querySelector(
                "#csrfForm input[name=csrfmiddlewaretoken]"
            ).value;

            try {

                const response = await fetch(
                    container.dataset.saveUrl,
                    {
                        method: "POST",

                        headers: {
                            "Content-Type": "application/json",
                            "X-CSRFToken": csrf
                        },

                        body: JSON.stringify({
                            positions: positions
                        })
                    }
                );

                const result = await response.json();

                notify(
                    result.message,
                    response.ok && result.success
                );

            } catch (error) {

                notify("Không thể lưu sơ đồ.", false);

            }

        };

    }

    // Xuất sơ đồ thành ảnh PNG

    document.getElementById("exportPNG").onclick = () => {

        if (!cy) return;

        const image = cy.png({
            full: true,
            scale: 2,
            bg: "#ffffff"
        });

        const link = document.createElement("a");

        link.href = image;
        link.download = "So_do_mang_GPON.png";

        link.click();

    };

    // Kiểm tra thư viện

    if (typeof cytoscape === "undefined") {

        notify(
            "Không tải được Cytoscape.js. Hãy kiểm tra Internet.",
            false
        );

        return;

    }

    loadGraph();

});
