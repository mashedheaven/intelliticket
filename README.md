# IntelliTicket

IntelliTicket is an IT Service Management System (ITMS) for recording, categorising, assigning, and tracking support incidents. It combines a FastAPI and PostgreSQL backend with a Streamlit chatbot and incident-analysis dashboard.

The runnable application is in [`SystemCode`](SystemCode/).

## What it includes

- A FastAPI backend for incidents, comments, employees, knowledge articles, categories, issue resolutions, and users
- A Streamlit interface with an incident-reporting chatbot and analysis dashboard
- ML-assisted incident categorisation and rule-based ticket assignment
- PostgreSQL schema and seed data, plus monitoring and API-test assets

## Project layout

| Path | Purpose |
| --- | --- |
| [`SystemCode/backend`](SystemCode/backend/) | FastAPI application and database models |
| [`SystemCode/chatbot`](SystemCode/chatbot/) | Streamlit chatbot and incident dashboard |
| [`SystemCode/backend/classifier`](SystemCode/backend/classifier/) | Classification and ticket-assignment logic |
| [`SystemCode/classifier`](SystemCode/classifier/) | Earlier copy of the classification and assignment logic, not used by the application |
| [`SystemCode/sql_scripts`](SystemCode/sql_scripts/) | PostgreSQL schema, data import, and SQL utilities |
| [`SystemCode/monitoring`](SystemCode/monitoring/) | Metrics exporter and Grafana dashboard definition |
| [`SystemCode/tests`](SystemCode/tests/) | Postman collection and in-progress Python tests |
| [`Miscellaneous`](Miscellaneous/) | Source datasets and import notebook |

## Prerequisites

- Python 3.9 or later
- PostgreSQL 17 or later, including the `psql` and `createdb` commands
- Internet access for the first dependency/model download

The supplied `.bat` files automate a Windows-oriented setup. For macOS, Linux, or a custom PostgreSQL installation, use the manual steps below.

> The included SQL export was created with PostgreSQL 17.4. The current Windows installer script references PostgreSQL 15.4 while `db_setup.bat` assumes a PostgreSQL 17 path, so use the manual database instructions if the scripts cannot find `psql`.

## Quick start on Windows

Clone the repository, then run the following from the `SystemCode` directory:

```cmd
git clone https://github.com/mashedheaven/intelliticket.git
cd intelliticket\SystemCode
```

```cmd
python_check.bat
postgresql_check.bat
db_setup.bat
start.bat
```

`start.bat` starts the backend on port 8000 and the Streamlit interface on port 8501. The first backend launch can take longer because the classifier may download and initialise its model.

## Manual setup

From the repository root:

```bash
cd SystemCode
python -m venv .venv
```

Activate the environment:

```cmd
:: Windows Command Prompt
.venv\Scripts\activate
```

```bash
# macOS or Linux
source .venv/bin/activate
```

Install the project dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt -r requirements2.txt
python -m pip install frozendict==2.4.6
```

### Configure the database

If `backend/.env` does not already exist, create a local backend configuration file from the supplied template:

```cmd
copy backend\.env.example backend\.env
```

```bash
cp backend/.env.example backend/.env
```

Set `DATABASE_URL` in `backend/.env` to the credentials for your local PostgreSQL instance. For example:

```dotenv
DATABASE_URL=postgresql://YOUR_USER:YOUR_PASSWORD@localhost:5432/itmsdev
```

Create the database and load the included schema/data export:

```bash
createdb -U YOUR_USER itmsdev
psql -v ON_ERROR_STOP=1 -U YOUR_USER -d itmsdev -f sql_scripts/updated_export.dump
```

`updated_export.dump` is a plain-text PostgreSQL export despite its filename, so import it with `psql` rather than `pg_restore`.

### Start the application

Open two terminals with the virtual environment activated.

In the first terminal, run the API:

```bash
cd SystemCode/backend
python -m uvicorn main:app --reload
```

In the second terminal, run the interface:

```bash
cd SystemCode/chatbot
python -m streamlit run chatbot2.py
```

Then open:

- Streamlit application: <http://127.0.0.1:8501>
- API documentation: <http://127.0.0.1:8000/docs>
- API health check: <http://127.0.0.1:8000/health>

## Data and models

The dashboard reads the CSV files in `SystemCode/chatbot`, and the classifier uses `1000Records_incident.xlsx`. These files are included in the repository. On its first run, the classifier can download model assets and create local model output; allow additional startup time and keep generated model files out of version control.

## Verification and tests

After the backend starts, verify the service with:

```bash
curl http://127.0.0.1:8000/health
```

These tests need no running backend or database. From `SystemCode`:

```bash
python -m pip install pytest
python -m pytest tests/test_chatbot_ui.py tests/test_chatbot_flow.py tests/test_ticket_routing.py
```

- `test_chatbot_ui.py` covers the card HTML and dashboard numbers.
- `test_chatbot_flow.py` runs the real Streamlit app through every chat path with the API calls faked.
- `test_ticket_routing.py` checks which help desk agent gets which ticket, and that each ticket gets its own number and dates.

The repository also includes a Postman collection at [`SystemCode/tests/ITMS Collection.postman_collection.json`](SystemCode/tests/ITMS%20Collection.postman_collection.json). The other Python tests are in progress and currently need additional fixture/dependency cleanup before they are suitable as a reliable CI command.

## Security and repository hygiene

Keep real credentials in local `.env` or Streamlit secrets files only. The included `.gitignore` prevents new local configuration, caches, virtual environments, test databases, and generated model output from being added accidentally.

Git ignores do not remove files that are already tracked. If any secret has previously been committed, rotate it and deliberately remove it from Git tracking and history before using the project outside local development.
