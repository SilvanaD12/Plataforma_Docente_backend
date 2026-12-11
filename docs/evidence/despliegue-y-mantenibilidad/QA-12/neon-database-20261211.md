# Cloud Database Infrastructure (Neon PostgreSQL)

* **Related Task:** QA-12 (`[BE] Sergio`)
* **Measurement / Capture Date:** 2026-12-11

## 1. Instance & Project Configuration

* **Project Name:** `plataforma-docente-db` (`weathered-pine-283...`)
* **Cloud Provider & Region:** AWS `US East 2 (Ohio)`
* **Plan:** Free plan
* **Database Engine:** PostgreSQL **18**
* **Default Active Branch:** `production` (`br-shiny-mode-bexv...`, created on `2026-11-08 23:43:41`, never expires)
* **Active Resources:** 1 database, 1 compute endpoint (`0.25 ↔ 2 CU` autoscaling, automatic scale-to-zero on inactivity)
* **Point-in-Time Recovery (History Retention):** 6 hours
* **IP Restrictions:** None configured (`None set`)

## 2. Recorded Resource Usage (since 2026-11-30)

| Metric | Recorded Value |
| :--- | :--- |
| **Compute** | `3.38 CU-hrs` |
| **Storage** | `42.21 MB` |
| **History** | `152.24 kB` |
| **Network Transfer** | `8.98 MB` |