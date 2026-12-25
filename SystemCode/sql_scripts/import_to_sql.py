import openpyxl
import requests
import json
import time
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('import_log.txt'), logging.StreamHandler()]  # in a file and on the screen
)

# API endpoint
API_URL = "http://127.0.0.1:8000/issue-resolutions"

def import_issue_resolutions(excel_file_path, sheet_name="Sheet1"):
    """Import issue resolutions from Excel file to PostgreSQL via API"""
    
    # Load the Excel workbook and select the active worksheet
    logging.info(f"Opening Excel file: {excel_file_path}")
    try:
        workbook = openpyxl.load_workbook(excel_file_path)
        worksheet = workbook[sheet_name]
        logging.info(f"Successfully opened worksheet: {sheet_name}")
    except Exception as e:
        logging.error(f"Error opening Excel file: {str(e)}")
        return
    
    # Get all rows from the worksheet
    rows = list(worksheet.rows)
    
    # Skip header row, process remaining rows
    success_count = 0
    error_count = 0
    
    for row in rows[1:]:  # Skip header row
        # Extract data from cells
        try:
            issue_category = row[0].value
            issue_sub_category = row[1].value
            possible_fix = row[2].value
            
            # Skip if any required field is empty
            if not issue_category or not issue_sub_category or not possible_fix:
                logging.warning(f"Skipping row with missing data: {row[0].coordinate}")
                continue
            
            # Prepare data for API request
            data = {
                "issue_category": issue_category,
                "issue_sub_category": issue_sub_category,
                "possible_fix": possible_fix
            }
            
            # Send POST request to API
            logging.info(f"Sending data: {json.dumps(data)}")
            response = requests.post(API_URL, json=data)
            
            # Check response
            if response.status_code == 200 or response.status_code == 201:
                logging.info(f"Successfully imported: {issue_category} - {issue_sub_category}")
                success_count += 1
            else:
                logging.error(f"Error importing data. Status code: {response.status_code}, Response: {response.text}")
                error_count += 1
            
            # Add a small delay to avoid overwhelming the API
            time.sleep(0.5)
            
        except Exception as e:
            logging.error(f"Error processing row: {str(e)}")
            error_count += 1
    
    logging.info(f"Import completed. Success: {success_count}, Errors: {error_count}")
    return success_count, error_count

if __name__ == "__main__":
    excel_file_path = "path/to/your/issue_resolutions.xlsx"
    sheet_name = "issue_resolution"  # Update this to match your sheet name
    
    import_issue_resolutions(excel_file_path, sheet_name)
