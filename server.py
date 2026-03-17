from flask import Flask, request, render_template, jsonify, redirect
import os
from datetime import datetime
from calendar import monthrange
from threading import Timer
import webbrowser
import calendar

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

app = Flask(__name__)

# ---------------- CONFIG ----------------
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']
SPREADSHEET_ID = '1NKC-FpwP-XiKFhWnah2qexTFgQnDhRio6yAUlnjFsok'
INVENTORY_SHEET_ID = '1gMKuruljW_UIYaoW8Wox2meK2GJ5KxHJ6_biqAX-GbI'

TOKEN_FILE = 'token.json'
CREDENTIALS_FILE = 'credentials.json'

# ---------------- GOOGLE AUTH ----------------
def get_credentials():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_FILE, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
    return creds

service = build('sheets', 'v4', credentials=get_credentials())
sheet = service.spreadsheets()

# ---------------- HELPERS ----------------
def get_sheet_name_from_date(date_obj):
    return date_obj.strftime("%b-%y").lower()

def col_letter(n):
    s = ""
    while n >= 0:
        s = chr(n % 26 + 65) + s
        n = n // 26 - 1
    return s

def safe_int(val):
    try:
        return int(val)
    except:
        return 0

def safe_float(val):
    try:
        return float(val)
    except:
        return 0.0

# ---------------- ATTENDANCE SHEET HELPERS ----------------

def sheet_exists(sheet_name, spreadsheet_id=SPREADSHEET_ID):
    """Check if a sheet exists in the spreadsheet"""
    try:
        sheets = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute().get('sheets', [])
        sheet_titles = [s['properties']['title'] for s in sheets]
        return sheet_name in sheet_titles
    except Exception as e:
        print(f"Error checking sheet existence: {e}")
        return False

def get_all_sheets(spreadsheet_id=SPREADSHEET_ID):
    """Get all sheet names from the spreadsheet"""
    try:
        sheets = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute().get('sheets', [])
        return [s['properties']['title'] for s in sheets]
    except Exception as e:
        print(f"Error getting all sheets: {e}")
        return []

def parse_sheet_name_to_date(sheet_name):
    """Convert sheet name to date object (e.g., 'dec-25' -> datetime)"""
    try:
        parts = sheet_name.split("-")
        if len(parts) != 2:
            return None
        month_str, year_str = parts
        month_num = datetime.strptime(month_str[:3], "%b").month
        year_num = int("20" + year_str)
        return datetime(year_num, month_num, 1)
    except:
        return None

def find_previous_sheet(target_date, spreadsheet_id=SPREADSHEET_ID):
    """Find the most recent sheet before the target date"""
    all_sheets = get_all_sheets(spreadsheet_id)
    
    sheet_dates = []
    for sheet_name in all_sheets:
        sheet_date = parse_sheet_name_to_date(sheet_name)
        if sheet_date and sheet_date < target_date:
            sheet_dates.append((sheet_date, sheet_name))
    
    if not sheet_dates:
        return None
    
    sheet_dates.sort(reverse=True)
    return sheet_dates[0][1]

def get_sheet_id(sheet_name, spreadsheet_id=SPREADSHEET_ID):
    """Get the sheet ID by sheet name"""
    try:
        sheets = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute().get('sheets', [])
        for s in sheets:
            if s['properties']['title'] == sheet_name:
                return s['properties']['sheetId']
        return None
    except Exception as e:
        print(f"Error getting sheet ID: {e}")
        return None

def create_attendance_sheet_header(sheet_name, date_obj):
    """Create header rows with all dates of the month for attendance sheet"""
    month = date_obj.month
    year = date_obj.year
    num_days = calendar.monthrange(year, month)[1]
    
    # Row 1: Static headers + Date headers (will be merged)
    row1 = ["Employee id", "Employee name", "Salary"]
    
    # Row 2: Empty cells for first 3 columns
    row2 = ["", "", ""]
    
    for day in range(1, num_days + 1):
        dt = datetime(year, month, day)
        date_header = dt.strftime("%m/%d/%Y")
        
        # Add date header in row1 (spans 2 columns)
        row1.append(date_header)
        row1.append("")  # Empty cell for merge
        
        # Add Present and Overtime subheaders in row2
        row2.append("Present")
        row2.append("Overtime")
    
    # Update header rows
    try:
        sheet.values().update(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{sheet_name}!A1",
            valueInputOption="RAW",
            body={"values": [row1, row2]}
        ).execute()
        
        # Merge date header cells
        requests = []
        col_index = 3  # Start after first 3 columns
        
        for day in range(1, num_days + 1):
            requests.append({
                'mergeCells': {
                    'range': {
                        'sheetId': get_sheet_id(sheet_name, SPREADSHEET_ID),
                        'startRowIndex': 0,
                        'endRowIndex': 1,
                        'startColumnIndex': col_index,
                        'endColumnIndex': col_index + 2
                    },
                    'mergeType': 'MERGE_ALL'
                }
            })
            col_index += 2
        
        if requests:
            service.spreadsheets().batchUpdate(
                spreadsheetId=SPREADSHEET_ID,
                body={'requests': requests}
            ).execute()
    except Exception as e:
        print(f"Error creating attendance sheet header: {e}")
        raise

