# IntelliTicket

IntelliTicket is an IT Service Management System (ITMS) for recording, categorising, assigning, and tracking support incidents. It combines a FastAPI and PostgreSQL backend with a Streamlit chatbot and incident-analysis dashboard.

The runnable application is in [`SystemCode`](SystemCode/).

## What it includes

- A FastAPI backend for incidents, comments, employees, knowledge articles, categories, issue resolutions, and users
- A Streamlit interface with an incident-reporting chatbot and analysis dashboard
- ML-assisted incident categorisation and rule-based ticket assignment
- PostgreSQL schema and seed data, automated tests, and a Postman collection

## Project layout

| Path | Purpose |
| --- | --- |
| [`SystemCode/backend`](SystemCode/backend/) | FastAPI application and database models |
| [`SystemCode/chatbot`](SystemCode/chatbot/) | Streamlit chatbot and incident dashboard |
| [`SystemCode/backend/classifier`](SystemCode/backend/classifier/) | Classification and ticket-assignment logic |
| [`SystemCode/classifier`](SystemCode/classifier/) | Earlier copy of the classification and assignment logic, not used by the application |
| [`SystemCode/sql_scripts`](SystemCode/sql_scripts/) | PostgreSQL schema, data import, and SQL utilities |
| [`SystemCode/monitoring`](SystemCode/monitoring/) | Placeholders for monitoring, still empty |
| [`SystemCode/tests`](SystemCode/tests/) | Automated tests and Postman collection |
| [`Miscellaneous`](Miscellaneous/) | Source datasets and import notebook |

## Prerequisites

- Python 3.9 or later
- PostgreSQL 15 or later, including the `psql` and `createdb` commands
- Internet access for the first dependency/model download

The supplied `.bat` files automate the setup on Windows, and install Python 3.12 and PostgreSQL 17 if they are missing. For macOS, Linux, or a PostgreSQL installation of your own, use the manual steps below.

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

If `python_check.bat` had to install Python, open a new window before the next step. `db_setup.bat` works with the PostgreSQL installation from `postgresql_check.bat`, and leaves an existing `itmsdev` database as it is.

`start.bat` starts the backend on port 8000 and the Streamlit interface on port 8501, then opens the chatbot in your browser. Press Enter in its window to stop both.

> The very first start downloads the BERT model and trains the classifier. Without a graphics card that can take half an hour or more. Later starts take seconds.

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

From `SystemCode`, with the virtual environment activated:

```bash
python start.py
```

This does the same as `start.bat`. To see changes to the backend code straight away, run the two parts in a terminal each instead. In the first terminal, run the API:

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

The dashboard reads the CSV files in `SystemCode/chatbot`, and the classifier learns from `1000Records_incident.xlsx`. These files are included in the repository.

The trained model is saved in `SystemCode/backend/classifier/saved_model`, together with a chart of the training (`training_progress.png`). Delete that folder to train it again on the next start, for example after changing the spreadsheet.

Tickets are assigned to people from the `employee` table whose department is `Helpdesk` and whose status is `Active`. A ticket is as serious as the most serious of its impact, urgency, severity, and the requester's band. That level is saved as its priority: high goes to bands M1 and E3, medium to E2, and low to E1. Among those, the person with the fewest open tickets is next.

[`import.ipynb`](Miscellaneous/import_records_from_xlsx/import.ipynb) adds the tickets and staff from the spreadsheets next to it to a running installation. The supplied database already contains both.

### Updating an older installation

- Install the dependencies again.
- Delete `SystemCode/backend/classifier/saved_model` once. Older models were trained with the category weights mixed up.
- Run the cell of `import.ipynb` that reads `Employee.xlsx` once. Older databases have most staff records in the wrong columns, and 15 people are missing.

## Verification and tests

After the backend starts, verify the service with:

```bash
curl http://127.0.0.1:8000/health
```

The automated tests need no running backend. From `SystemCode`:

```bash
python -m pip install pytest httpx
python -m pytest tests
```

- `backend_tests` runs the whole API on a temporary PostgreSQL database, which it creates next to the one in `DATABASE_URL` and deletes afterwards. Without a PostgreSQL server these tests are skipped.
- `test_chatbot_ui.py` covers the card HTML and dashboard numbers.
- `test_chatbot_flow.py` runs the real Streamlit app through every chat path with the API calls faked.
- `test_classifier.py` trains, saves, and loads a tiny stand-in for the classifier.
- `test_ticket_routing.py` checks which help desk agent gets which ticket, and that each ticket gets its own number and dates.

The repository also includes a Postman collection at [`SystemCode/tests/ITMS Collection.postman_collection.json`](SystemCode/tests/ITMS%20Collection.postman_collection.json). Its requests go to the address in the collection variable `URL`.

## Security and repository hygiene

Keep real credentials in local `.env` or Streamlit secrets files only. The included `.gitignore` prevents new local configuration, caches, virtual environments, test databases, and generated model output from being added accidentally.

Git ignores do not remove files that are already tracked. If any secret has previously been committed, rotate it and deliberately remove it from Git tracking and history before using the project outside local development.
