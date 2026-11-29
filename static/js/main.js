
:root {
    --sidebar: #142b49;
    --orange: #f97316;
    --background: #f1f5f9;
    --surface: #ffffff;
    --text: #1e293b;
    --muted: #64748b;
    --border: #e2e8f0;
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: "Segoe UI", Arial, sans-serif;
    background: var(--background);
    color: var(--text);
}

.app-layout {
    display: flex;
    min-height: 100vh;
}

/* SIDEBAR */

.sidebar {
    width: 255px;
    height: 100vh;
    background: var(--sidebar);
    color: white;
    position: fixed;
    overflow-y: auto;
    padding: 18px 12px;
    transition: transform 0.25s;
    z-index: 1000;
}

.brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 8px 25px;
}

.brand i {
    font-size: 38px;
    color: var(--orange);
}

.brand h4 {
    margin: 0;
    font-weight: 800;
    letter-spacing: 2px;
}

.brand small {
    color: #cbd5e1;
    font-size: 12px;
}

.menu-title {
    font-size: 11px;
    color: #94a3b8;
    font-weight: 600;
    margin: 22px 10px 8px;
}

.menu-link {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 11px 13px;
    margin: 4px 0;
    border-radius: 7px;
    color: #e2e8f0;
    text-decoration: none;
    font-size: 14px;
    transition: 0.2s;
}

.menu-link i {
    font-size: 17px;
}

.menu-link:hover {
    color: white;
    background: #294565;
}

.menu-link.active {
    background: var(--orange);
    color: white;
}

.disabled-menu {
    opacity: 0.5;
    cursor: not-allowed;
}

.logout-btn {
    width: 100%;
    border: none;
    background: transparent;
    text-align: left;
}

.sidebar-footer {
    padding: 25px 10px 10px;
    font-size: 11px;
    color: #94a3b8;
}

/* MAIN CONTENT */

.main-content {
    margin-left: 255px;
    width: calc(100% - 255px);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    transition: margin 0.25s, width 0.25s;
}

.topbar {
    min-height: 70px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
    padding: 12px 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}

.header-title {
    font-weight: 600;
    font-size: 16px;
}

.icon-button {
    color: var(--text);
    font-size: 22px;
}

.user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
}

.user-info i {
    font-size: 24px;
    color: var(--orange);
}

.page-content {
    padding: 25px;
    flex: 1;
}

.page-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 15px;
    margin-bottom: 20px;
}

.page-heading h2 {
    font-weight: 700;
    margin-bottom: 5px;
}

.page-heading p {
    color: var(--muted);
    margin: 0;
}

.system-status {
    color: #15803d;
    background: #dcfce7;
    border-radius: 20px;
    padding: 8px 14px;
    font-size: 13px;
}

/* DASHBOARD */

.stat-card {
    background: var(--surface);
    border-radius: 12px;
    border: 1px solid var(--border);
    padding: 22px;
    display: flex;
    align-items: center;
    gap: 18px;
    height: 115px;
    box-shadow: 0 3px 12px rgba(0,0,0,0.04);
    transition: transform 0.2s;
}

.stat-card:hover {
    transform: translateY(-3px);
}

.stat-card > i {
    width: 58px;
    height: 58px;
    display: grid;
    place-items: center;
    border-radius: 12px;
    font-size: 28px;
}

.stat-card span {
    color: var(--muted);
    font-size: 14px;
}

.stat-card h2 {
    margin: 4px 0 0;
    font-size: 30px;
    font-weight: 700;
}

.blue > i {
    color: #2563eb;
    background: #dbeafe;
}

.orange > i {
    color: #ea580c;
    background: #ffedd5;
}

.green > i {
    color: #16a34a;
    background: #dcfce7;
}

.purple > i {
    color: #7c3aed;
    background: #ede9fe;
}

.panel {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 22px;
    height: 100%;
}

.panel h5 {
    font-weight: 600;
    margin-bottom: 22px;
}

.panel h5 i {
    color: var(--orange);
    margin-right: 7px;
}

.chart-container {
    position: relative;
    height: 300px;
}

.main-footer {
    padding: 18px;
    color: var(--muted);
    text-align: center;
    font-size: 13px;
}

/* LOGIN */

.login-page {
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 25px;
    background: linear-gradient(135deg, #10233e, #244d75);
}

.login-container {
    width: 100%;
    max-width: 1000px;
    min-height: 540px;
    display: grid;
    grid-template-columns: 1fr 1fr;
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 20px 70px rgba(0,0,0,0.3);
}

.login-intro {
    padding: 50px;
    color: white;
    background: #142b49;
}

.login-logo {
    font-size: 65px;
    color: #f97316;
}

.login-intro h1 {
    font-size: 55px;
    font-weight: 800;
    margin-top: 12px;
}

.login-intro h3 {
    font-size: 22px;
    margin-bottom: 20px;
}

.login-intro p {
    color: #cbd5e1;
    line-height: 1.8;
}

.login-feature {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-top: 18px;
    font-size: 15px;
}

.login-feature i {
    color: #fb923c;
}

.login-form-panel {
    background: white;
    padding: 60px 45px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    color: #1e293b;
}

.login-form-panel h2 {
    font-weight: 700;
    font-size: 32px;
}

.login-form-panel input {
    min-height: 48px;
}

.login-button {
    background: #f97316;
    color: white;
    font-weight: 600;
    padding: 13px;
}

.login-button:hover {
    background: #ea580c;
    color: white;
}

.login-footer {
    margin-top: 35px;
    text-align: center;
    color: #64748b;
    font-size: 12px;
    line-height: 1.8;
}

/* DARK MODE */

body.dark-mode {
    --background: #0f172a;
    --surface: #1e293b;
    --text: #e2e8f0;
    --muted: #94a3b8;
    --border: #334155;
}

.dark-mode .table {
    --bs-table-bg: #1e293b;
    --bs-table-color: #e2e8f0;
    --bs-table-hover-bg: #334155;
    --bs-table-hover-color: #ffffff;
    --bs-table-border-color: #334155;
}

/* COLLAPSED SIDEBAR */

body.sidebar-hidden .sidebar {
    transform: translateX(-100%);
}

body.sidebar-hidden .main-content {
    margin-left: 0;
    width: 100%;
}

/* RESPONSIVE */

@media (max-width: 768px) {

    .sidebar {
        transform: translateX(-100%);
    }

    .main-content {
        margin-left: 0;
        width: 100%;
    }

    body.sidebar-open .sidebar {
        transform: translateX(0);
    }

    .header-title {
        display: none;
    }

    .page-content {
        padding: 15px;
    }

    .page-heading {
        align-items: flex-start;
        flex-direction: column;
    }

    .login-container {
        grid-template-columns: 1fr;
    }

    .login-intro {
        display: none;
    }

    .login-form-panel {
        padding: 35px 25px;
    }
}