def create_attendance_sheet(sheet_name, date_obj):
    """Create a new attendance sheet and copy employee data from previous sheet"""
    try:
        # Create the new sheet
        requests = [{
            'addSheet': {
                'properties': {
                    'title': sheet_name
                }
            }
        }]
        
        service.spreadsheets().batchUpdate(
            spreadsheetId=SPREADSHEET_ID,
            body={'requests': requests}
        ).execute()
        
        print(f"Created new attendance sheet: {sheet_name}")
        
        # Find previous sheet to copy employee data
        previous_sheet = find_previous_sheet(date_obj, SPREADSHEET_ID)
        
        if previous_sheet:
            print(f"Found previous sheet: {previous_sheet}")
            
            # Get all data from first 3 columns of previous sheet
            copy_range = f"{previous_sheet}!A1:C1000"
            copy_result = sheet.values().get(
                spreadsheetId=SPREADSHEET_ID,
                range=copy_range
            ).execute()
            
            all_data = copy_result.get("values", [])
            
            if len(all_data) > 2:
                # Extract employee data (skip first 2 header rows)
                employee_data = all_data[2:]
                
                print(f"Found {len(employee_data)} employee records from {previous_sheet}")
                
                # Filter out empty rows
                employee_data = [row for row in employee_data if row and any(cell.strip() for cell in row if cell)]
                
                # Ensure each row has exactly 3 columns
                formatted_data = []
                for row in employee_data:
                    formatted_row = [str(row[i]) if i < len(row) else "" for i in range(3)]
                    formatted_data.append(formatted_row)
                
                print(f"Formatted {len(formatted_data)} employee records")
                
                # Create headers first
                create_attendance_sheet_header(sheet_name, date_obj)
                
                # Paste employee data starting from row 3
                if formatted_data:
                    paste_range = f"{sheet_name}!A3:C{2 + len(formatted_data)}"
                    sheet.values().update(
                        spreadsheetId=SPREADSHEET_ID,
                        range=paste_range,
                        valueInputOption="RAW",
                        body={"values": formatted_data}
                    ).execute()
                    
                    print(f"Successfully copied {len(formatted_data)} employee records to {sheet_name}")
            else:
                print(f"No employee data found in {previous_sheet}")
                create_attendance_sheet_header(sheet_name, date_obj)
        else:
            print("No previous sheet found to copy from")
            create_attendance_sheet_header(sheet_name, date_obj)
            
    except Exception as e:
        print(f"Error creating new attendance sheet: {e}")
        import traceback
        traceback.print_exc()
        raise

# ---------------- INVENTORY SHEET CREATION ----------------

def create_inventory_sheet_header(sheet_name, date_obj):
    """Create header row with date columns for inventory sheet"""
    month = date_obj.month
    year = date_obj.year
    num_days = calendar.monthrange(year, month)[1]
    
    # Header row: Static columns + Date columns
    header = ["Item Code", "Item Name", "Pricing", "Total Stock"]
    
    for day in range(1, num_days + 1):
        dt = datetime(year, month, day)
        date_str = dt.strftime("%m/%d/%Y")
        header.append(date_str)  # Sale column
        header.append("")        # Manufacture column (empty)
    
    # Subheader row for Sale/Manufacture labels
    subheader = ["", "", "", ""]
    for day in range(1, num_days + 1):
        subheader.append("Sale")
        subheader.append("Manufacture")
    
    return [header, subheader]

