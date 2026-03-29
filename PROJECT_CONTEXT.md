# College Event Management System (CEMS) - Complete Project Documentation

This is the single master documentation file for the project. It contains the system overview, architecture, design guidelines, and the full database schema.

---

## 1. 🏗 System Overview
The **College Event Management System (CEMS)** is a specialized platform for handling inter-college and intra-college events. It has been transformed into a **Public Registration Model**, prioritizing high engagement by removing the need for student account creation.

### Core Architecture
- **Public-Facing (Students)**: Discover upcoming events on the home page. Registration is handled via an anonymous form that requires identity proof and transaction snapshots (only if a fee is required).
- **Management-Facing (Admins/Organizers)**: Secure dashboards for staff to create events, set fees, assign organizers, and verify participant proofs.
- **Tech Stack**:
  - **Backend**: Python 3.14 (Flask 3.0.2)
  - **Database**: MySQL 8.x (`cems_db`)
  - **Frontend**: Vanilla HTML/Tailwind CSS/JS (Premium Dark Blue Theme)
  - **Authentication**: Role-based session management (`admin` and `organizer`).

---

## 2. 📂 Project File Analysis

### Core Logic & Config
- **[app.py](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/app.py)**: The central application file handling routing, form logic, and secure file storage.
- **[config.py](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/config.py)**: Houses Global configuration (Host: `localhost`, User: `root`, DB: `cems_db`).
- **[utils/db.py](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/utils/db.py)**: Centralized MySQL connection utility using `mysql-connector-python`.

### Interface (Templates)
- **[base.html](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/templates/base.html)**: Master layout featuring the dark-blue theme and unified nav.
- **[index.html](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/templates/index.html)**: Landing page with the "Register for Events Now" CTA.
- **[login.html](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/templates/login.html)**: Portal for Staff Login and new Admin/Organizer signups.
- **[register_event.html](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/templates/register_event.html)**: The public registration form with dynamic file upload requirements based on the event fee.
- **[event_details.html](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/templates/event_details.html)**: Participant list view with proof verification links for staff.

### Assets & Storage
- **[static/uploads/](file:///c:/Users/GIRI%20G/Desktop/DBMS/college_event_management/static/uploads/)**: Subdirectories for `id_proofs` and `transaction_proofs`.

---

## 3. 📀 Database Schema (MySQL)

Full SQL script to recreate the system database from scratch.

### 3.1 Initial Setup
```sql
CREATE DATABASE IF NOT EXISTS cems_db;
USE cems_db;
```

### 3.2 Staff Authentication (Admin/Organizer)
```sql
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL,
    role ENUM('admin', 'organizer') NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS organizers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    department VARCHAR(100),
    designation VARCHAR(100),
    phone VARCHAR(20),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

### 3.3 Event Management
```sql
CREATE TABLE IF NOT EXISTS events (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_name VARCHAR(200) NOT NULL,
    category ENUM('Technical', 'Cultural', 'Sports', 'Workshop', 'Seminar') NOT NULL,
    description TEXT,
    event_date DATETIME NOT NULL,
    venue VARCHAR(200),
    fee DECIMAL(10,2) DEFAULT 0.00,
    max_participants INT,
    status ENUM('Upcoming', 'Ongoing', 'Completed', 'Cancelled') DEFAULT 'Upcoming',
    created_by INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES organizers(id) ON DELETE SET NULL
);
```

### 3.4 Public Registrations (Participant Tracking)
```sql
CREATE TABLE IF NOT EXISTS registrations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT NOT NULL,
    student_name VARCHAR(200) NOT NULL,
    email VARCHAR(100) NOT NULL,
    department VARCHAR(100) NOT NULL,
    college VARCHAR(200) NOT NULL,
    college_code VARCHAR(50) NOT NULL,
    id_proof_path VARCHAR(255) NOT NULL,
    transaction_proof_path VARCHAR(255) DEFAULT NULL,
    reg_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('Registered', 'Verified', 'Rejected', 'Cancelled') DEFAULT 'Registered',
    UNIQUE KEY unique_registration (email, event_id),
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE
);
```

### 3.5 Legacy & Audit Support
```sql
CREATE TABLE IF NOT EXISTS students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    enrollment_no VARCHAR(50) UNIQUE NOT NULL,
    department VARCHAR(255),
    year INT,
    phone VARCHAR(20),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS event_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    event_id INT,
    action_performed VARCHAR(255),
    performed_by INT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (performed_by) REFERENCES users(id) ON DELETE SET NULL
);
```

---

## 4. 🎨 Design & Theme
- **Theme Name**: CEMS Midnight Sky
- **Core Background**: `#0b1121`
- **Surface Panels**: `#0f172a`
- **Brand Highlights**: `#38bdf8` (Sea Blue)
- **Status Accents**: `#f8b28d` (Alert/Warning)

---

## 5. 🛡 Security & Best Practices
- **Password Security**: Uses `werkzeug.security` (PBKDF2 Hashing).
- **File Safety**: Uses `secure_filename()` to prevent directory traversal attacks.
- **Concurrency**: Unique constraints on registration prevent multiple entries for the same student-event pair.

---

**END OF DOCUMENTATION**
