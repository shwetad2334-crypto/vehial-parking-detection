* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: Arial, sans-serif;
    background: #f4f7fb;
    color: #1e293b;
}

.layout {
    display: flex;
    min-height: 100vh;
}

.sidebar {
    width: 250px;
    background: #111827;
    color: white;
    padding: 25px 15px;
    position: fixed;
    height: 100vh;
}

.sidebar h2 {
    padding: 10px;
    margin-bottom: 25px;
}

.sidebar a {
    display: block;
    color: #cbd5e1;
    text-decoration: none;
    padding: 13px 15px;
    border-radius: 8px;
    margin-bottom: 6px;
}

.sidebar a:hover,
.sidebar a.active {
    background: #2563eb;
    color: white;
}

.sidebar i {
    width: 25px;
}

.main {
    margin-left: 250px;
    width: calc(100% - 250px);
    padding: 35px;
}

.main h1 {
    font-size: 30px;
}

.subtitle {
    color: #64748b;
    margin: 7px 0 25px;
}

.report-grid {
    display: grid;
    grid-template-columns: repeat(3,1fr);
    gap: 20px;
    margin-bottom: 30px;
}

.report-card {
    background: white;
    padding: 25px;
    border-radius: 14px;
    box-shadow: 0 5px 20px rgba(0,0,0,.05);
}

.report-card i {
    font-size: 25px;
    color: #2563eb;
    margin-bottom: 12px;
}

.report-card h3 {
    font-size: 30px;
}

.report-card p {
    color: #64748b;
}

.table-box {
    background: white;
    padding: 25px;
    border-radius: 14px;
    overflow-x: auto;
}

.table-box h2 {
    margin-bottom: 20px;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 600px;
}

th {
    background: #f8fafc;
    text-align: left;
    padding: 14px;
}

td {
    padding: 14px;
    border-top: 1px solid #e5e7eb;
}

.no-data {
    text-align: center;
    color: #64748b;
}

@media(max-width:800px) {

    .sidebar {
        width: 70px;
    }

    .sidebar h2 {
        font-size: 0;
    }

    .sidebar a {
        font-size: 0;
        text-align: center;
    }

    .sidebar i {
        font-size: 18px;
    }

    .main {
        margin-left: 70px;
        width: calc(100% - 70px);
        padding: 20px;
    }

    .report-grid {
        grid-template-columns: 1fr;
    }
}