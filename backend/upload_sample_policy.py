import requests

url = "http://localhost:8000/policies/upload"
file_path = "sample_employee_handbook.pdf"

try:
    with open(file_path, "rb") as f:
        files = {"file": (file_path, f, "application/pdf")}
        response = requests.post(url, files=files)
        
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
except FileNotFoundError:
    print("Please generate the PDF first by running create_sample_pdf.py")
