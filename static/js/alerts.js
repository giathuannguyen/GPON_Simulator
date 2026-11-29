
document.addEventListener("DOMContentLoaded", function () {

    const scanForm = document.getElementById("scanForm");

    const scanButton = document.getElementById("scanButton");

    const resolveForm = document.getElementById("resolveForm");

    // Hiệu ứng khi quét hệ thống

    if (scanForm && scanButton) {

        scanForm.addEventListener("submit", function () {

            scanButton.disabled = true;

            scanButton.innerHTML = `
                <span class="spinner-border
                             spinner-border-sm"
                      role="status">
                </span>
                Đang quét hệ thống...
            `;

        });

    }

    // Xác nhận hoàn tất xử lý

    if (resolveForm) {

        resolveForm.addEventListener("submit", function (event) {

            const confirmed = window.confirm(
                "Bạn có chắc chắn muốn hoàn tất xử lý cảnh báo này?"
            );

            if (!confirmed) {

                event.preventDefault();

            }

        });

    }

});
