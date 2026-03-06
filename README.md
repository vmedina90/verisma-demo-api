# Verisma Demo Lookup API

Lightweight mock API that returns patient-record data for the Verisma Block Agent demo.
All data is hardcoded -- no external database required.

---

## Quick Start (local)

```bash
cd verisma_demo_api
pip install -r requirements.txt
python main.py          # starts on http://localhost:8000
```

Interactive docs at `http://localhost:8000/docs`.

---

## Deploy to Render (recommended for demo)

1. Push this folder to a GitHub repo (or use a mono-repo).
2. Create a new **Web Service** on [render.com](https://render.com).
3. Set:
   - **Root Directory**: `verisma_demo_api`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Deploy. You'll get a stable URL like `https://verisma-demo-api.onrender.com`.

---

## Endpoint

### `POST /api/v1/lookup`

Accepts any combination of filters and returns matching records.

**Request body:**

| Field           | Type   | Required | Notes                        |
|-----------------|--------|----------|------------------------------|
| `date_of_birth` | string | Yes      | Format: `MM/DD/YYYY`        |
| `first_name`    | string | Yes      |                              |
| `last_name`     | string | Yes      |                              |
| `facility_name` | string | No       | Partial match, case-insensitive |
| `request_date`  | string | No       | Format: `MM/DD/YYYY`        |

**Response body:**

| Field         | Type   | Values                                          |
|---------------|--------|-------------------------------------------------|
| `count`       | int    | Number of matching records                      |
| `result_type` | string | `single_result`, `multiple_results`, `no_results` |
| `records`     | array  | Each record has `invoice_id`, `facility_name`, `request_date`, `status`, `status_message` |

---

## Demo Data Cheat Sheet

| Patient         | DOB          | Records | Facility                                  | Path Tested                      |
|-----------------|--------------|---------|-------------------------------------------|----------------------------------|
| Sarah Mitchell  | 03/15/1985   | 1       | Memorial Regional Hospital                | Single record                    |
| James Rodriguez | 10/22/1975   | 2       | Sunrise Medical Center / Lakewood Community Hospital | Multiple → facility narrows to 1 |
| Henry Pirtle    | 07/04/1960   | 3       | West Tennessee Healthcare - Hospitals (all 3) | Multiple → facility still multiple → request date narrows to 1 |

### Henry Pirtle detail (3 records, same facility)

| Invoice ID      | Request Date | Status    |
|-----------------|-------------|-----------|
| 1007474-37503   | 09/08/2025  | Archived  |
| 1007474-41902   | 12/15/2025  | Canceled  |
| 1007474-42434   | 01/03/2026  | Archived  |

---

## SmartFlows EXTCALL Configuration

The block agent has **3 wait turns**. Each one pauses the agent and hands control back to SmartFlows to do an API call and then resume the agent with a signal.

### Wait Turn 1: `request_lookup`

Triggered after the agent collects DOB + first name + last name.

**EXTCALL block:**
- Method: `POST`
- URL: `https://<your-render-url>/api/v1/lookup`
- Content-Type: `application/json`
- Body:
```json
{
  "date_of_birth": "$date_of_birth",
  "first_name": "$first_name",
  "last_name": "$last_name"
}
```
- Response Variables:
  - `$result_type` ← `result_type`
  - `$record_count` ← `count`
  - `$status_message` ← `records[0].status_message`

**Decision block after EXTCALL:**
- `$result_type` == `single_result` → Resume agent with `{"request_lookup": "single_result"}` + set `data.status_message = $status_message`
- `$result_type` == `multiple_results` → Resume agent with `{"request_lookup": "multiple_results"}`
- `$result_type` == `no_results` → Resume agent with `{"request_lookup": "no_results"}`

---

### Wait Turn 2: `facility_lookup`

Triggered after the agent collects facility name (only reached when initial lookup returned multiple results).

**EXTCALL block:**
- Method: `POST`
- URL: `https://<your-render-url>/api/v1/lookup`
- Content-Type: `application/json`
- Body:
```json
{
  "date_of_birth": "$date_of_birth",
  "first_name": "$first_name",
  "last_name": "$last_name",
  "facility_name": "$facility_name"
}
```
- Response Variables: same as Wait Turn 1

**Decision block after EXTCALL:**
- `$result_type` == `single_result` → Resume agent with `{"facility_lookup": "single_result"}` + set `data.status_message = $status_message`
- `$result_type` == `multiple_results` → Resume agent with `{"facility_lookup": "multiple_results"}`
- `$result_type` == `no_results` → Resume agent with `{"facility_lookup": "no_results"}`

---

### Wait Turn 3: `date_lookup`

Triggered after the agent collects request date (only reached when facility still returned multiple results).

**EXTCALL block:**
- Method: `POST`
- URL: `https://<your-render-url>/api/v1/lookup`
- Content-Type: `application/json`
- Body:
```json
{
  "date_of_birth": "$date_of_birth",
  "first_name": "$first_name",
  "last_name": "$last_name",
  "facility_name": "$facility_name",
  "request_date": "$request_date"
}
```
- Response Variables: same as Wait Turn 1

**Decision block after EXTCALL:**
- `$result_type` == `single_result` → Resume agent with `{"date_lookup": "single_result"}` + set `data.status_message = $status_message`
- Anything else → Resume agent with `{"date_lookup": "no_match"}`

---

## Variable Mapping Reference

| Agent Tool Variable | SmartFlows Variable | Format       |
|---------------------|---------------------|--------------|
| `date_of_birth`     | `$date_of_birth`    | MM/DD/YYYY   |
| `first_name`        | `$first_name`       |              |
| `last_name`         | `$last_name`        |              |
| `facility_name`     | `$facility_name`    |              |
| `request_date`      | `$request_date`     | MM/DD/YYYY   |

---

## Demo Walkthrough

1. **Sarah Mitchell (DOB 03/15/1985)** — DOB + name → single record → agent delivers "in process" status
2. **James Rodriguez (DOB 10/22/1975)** — DOB + name → multiple → asks facility → "Sunrise Medical Center" → single record → "completed"
3. **Henry Pirtle (DOB 07/04/1960)** — DOB + name → multiple → asks facility → "West Tennessee Healthcare" → still multiple → asks request date → "January 3, 2026" → single record → "archived"