def get_or_create_inventory_sheet(sheet_name, date_obj=None):
    """Create month sheet if missing: copy item data, add new date columns"""
    if date_obj is None:
        date_obj = datetime.today()
    
    spreadsheet = sheet.get(spreadsheetId=INVENTORY_SHEET_ID).execute()
    sheets_list = spreadsheet.get('sheets', [])
    existing_sheets = [s['properties']['title'] for s in sheets_list]

    if sheet_name in existing_sheets:
        return

    print(f"Creating new inventory sheet: {sheet_name}")

    # Find previous sheet to copy item data
    previous_sheet = find_previous_sheet(date_obj, INVENTORY_SHEET_ID)
    
    # Create new sheet
    requests = [{
        'addSheet': {
            'properties': {
                'title': sheet_name
            }
        }
    }]
    
    service.spreadsheets().batchUpdate(
        spreadsheetId=INVENTORY_SHEET_ID,
        body={'requests': requests}
    ).execute()
    
    # Create headers
    headers = create_inventory_sheet_header(sheet_name, date_obj)
    
    # Get item data from previous sheet if exists
    item_data = []
    if previous_sheet:
        print(f"Copying item data from previous sheet: {previous_sheet}")
        try:
            prev_values = sheet.values().get(
                spreadsheetId=INVENTORY_SHEET_ID,
                range=f"{previous_sheet}!A1:D1000"
            ).execute().get('values', [])
            
            if len(prev_values) > 2:
                # Skip headers (first 2 rows) and copy item data
                item_data = [row[:4] if len(row) >= 4 else row + [""] * (4 - len(row)) for row in prev_values[2:] if row and any(cell.strip() if isinstance(cell, str) else cell for cell in row)]
        except Exception as e:
            print(f"Error copying from previous sheet: {e}")
    
    # Combine headers and item data
    all_data = headers + item_data
    
    # Update sheet
    sheet.values().update(
        spreadsheetId=INVENTORY_SHEET_ID,
        range=f"{sheet_name}!A1",
        valueInputOption="RAW",
        body={"values": all_data}
    ).execute()
    
    print(f"Successfully created inventory sheet {sheet_name} with {len(item_data)} items")

# ---------------- ROUTES ----------------
@app.route('/')
def index():
    return redirect("/attendance")

@app.route('/attendance')
def attendance_page():
    return render_template("attendance.html")

@app.route('/inventory')
def inventory_page():
    return render_template("inventory.html")

@app.route('/salary')
def salary_page():
    return render_template("salary.html")

# ---------------- ATTENDANCE ----------------

