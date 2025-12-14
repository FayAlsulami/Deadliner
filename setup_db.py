import mysql.connector
from db_config import DB_CONFIG

def create_database():
    try:
        # Connect to MySQL Server (without database selected)
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )
        cursor = conn.cursor()
        
        # Create Database
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        print(f"Database '{DB_CONFIG['database']}' check/creation successful.")
        
        conn.close()
    except mysql.connector.Error as err:
        print(f"Error creating database: {err}")
        print("Please check your MySQL connection settings in db_config.py")
        exit(1)

def create_tables_and_seed():
    try:
        # Connect to the specific database
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        # 1. Users Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password VARCHAR(100) NOT NULL,
                role ENUM('Student', 'Instructor') NOT NULL
            )
        """)

        # 2. Courses Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS courses (
                course_id INT AUTO_INCREMENT PRIMARY KEY,
                course_name VARCHAR(100) NOT NULL,
                instructor_id INT,
                FOREIGN KEY (instructor_id) REFERENCES users(user_id) ON DELETE SET NULL
            )
        """)

        # 3. Deadlines Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS deadlines (
                deadline_id INT AUTO_INCREMENT PRIMARY KEY,
                course_id INT,
                title VARCHAR(150) NOT NULL,
                description TEXT,
                type VARCHAR(50),
                due_date DATETIME,
                FOREIGN KEY (course_id) REFERENCES courses(course_id) ON DELETE CASCADE
            )
        """)

        # 4. Reminders Table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                reminder_id INT AUTO_INCREMENT PRIMARY KEY,
                student_id INT,
                title VARCHAR(150) NOT NULL,
                description TEXT,
                date DATETIME,
                FOREIGN KEY (student_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        """)
        
        print("Tables created successfully.")

        # Seed Data - Check if users exist first to avoid duplicates
        cursor.execute("SELECT * FROM users WHERE email = 'instructor@uni.edu'")
        if not cursor.fetchone():
            # Instructor
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                           ('Dr. Sarah Johnson', 'instructor@uni.edu', 'Password123!', 'Instructor'))
            instructor_id = cursor.lastrowid
            
            # Course
            cursor.execute("INSERT INTO courses (course_name, instructor_id) VALUES (%s, %s)",
                           ('CS101 - Intro to Programming', instructor_id))
            course_id = cursor.lastrowid
            
            # Deadline
            cursor.execute("""
                INSERT INTO deadlines (course_id, title, description, type, due_date) 
                VALUES (%s, %s, %s, %s, '2025-12-15 14:00:00')
            """, (course_id, 'Assignment 1', 'Submit your Python calculator', 'Assignment'))
            
            print("Seeded Instructor data.")

        cursor.execute("SELECT * FROM users WHERE email = 'student@uni.edu'")
        if not cursor.fetchone():
            # Student
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                           ('Alex Smith', 'student@uni.edu', 'Password123!', 'Student'))
            print("Seeded Student data.")

        conn.commit()
        conn.close()
        print("Database setup complete.")

    except mysql.connector.Error as err:
        print(f"Error setting up tables: {err}")

if __name__ == "__main__":
    create_database()
    create_tables_and_seed()
