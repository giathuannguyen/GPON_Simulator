
document.addEventListener("DOMContentLoaded", function () {

    const dataElement = document.getElementById(
        "reportChartData"
    );

    if (!dataElement) {
        return;
    }

    if (typeof Chart === "undefined") {

        console.error("Chưa tải được Chart.js");

        return;
    }

    const data = JSON.parse(
        dataElement.textContent
    );

    const deviceCanvas = document.getElementById(
        "reportDeviceChart"
    );

    const operationCanvas = document.getElementById(
        "reportOperationChart"
    );

    const isDark = () => {

        return (
            document.body.classList.contains("dark-mode")
            || document.documentElement.dataset.bsTheme === "dark"
            || document.body.dataset.bsTheme === "dark"
        );
    };

    const textColor = () => {

        return isDark() ? "#e2e8f0" : "#475569";
    };

    const gridColor = () => {

        return isDark() ? "#334155" : "#e2e8f0";
    };

    let deviceChart = null;

    let operationChart = null;


    // =====================================
    // BIỂU ĐỒ THIẾT BỊ
    // =====================================

    if (deviceCanvas) {

        deviceChart = new Chart(deviceCanvas, {

            type: "doughnut",

            data: {

                labels: [
                    "OLT",
                    "ODF",
                    "Splitter",
                    "ONT"
                ],

                datasets: [{

                    data: data.devices,

                    backgroundColor: [
                        "#2563eb",
                        "#16a34a",
                        "#f59e0b",
                        "#8b5cf6"
                    ],

                    borderWidth: 0,

                    hoverOffset: 8
                }]
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                cutout: "62%",

                plugins: {

                    legend: {

                        position: "bottom",

                        labels: {

                            color: textColor(),

                            padding: 20
                        }
                    }
                }
            }
        });
    }


    // =====================================
    // BIỂU ĐỒ HOẠT ĐỘNG
    // =====================================

    if (operationCanvas) {

        operationChart = new Chart(operationCanvas, {

            type: "bar",

            data: {

                labels: [
                    "Mô phỏng",
                    "Cảnh báo",
                    "Sự cố",
                    "Bảo trì"
                ],

                datasets: [{

                    label: "Số lượng",

                    data: data.operations,

                    backgroundColor: [
                        "#2563eb",
                        "#dc2626",
                        "#f59e0b",
                        "#16a34a"
                    ],

                    borderRadius: 7,

                    maxBarThickness: 55
                }]
            },

            options: {

                responsive: true,

                maintainAspectRatio: false,

                plugins: {

                    legend: {
                        display: false
                    }
                },

                scales: {

                    x: {

                        ticks: {
                            color: textColor()
                        },

                        grid: {
                            display: false
                        }
                    },

                    y: {

                        beginAtZero: true,

                        ticks: {

                            color: textColor(),

                            precision: 0
                        },

                        grid: {
                            color: gridColor()
                        }
                    }
                }
            }
        });
    }


    // =====================================
    // CẬP NHẬT GIAO DIỆN DARK MODE
    // =====================================

    function updateTheme() {

        if (deviceChart) {

            deviceChart.options.plugins.legend.labels.color =
                textColor();

            deviceChart.update("none");
        }

        if (operationChart) {

            operationChart.options.scales.x.ticks.color =
                textColor();

            operationChart.options.scales.y.ticks.color =
                textColor();

            operationChart.options.scales.y.grid.color =
                gridColor();

            operationChart.update("none");
        }
    }

    const observer = new MutationObserver(updateTheme);

    observer.observe(document.body, {

        attributes: true,

        attributeFilter: [
            "class",
            "data-bs-theme"
        ]
    });

    observer.observe(document.documentElement, {

        attributes: true,

        attributeFilter: [
            "class",
            "data-bs-theme"
        ]
    });

});
