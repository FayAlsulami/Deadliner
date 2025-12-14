import mysql.connector
from db_config import DB_CONFIG

def update_schema():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        
        print("Updating users table schema...")
        # Update ENUM to include 'Admin'
        # Note: We quote the enum values.
        cursor.execute("ALTER TABLE users MODIFY COLUMN role ENUM('Student', 'Instructor', 'Admin') NOT NULL")
        print("Schema updated.")
        
        # Check if admin exists
        cursor.execute("SELECT * FROM users WHERE role = 'Admin'")
        if not cursor.fetchone():
            print("Seeding Admin user...")
            cursor.execute("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                           ('System Admin', 'admin@uni.edu', 'AdminPass123!', 'Admin'))
            print("Admin user created: admin@uni.edu / AdminPass123!")
        else:
            print("Admin user already exists.")

        conn.commit()
        conn.close()
        print("Database update complete.")

    except mysql.connector.Error as err:
        print(f"Error updating database: {err}")

if __name__ == "__main__":
    update_schema()
