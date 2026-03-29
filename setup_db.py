import mysql.connector
from werkzeug.security import generate_password_hash
from config import Config
import os

def setup_database():
    print("Starting database setup...")
    print(f"Connecting to MySQL at {Config.MYSQL_HOST} with user '{Config.MYSQL_USER}'...")
    try:
        # Connect without database first
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD
        )
        cursor = conn.cursor()
        
        # Read and execute SQL file
        sql_file_path = os.path.join(os.path.dirname(__file__), 'database.sql')
        if not os.path.exists(sql_file_path):
            print(f"Error: Could not find schema file at {sql_file_path}")
            return
            
        with open(sql_file_path, 'r') as file:
            print("Executing schema queries...")
            # split by ; but avoid splitting inside string literals if possible.
            # for a simple schema, splitting by ; and stripping works:
            sql_statements = file.read().split(';')
            
            for statement in sql_statements:
                if statement.strip():
                    cursor.execute(statement)
                    
        conn.commit()
        print("Database schema created successfully!")
        
        # Switch to the created database
        cursor.execute(f"USE {Config.MYSQL_DB}")
        
        # Check if admin exists
        cursor.execute("SELECT * FROM users WHERE email = 'admin@cems.edu'")
        admin = cursor.fetchone()
        
        if not admin:
            print("Creating default admin account...")
            # Create default admin
            hashed_password = generate_password_hash('admin123')
            cursor.execute("""
                INSERT INTO users (name, email, password, role) 
                VALUES (%s, %s, %s, %s)
            """, ('System Admin', 'admin@cems.edu', hashed_password, 'admin'))
            conn.commit()
            print("Default admin created successfully.")
            print("--------------------------------------------------")
            print("Login: admin@cems.edu")
            print("Password: admin123")
            print("Role: Admin")
            print("--------------------------------------------------")
        else:
            print("System admin already exists.")
            
    except mysql.connector.Error as err:
        print(f"MySQL Error: {err}")
        print("Please check your credentials in config.py")
    finally:
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn.is_connected():
            conn.close()
        print("Setup completed.")

if __name__ == '__main__':
    setup_database()