@app.route('/update', methods=['POST'])
def update_attendance():
    data = request.json
    empid = data.get('empid','').strip()
    present = data.get('present','')
    ot = data.get('ot','')
    raw_date = data.get('date','')

    try:
        date_obj = datetime.strptime(raw_date, "%Y-%m-%d")
    except:
        return jsonify({"status": "error", "message": "Invalid date format"}), 400
    
    sheet_name = get_sheet_name_from_date(date_obj)
    
    # Check if sheet exists, create if not
    if not sheet_exists(sheet_name, SPREADSHEET_ID):
        try:
            print(f"Attendance sheet {sheet_name} does not exist. Creating...")
            create_attendance_sheet(sheet_name, date_obj)
        except Exception as e:
            return jsonify({"status": "error", "message": f"Failed to create sheet: {str(e)}"}), 500

    date_str = date_obj.strftime("%m/%d/%Y")

    try:
        # Get header rows
        headers = sheet.values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{sheet_name}!1:2"
        ).execute().get("values", [])

        if len(headers) < 2:
            return jsonify({"status": "error", "message": "Headers not found"}), 400

        row1 = headers[0]
        row2 = headers[1] if len(headers) > 1 else []

        # Find column for this date
        date_col_index = None
        for i, cell in enumerate(row1):
            if cell == date_str:
                date_col_index = i
                break
        
        if date_col_index is None:
            return jsonify({"status": "error", "message": f"Date {date_str} not found"}), 400

        # Find Present and Overtime columns
        present_col = date_col_index if date_col_index < len(row2) and row2[date_col_index] == "Present" else None
        overtime_col = date_col_index + 1 if date_col_index + 1 < len(row2) and row2[date_col_index + 1] == "Overtime" else None

        # Find employee row
        rows = sheet.values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{sheet_name}!A:A"
        ).execute().get("values", [])

        row_index = None
        for i, r in enumerate(rows):
            if i >= 2 and r and str(r[0]).strip() == str(empid).strip():
                row_index = i + 1
                break

        if not row_index:
            return jsonify({"status": "error", "message": f"Employee ID {empid} not found"}), 400

        # Update cells
        updates = []
        if present_col is not None and present != "":
            updates.append({
                "range": f"{sheet_name}!{col_letter(present_col)}{row_index}",
                "values": [[present]]
            })
        
        if overtime_col is not None and ot != "":
            updates.append({
                "range": f"{sheet_name}!{col_letter(overtime_col)}{row_index}",
                "values": [[ot]]
            })

        if updates:
            sheet.values().batchUpdate(
                spreadsheetId=SPREADSHEET_ID,
                body={"valueInputOption":"RAW","data":updates}
            ).execute()

        return jsonify({"status":"success", "message":"Attendance updated"})

    except Exception as e:
        print(f"Error updating attendance: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------- SALARY CALCULATION ----------------

@app.route('/calculate-salary', methods=['POST'])
def calculate_salary():
    """Calculate salary for an employee based on attendance data"""
    data = request.json
    empid = data.get('empid', '').strip()
    month_year = data.get('month_year', '')  # Format: "YYYY-MM"
    
    if not empid or not month_year:
        return jsonify({"status": "error", "message": "Employee ID and month required"}), 400
    
    try:
        # Parse month_year
        date_obj = datetime.strptime(month_year + "-01", "%Y-%m-%d")
        sheet_name = get_sheet_name_from_date(date_obj)
        
        if not sheet_exists(sheet_name, SPREADSHEET_ID):
            return jsonify({"status": "error", "message": f"Sheet {sheet_name} not found"}), 404
        
        # Get all data from the sheet
        result = sheet.values().get(
            spreadsheetId=SPREADSHEET_ID,
            range=f"{sheet_name}!A:ZZ"
        ).execute()
        
        values = result.get("values", [])
        if len(values) < 3:
            return jsonify({"status": "error", "message": "No data found in sheet"}), 404
        
        # Find employee row
        employee_row = None
        employee_row_index = None
        for i, row in enumerate(values[2:], start=3):  # Start from row 3 (after headers)
            if row and str(row[0]).strip() == str(empid).strip():
                employee_row = row
                employee_row_index = i
                break
        
        if not employee_row:
            return jsonify({"status": "error", "message": f"Employee ID {empid} not found"}), 404
        
        # Get employee details
        employee_name = employee_row[1] if len(employee_row) > 1 else "Unknown"
        base_salary = safe_float(employee_row[2]) if len(employee_row) > 2 else 0.0
        

        # Count present days and overtime hours
        present_count = 0
        total_overtime = 0.0
        
        header_row_1 = values[0]
        header_row_2 = values[1]
        
        print(f"DEBUG: Processing salary for employee {empid}")
        print(f"DEBUG: Employee row length: {len(employee_row)}")
        print(f"DEBUG: Header row 1 length: {len(header_row_1)}, Header row 2 length: {len(header_row_2)}")

        # Iterate through columns starting from index 3 (after Employee id, Name, Salary)
        col = 3
        while col < len(header_row_1):
            # row2 should have "Present" at col and "Overtime" at col+1
            present_label = header_row_2[col] if col < len(header_row_2) else ""
            if str(present_label).strip().lower() == "present":
                # Check Present cell for employee
                emp_present_val = ""
                if col < len(employee_row):
                    emp_present_val = str(employee_row[col]).strip().lower()
                
                date_header = header_row_1[col] if col < len(header_row_1) else ""
                print(f"DEBUG: Date {date_header} - Present column (index {col}): raw='{employee_row[col] if col < len(employee_row) else 'N/A'}' -> '{emp_present_val}'")

                if emp_present_val == "present":
                    present_count += 1

                # Check overtime at col+1
                ot_val = ""
                if (col + 1) < len(employee_row):
                    ot_val = str(employee_row[col + 1]).strip()
                
                print(f"DEBUG: Date {date_header} - Overtime column (index {col + 1}): raw='{employee_row[col + 1] if (col + 1) < len(employee_row) else 'N/A'}'")

                if ot_val:
                    # try to parse number, allow commas, spaces
                    try:
                        ot_val_clean = ot_val.replace(",", "").strip()
                        ot_float = float(ot_val_clean)
                        total_overtime += ot_float
                        print(f"DEBUG: Parsed overtime: '{ot_val}' -> cleaned='{ot_val_clean}' -> {ot_float}")
                    except:
                        # ignore unparsable values
                        print(f"DEBUG: Failed to parse overtime value: '{ot_val}'")

                col += 2  # move to next date (present+ot pair)
            else:
                # If not a present header here, advance by 1 to keep sync
                col += 1
        
        print(f"DEBUG: Total present_count: {present_count}, Total total_overtime: {total_overtime}")
        
        # Calculate total salary
        # Assuming: base salary is monthly, overtime is paid extra
        # overtime_rate_per_hour = base_salary/monthrange(date_obj.year, date_obj.month)[1]  # You can make this configurable
        daily_salary = base_salary / monthrange(date_obj.year, date_obj.month)[1]
        overtime_rate_per_hour = daily_salary / 8  # Assuming 8 working hours per day
        overtime_pay = total_overtime * overtime_rate_per_hour
        total_salary = (daily_salary * present_count)+  overtime_pay
        
        return jsonify({
            "status": "success",
            "employee_id": empid,
            "employee_name": employee_name,
            "base_salary": base_salary,
            "present_days": present_count,
            "overtime_hours": total_overtime,
            "overtime_pay": overtime_pay,
            "total_salary": total_salary,
            "month": sheet_name
        })
        
    except Exception as e:
        print(f"Error calculating salary: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------- INVENTORY : SALE ----------------

@app.route('/update-sale', methods=['POST'])
def update_sale():
    data = request.json
    item = data.get('item')
    date = data.get('date')
    sale = safe_int(data.get('qty'))

    if not item or not date:
        return jsonify({"status": "error", "message": "Invalid input"}), 400

    dt = datetime.strptime(date, "%Y-%m-%d")
    sheet_name = get_sheet_name_from_date(dt)
    date_str = dt.strftime("%m/%d/%Y")

    # Ensure sheet exists
    if not sheet_exists(sheet_name, INVENTORY_SHEET_ID):
        try:
            get_or_create_inventory_sheet(sheet_name, dt)
        except Exception as e:
            return jsonify({"status": "error", "message": f"Failed to create sheet: {str(e)}"}), 500

    try:
        values = sheet.values().get(
            spreadsheetId=INVENTORY_SHEET_ID, 
            range=f"{sheet_name}!A1:ZZ"
        ).execute().get('values', [])
        
        if len(values) < 2:
            return jsonify({"status": "error", "message": "Sheet is empty"}), 400
        
        header = values[0]
        subheader = values[1] if len(values) > 1 else []

        # Find SALE column for this date
        sale_col = None
        for i in range(4, len(header)):
            if header[i] == date_str and i < len(subheader) and subheader[i] == "Sale":
                sale_col = i
                break
        
        if sale_col is None:
            return jsonify({"status": "error", "message": f"Date {date_str} not found"}), 404

        # Find item row
        row_index = None
        current_stock = 0
        employee_row = None
        item_name = ""
        for i, r in enumerate(values[2:], start=3):
            if r and str(r[0]).strip() == str(item).strip():
                row_index = i
                item_name = r[1] if len(r) > 1 else "Unknown"
                current_stock = safe_int(r[3]) if len(r) > 3 else 0
                employee_row = r
                break

        if row_index is None:
            return jsonify({"status": "error", "message": "Item not found"}), 404

        # Get existing sale value and ADD new sale to it
        existing_sale = 0
        if sale_col < len(employee_row):
            existing_sale = safe_int(employee_row[sale_col])
        
        new_sale_value = existing_sale + sale

        # Update SALE (add to existing value)
        sheet.values().update(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!{col_letter(sale_col)}{row_index}",
            valueInputOption="RAW",
            body={"values":[[new_sale_value]]}
        ).execute()

        # Update TOTAL STOCK (D) - subtract sale
        new_stock = current_stock - sale
        sheet.values().update(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!D{row_index}",
            valueInputOption="RAW",
            body={"values":[[new_stock]]}
        ).execute()

        return jsonify({
            "status":"success",
            "type":"sale",
            "item":item,
            "item_name": item_name,
            "quantity": sale,
            "previous_stock": current_stock,
            "new_stock":new_stock
        })
    
    except Exception as e:
        print(f"Error updating sale: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------- INVENTORY : MANUFACTURE ----------------

@app.route('/update-manufacture', methods=['POST'])
def update_manufacture():
    data = request.json
    item = data.get('item')
    date = data.get('date')
    manufacture = safe_int(data.get('qty'))

    if not item or not date:
        return jsonify({"status": "error", "message": "Invalid input"}), 400

    dt = datetime.strptime(date, "%Y-%m-%d")
    sheet_name = get_sheet_name_from_date(dt)
    date_str = dt.strftime("%m/%d/%Y")

    # Ensure sheet exists
    if not sheet_exists(sheet_name, INVENTORY_SHEET_ID):
        try:
            get_or_create_inventory_sheet(sheet_name, dt)
        except Exception as e:
            return jsonify({"status": "error", "message": f"Failed to create sheet: {str(e)}"}), 500

    try:
        values = sheet.values().get(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!A1:ZZ"
        ).execute().get('values', [])
        
        if len(values) < 2:
            return jsonify({"status": "error", "message": "Sheet is empty"}), 400
        
        header = values[0]
        subheader = values[1] if len(values) > 1 else []

        # Find MANUFACTURE column for this date
        manu_col = None
        for i in range(4, len(header)):
            if header[i] == date_str and i + 1 < len(subheader) and subheader[i + 1] == "Manufacture":
                manu_col = i + 1
                break
        
        if manu_col is None:
            return jsonify({"status": "error", "message": f"Date {date_str} not found"}), 404

        # Find item row
        row_index = None
        current_stock = 0
        employee_row = None
        item_name = ""
        for i, r in enumerate(values[2:], start=3):
            if r and str(r[0]).strip() == str(item).strip():
                row_index = i
                item_name = r[1] if len(r) > 1 else "Unknown"
                current_stock = safe_int(r[3]) if len(r) > 3 else 0
                employee_row = r
                break

        if row_index is None:
            return jsonify({"status": "error", "message": "Item not found"}), 404

        # Get existing manufacture value and ADD new manufacture to it
        existing_manufacture = 0
        if manu_col < len(employee_row):
            existing_manufacture = safe_int(employee_row[manu_col])
        
        new_manufacture_value = existing_manufacture + manufacture

        # Update MANUFACTURE (add to existing value)
        sheet.values().update(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!{col_letter(manu_col)}{row_index}",
            valueInputOption="RAW",
            body={"values":[[new_manufacture_value]]}
        ).execute()

        # Update TOTAL STOCK (D) - add manufacture
        new_stock = current_stock + manufacture
        sheet.values().update(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!D{row_index}",
            valueInputOption="RAW",
            body={"values":[[new_stock]]}
        ).execute()

        return jsonify({
            "status":"success",
            "type":"manufacture",
            "item":item,
            "item_name": item_name,
            "quantity": manufacture,
            "previous_stock": current_stock,
            "new_stock":new_stock
        })
    
    except Exception as e:
        print(f"Error updating manufacture: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------- INVENTORY : FETCH STOCK ----------------

@app.route('/fetch-stock', methods=['POST'])
def fetch_stock():
    """Fetch current stock for an item from a specific month sheet"""
    data = request.json
    item = data.get('item')
    month_year = data.get('month_year')  # Format: "YYYY-MM"

    if not item or not month_year:
        return jsonify({"status": "error", "message": "Item code and month required"}), 400

    try:
        # Parse month_year to get sheet name
        date_obj = datetime.strptime(month_year + "-01", "%Y-%m-%d")
        sheet_name = get_sheet_name_from_date(date_obj)

        # Check if sheet exists
        if not sheet_exists(sheet_name, INVENTORY_SHEET_ID):
            return jsonify({"status": "error", "message": f"Sheet {sheet_name} not found"}), 404

        # Get data from the sheet
        values = sheet.values().get(
            spreadsheetId=INVENTORY_SHEET_ID,
            range=f"{sheet_name}!A1:D1000"
        ).execute().get('values', [])

        if len(values) < 3:
            return jsonify({"status": "error", "message": "No data in inventory sheet"}), 404

        # Find item row
        item_found = False
        current_stock = 0
        item_name = ""

        for i, row in enumerate(values[2:], start=3):
            if row and str(row[0]).strip() == str(item).strip():
                item_found = True
                item_name = row[1] if len(row) > 1 else "Unknown"
                current_stock = safe_int(row[3]) if len(row) > 3 else 0
                break

        if not item_found:
            return jsonify({"status": "error", "message": f"Item code {item} not found"}), 404

        return jsonify({
            "status": "success",
            "item": item,
            "item_name": item_name,
            "stock": current_stock,
            "sheet": sheet_name
        })

    except Exception as e:
        print(f"Error fetching stock: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

# ---------------- RUN ----------------
if __name__ == '__main__':
    Timer(1, lambda: webbrowser.open("http://127.0.0.1:5000/")).start()
    app.run(host='127.0.0.1', port=5000, debug=True)
