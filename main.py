from fastapi import FastAPI
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from sqlalchemy import create_engine, text
import os

app = FastAPI()

# -----------------------
# 1. Key Vault se connection string lena
# -----------------------
KEY_VAULT_URL = os.getenv("KEY_VAULT_URL")
SECRET_NAME = "SqlConnectionString"

credential = DefaultAzureCredential()
secret_client = SecretClient(vault_url=KEY_VAULT_URL, credential=credential)
connection_string = secret_client.get_secret(SECRET_NAME).value

# -----------------------
# 2. SQLAlchemy Engine (Connection Pool)
# -----------------------
# Pool size aur timeout set kiya hai
engine = create_engine(
    f"mssql+pyodbc:///?odbc_connect={connection_string}",
    pool_size=5,           # ek time pe 5 open connections
    max_overflow=2,        # extra 2 connections agar demand zyada hai
    pool_timeout=30,       # 30 sec wait kare before error
    pool_recycle=1800      # 30 min me idle connection recycle
)

# -----------------------
# 3. Routes
# -----------------------
@app.get("/employees")
def read_employees():
    with engine.connect() as conn:
        result = conn.execute(text("SELECT Id, Name, Role, Salary FROM Employees"))
        rows = result.fetchall()
    return [{"Id": r[0], "Name": r[1], "Role": r[2], "Salary": float(r[3])} for r in rows]

@app.post("/employees")
def create_employee(name: str, role: str, salary: float):
    with engine.begin() as conn:  # begin() => auto-commit after success
        conn.execute(
            text("INSERT INTO Employees (Name, Role, Salary) VALUES (:name, :role, :salary)"),
            {"name": name, "role": role, "salary": salary}
        )
    return {"message": "Employee created successfully"}
