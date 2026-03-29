import mysql.connector

def migrate():
    conn = mysql.connector.connect(
        host='gateway01.ap-southeast-1.prod.aws.tidbcloud.com',
        user='ewuvp7nqXF9iqA5.root',
        password='CTjMm7wYm7IZs1Hz',
        database='cems_db'
    )
    cursor = conn.cursor()

    commands = [
        "ALTER TABLE events ADD COLUMN fee DECIMAL(10,2) DEFAULT 0.00 AFTER venue",
        "ALTER TABLE registrations DROP FOREIGN KEY registrations_ibfk_1",
        "ALTER TABLE registrations MODIFY student_id INT NULL",
        "ALTER TABLE registrations ADD COLUMN student_name VARCHAR(200) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD COLUMN department VARCHAR(100) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD COLUMN college VARCHAR(200) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD COLUMN college_code VARCHAR(50) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD COLUMN id_proof_path VARCHAR(255) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD COLUMN transaction_proof_path VARCHAR(255) DEFAULT NULL",
        "ALTER TABLE registrations DROP INDEX unique_registration",
        "ALTER TABLE registrations ADD COLUMN email VARCHAR(100) NOT NULL DEFAULT ''",
        "ALTER TABLE registrations ADD UNIQUE KEY unique_registration (email, event_id)"
    ]

    for cmd in commands:
        try:
            cursor.execute(cmd)
            print(f"Success: {cmd}")
        except Exception as e:
            print(f"Error executing {cmd}: {e}")

    conn.commit()
    cursor.close()
    conn.close()

if __name__ == '__main__':
    migrate()
