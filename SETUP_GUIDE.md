# Installation and Setup Guide

## Prerequisites

- Python 3.7 or higher
- Google Cloud Project with Sheets API enabled
- Google OAuth credentials

---

## Installation Steps

### 1. Install Required Packages

```bash
pip install flask google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

Or install from requirements.txt:

```bash
pip install -r requirements.txt
```

### 2. Set Up Google Sheets API

#### a. Create Google Cloud Project
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable Google Sheets API

#### b. Create OAuth Credentials
1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "OAuth client ID"
3. Choose "Desktop app"
4. Download the JSON file
5. Rename it to `credentials.json`
6. Place it in the project root directory

#### c. First Run Authorization
When you run the server for the first time:
1. A browser window will open
2. Sign in with your Google account
3. Grant permissions to the app
4. The app will create `token.json` automatically

---

## Project Structure

```
check_emplyee/
├── server.py                 # Main Flask application
├── credentials.json          # Google OAuth credentials
├── token.json               # Auto-generated auth token
├── requirements.txt         # Python dependencies
├── test_api.py             # API testing script
├── README_UPDATES.md       # Feature documentation
├── SETUP_GUIDE.md          # This file
└── templates/
    ├── base.html           # Base template
    ├── attendance.html     # Attendance UI
    ├── inventory.html      # Inventory UI
    └── salary.html         # Salary UI
```

---

## Configuration

### Update Spreadsheet IDs

Edit `server.py` and update these lines with your spreadsheet IDs:

```python
SPREADSHEET_ID = 'YOUR_ATTENDANCE_SPREADSHEET_ID'
INVENTORY_SHEET_ID = 'YOUR_INVENTORY_SPREADSHEET_ID'
```

**How to find Spreadsheet ID:**
The ID is in the spreadsheet URL:
```
https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
```

### Customize Overtime Rate

In `server.py`, find the `calculate_salary()` function and modify:

```python
overtime_rate_per_hour = 100  # Change this value as needed
```

---

## Running the Application

### Start the Server

```bash
python server.py
```

The server will:
- Start on `http://127.0.0.1:5000`
- Automatically open your browser
- Display the attendance page

### Access Different Pages

- **Attendance:** `http://127.0.0.1:5000/attendance`
- **Inventory:** `http://127.0.0.1:5000/inventory`
- **Salary:** `http://127.0.0.1:5000/salary`

---

## Testing

### Run API Tests

```bash
python test_api.py
```

This will test all endpoints and display results.

### Manual Testing with cURL

#### Test Attendance
```bash
curl -X POST http://127.0.0.1:5000/update \
  -H "Content-Type: application/json" \
  -d '{"empid":"EMP001","date":"2025-12-29","present":1,"ot":2}'
```

#### Test Inventory Sale
```bash
curl -X POST http://127.0.0.1:5000/update-sale \
  -H "Content-Type: application/json" \
  -d '{"item":"ITEM001","date":"2025-12-29","qty":10}'
```

#### Test Inventory Manufacture
```bash
curl -X POST http://127.0.0.1:5000/update-manufacture \
  -H "Content-Type: application/json" \
  -d '{"item":"ITEM001","date":"2025-12-29","qty":50}'
```

#### Test Salary Calculation
```bash
curl -X POST http://127.0.0.1:5000/calculate-salary \
  -H "Content-Type: application/json" \
  -d '{"empid":"EMP001","month_year":"2025-12"}'
```

---

## Spreadsheet Setup

### Attendance Spreadsheet Structure

The system will automatically create monthly sheets with this structure:

**Sheet Name:** `dec-25` (format: `month-year`)

```
| Employee id | Employee name | Salary | 12/01/2025      | 12/02/2025      | ...
|             |               |        | Present | OT    | Present | OT    | ...
| EMP001      | John Doe      | 50000  | 1       | 2.5   | 0       | 0     | ...
```

**Manual Setup (Optional):**
If you want to manually create the first sheet:
1. Create a sheet named with current month (e.g., "dec-25")
2. Add headers as shown above
3. Add employee data in rows starting from row 3

### Inventory Spreadsheet Structure

**Sheet Name:** `dec-25` (format: `month-year`)

```
| Item Code | Item Name    | Pricing | Total Stock | 12/01/2025        | 12/02/2025        | ...
|           |              |         |             | Sale | Manufacture | Sale | Manufacture | ...
| ITEM001   | Product A    | 100     | 50          | 10   | 0           | 5    | 20          | ...
```

**Manual Setup (Optional):**
1. Create headers as shown above
2. Add item data starting from row 3

---

## Troubleshooting

### Issue: "Import errors" for flask or google packages

**Solution:**
```bash
pip install flask google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### Issue: "credentials.json not found"

**Solution:**
1. Download OAuth credentials from Google Cloud Console
2. Rename to `credentials.json`
3. Place in project root directory

### Issue: "Sheet not found" error

**Solution:**
- The system will automatically create sheets
- Make sure the spreadsheet ID is correct
- Ensure you have edit permissions on the spreadsheet

### Issue: "Employee/Item not found"

**Solution:**
- Make sure employee/item data exists in at least one sheet
- Employee ID/Item Code must match exactly (case-sensitive)
- Check that previous month's sheet has the data

### Issue: Browser doesn't open automatically

**Solution:**
Manually open: `http://127.0.0.1:5000`

---

## Security Notes

⚠️ **Important:**
- Never commit `credentials.json` or `token.json` to version control
- Add them to `.gitignore`:
  ```
  credentials.json
  token.json
  ```
- Keep your OAuth credentials secure
- Regularly review Google account permissions

---

## Advanced Configuration

### Change Server Port

Edit `server.py`:
```python
if __name__ == '__main__':
    Timer(1, lambda: webbrowser.open("http://127.0.0.1:5001/")).start()
    app.run(host='127.0.0.1', port=5001, debug=True)  # Change port here
```

### Disable Auto Browser Open

Edit `server.py`:
```python
if __name__ == '__main__':
    # Comment out or remove this line:
    # Timer(1, lambda: webbrowser.open("http://127.0.0.1:5000/")).start()
    app.run(host='127.0.0.1', port=5000, debug=True)
```

### Enable/Disable Debug Mode

Edit `server.py`:
```python
app.run(host='127.0.0.1', port=5000, debug=False)  # Set to False for production
```

---

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review `README_UPDATES.md` for feature details
3. Check server logs for error messages
4. Verify Google Sheets API permissions

---

## Next Steps

After successful setup:
1. ✅ Test each endpoint using `test_api.py`
2. ✅ Verify sheet auto-creation works
3. ✅ Test the web interface
4. ✅ Customize overtime rates if needed
5. ✅ Add your employee and item data
6. ✅ Start using the system!
