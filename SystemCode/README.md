

# Environment Setup for ITMS (Windows Only)

This repository contains scripts to **automatically set up the environment required to run ITMS (Intelligent Transport Management System)** on Windows.

> ⚠️ **Note:** Internet connection and administrator privileges are required for setup.

---

## Prerequisites

The following software is required to run ITMS:

1. **Python 3.9 and onwards**
2. **Python pip libraries**
3. **PostgreSQL 17**

> ✅ If Python 3,9 and above and/or PostgreSQL 17 are already installed on your system, you may skip only step 3 as described below. Other steps are still required to complete environment setup. If not, you may have to uninstall and upgrade to that version manually.

---

## Semi-Automated Setup Instructions 
>(Recommended for users with no Python and PostgreSQL installed. If it is already installed with the required version, please proceed to manual set up after this topic)

![image](https://github.com/user-attachments/assets/284c8fff-dac6-4fed-af40-0bffddf075c0)
1. **Clone or unzip** this repository and navigate to the `SystemCode` directory.
2. **Run `python_check.bat`**
   This will install Python (if not already installed) and all required pip libraries.

   > 🔒 You may be prompted to allow administrator privileges.
3. **Run `postgresql_check.bat`**
   This will install PostgreSQL.

   > 🔒 Administrator privileges may be required.
4. **Run `db_setup.bat`**
   This sets up the ITMS database.

   * Database Name: `itmsdev`
   * Username: `postgres`
   * Password: `itmsdev123`


---

## Troubleshooting Setup (Manual Install)

If any of the steps above fail:

1. **Manually install the required software**:

   * [Download Python 3.9](https://www.python.org/ftp/python/3.9.13/python-3.9.13-amd64.exe)
   * [Download PostgreSQL](https://sbp.enterprisedb.com/getfile.jsp?fileid=1259505)

2. **After manual installation**, repeat steps 1, 2, and 4:

   * Run `python_check.bat`
   * Run `db_setup.bat`

---

## Launching ITMS

Once the environment setup is complete:

### ✅ **Option 1: Easy Launch**

Run the `start.bat` file located in the `SystemCode` directory.

To note that if you are launching for the first time: 
1. the backend will take quite some time to launch. Please wait for some time and check the progress with the minimised command prompt under the title FastAPI

2. Streamlit will prompt for email address, press enter on your keyboard and continue. 

3. After the first time launch, if launching again through start.bat these will not repeat and start as expected without errors


---

### ⚙️ **Option 2: Manual Launch**

If `start.bat` fails, launch ITMS manually as follows:

1. Open **Command Prompt**, navigate to `SystemCode/backend`, and run:

   ```bash
   uvicorn main:app --reload
   ```

2. Open **another Command Prompt**, navigate to `SystemCode/chatbot`, and run:

   ```bash
   streamlit run chatbot2.py
   ```

---

## Common Issues

* **Missing pip libraries or failed setup**:
  1. Uninstall Python/PostgreSQL completely and manually install the softwares.

  2. open command prompt to System Code and type these three commands followed by one another
   * 
   ```bash 
   pip install requirements.txt 
   ```
   * 
   ```bash 
   pip install requirements2.txt 
   ```
   * 
   ```bash 
   pip install frozendict==2.4.6 # need to change to the required version 
   ```

* **Incorrect database credentials or failure to connect to DB**:
  Ensure PostgreSQL was installed successfully and credentials match the default provided. If not please manually install
  once installed

## 🔧 Manual PostgreSQL Setup (if `db_setup.bat` fails)

If `db_setup.bat` does not work as intended, follow the steps below to manually set up the database environment for ITMS:

### ✅ **Step-by-step Instructions**

1. **Ensure PostgreSQL is installed**
   By default, it's located at:

   ```
   C:\Program Files\PostgreSQL\17\
   ```

2. **Open Command Prompt as Administrator**

3. **Navigate to PostgreSQL's `bin` directory**

   ```cmd
   cd "C:\Program Files\PostgreSQL\17\bin"
   ```

4. **Set environment variable for temporary password (initial password is assumed to be `postgres`)**

   ```cmd
   set PGPASSWORD=postgres
   ```

5. **Change the PostgreSQL password to `itmsdev123`**

   ```cmd
   psql -U postgres -c "ALTER USER postgres WITH PASSWORD 'itmsdev123';"
   ```

6. **Update the environment variable to the new password**

   ```cmd
   set PGPASSWORD=itmsdev123
   ```

7. **Create the database named `itmsdev`**

   ```cmd
   psql -U postgres -c "CREATE DATABASE itmsdev;"
   ```

8. **Import the database dump into the new database**
   Assuming you are still in the `bin` directory and the dump file is located at `SystemCode/sql_scripts/updated_export.dump`:

   ```cmd
   psql -U postgres -d itmsdev -f "full\path\to\SystemCode\sql_scripts\updated_export.dump"
   ```

   Replace `full\path\to\SystemCode` with your actual file location. For example:

   ```cmd
   psql -U postgres -d itmsdev -f "C:\Users\<username>\Documents\ITMS\SystemCode\sql_scripts\updated_export.dump"
   ```


---

## 📝 Note

* If you encounter errors related to authentication, make sure the password provided matches the actual one for your `postgres` user.
* You can also run `psql` interactively:

  ```cmd
  psql -U postgres -d itmsdev
  ```

  Then, manually inspect the schema or tables. Ensure password is changed to 'itmsdev123' for postgres user with privileges to access itmsdev database.



---

## Contact

For support or issues, please raise an [issue on GitHub](#) or contact the project adminsistator.




# **Incident Analysis Dashboard**

##**Overview**
The Incident Analysis Dashboard provides actionable insights into IT incident management, focusing on identifying hidden patterns, SLA compliance, customer satisfaction, and agent workload optimization. It integrates deep learning, sentiment analysis, and predictive analytics to proactively manage incidents and efficiently allocate support resources.

## Dashboard Components

The dashboard comprises five key visualizations:
1. Incident Topics Analysis
•	Purpose: Identifies and displays the most frequent incident topics.
•	Benefit: Enables targeted action on frequently occurring issues.
2. Temporal Patterns of Incidents
•	Purpose: Highlights time-based incident patterns through clustering (e.g., peak and off-peak periods).
•	Benefit: Assists in strategic scheduling and resource planning.
3. Agent Burnout Risk Analysis
•	Purpose: Evaluates support agent workloads to predict burnout risks.
•	Benefit: Facilitates proactive workload management to prevent burnout and maintain service quality.
4. SLA vs. Predicted vs. Actual Resolution Times
•	Purpose: Compares actual resolution times against predicted times and SLA targets.
•	Benefit: Ensures SLA adherence and highlights areas needing improvement.
 
5. Customer Satisfaction Analysis
•	Purpose: Analyzes customer feedback using sentiment analysis to gauge satisfaction levels.
•	Benefit: Provides insights into customer satisfaction, enabling proactive customer support improvements.
##Technologies Used
•	Python: Data analysis, preprocessing, and sentiment analysis
•	Streamlit: Interactive web dashboard
•	Plotly: Interactive visualizations
•	PyTorch: Deep learning models (dual-branch MLP)
•	Transformers (Hugging Face): Advanced sentiment analysis
•	Pandas, NumPy: Data manipulation and handling
## Setup Instructions
Prerequisites
Ensure Python 3.10+ is installed along with pip.
Installation
Clone the repository and install the required libraries:
git clone <your_repository_url>
cd incident-dashboard
pip install streamlit plotly pandas torch transformers sentence-transformers umap-learn scikit-learn bertopic
Running the Dashboard
Launch the dashboard with Streamlit:
streamlit run incident_dashboard.py
Open your browser at http://localhost:8501 to access the dashboard.
## Data Files
The dashboard requires these CSV data files in the project folder:
•	incident_topics.csv
•	temporal_clusters.csv
•	agent_burnout_predictions.csv
•	resolution_time_with_priority.csv
•	customer_satisfaction_analysis.csv
These files are generated by the provided incident analysis Python scripts.
## Usage and Interpretation
•	Regularly monitor Incident Topics Analysis to track recurring issues.
•	Use Temporal Patterns to allocate resources during peak incident periods.
•	Review Agent Burnout Analysis weekly to balance workloads.
•	Check SLA Compliance Visualization daily for SLA adherence and proactive management.
•	Analyze Customer Satisfaction regularly to improve customer service.

