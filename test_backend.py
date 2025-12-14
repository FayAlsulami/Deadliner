import unittest
from main import db
from db_config import DB_CONFIG
import mysql.connector
from datetime import datetime

class TestDeadLinerBackend(unittest.TestCase):
    def setUp(self):
        # Ensure we have a connection for checking
        self.conn = db.get_connection()
        self.cursor = self.conn.cursor()
        print(f"\n----------------------------------------------------------------------")

    def tearDown(self):
        if self.conn.is_connected():
            self.cursor.close()
            self.conn.close()

    def test_01_connection(self):
        """Verify database connection is active."""
        print("[TEST 01] Database Connectivity")
        print(f" -> Connecting to host: {DB_CONFIG['host']}, DB: {DB_CONFIG['database']}")
        self.assertTrue(self.conn.is_connected(), "Database connection failed")
        print(" -> Connection successful.")
        print(" -> [PASS] Database is reachable.")

    def test_02_authentication(self):
        """Verify login logic for default users (Admin, Student, Instructor)."""
        print("[TEST 02] User Authentication")
        
        # 1. Test Admin Login
        print(" -> Attempting login as Admin (admin@uni.edu)...")
        user = db.fetch_one("SELECT * FROM users WHERE email=%s AND password=%s", 
                            ('admin@uni.edu', 'AdminPass123!'))
        self.assertIsNotNone(user, "Admin user not found or password incorrect")
        self.assertEqual(user['role'], 'Admin', "Admin role incorrect")
        print(" -> Admin login successful.")

        # 2. Test Student Login
        print(" -> Attempting login as Student (student@uni.edu)...")
        user = db.fetch_one("SELECT * FROM users WHERE email=%s AND password=%s", 
                            ('student@uni.edu', 'Password123!'))
        self.assertIsNotNone(user, "Student user not found")
        self.assertEqual(user['role'], 'Student', "Student role incorrect")
        print(" -> Student login successful.")

        # 3. Test Invalid Login
        print(" -> Attempting login with invalid credentials...")
        user = db.fetch_one("SELECT * FROM users WHERE email=%s AND password=%s", 
                            ('admin@uni.edu', 'WrongPass'))
        self.assertIsNone(user, "Invalid login should return None")
        print(" -> Invalid login correctly rejected.")
        print(" -> [PASS] Authentication logic verified.")

    def test_03_admin_create_delete_user(self):
        """Test Admin's ability to create, update, and delete a user (Backend)."""
        print("[TEST 03] Admin: User CRUD (Create, Update, Delete)")
        test_email = "auto_test_user@uni.edu"
        
        # Ensure cleanup before starting
        db.execute_query("DELETE FROM users WHERE email=%s", (test_email,))
        
        # 1. Create User
        print(f" -> Creating test user: {test_email}")
        db.execute_query("INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                         ("Auto Test User", test_email, "pass123", "Student"))
        
        # Verify Creation
        user = db.fetch_one("SELECT * FROM users WHERE email=%s", (test_email,))
        self.assertIsNotNone(user, "User was not created")
        self.assertEqual(user['name'], "Auto Test User")
        print(" -> User created successfully.")

        # 2. Update User
        print(" -> Updating user name...")
        db.execute_query("UPDATE users SET name=%s WHERE email=%s", ("Updated Test User", test_email))
        
        # Verify Update
        user = db.fetch_one("SELECT * FROM users WHERE email=%s", (test_email,))
        self.assertEqual(user['name'], "Updated Test User", "User update failed")
        print(" -> User updated successfully.")
        
        # 3. Delete User
        print(" -> Deleting test user...")
        db.execute_query("DELETE FROM users WHERE email=%s", (test_email,))
        
        # Verify Deletion
        user = db.fetch_one("SELECT * FROM users WHERE email=%s", (test_email,))
        self.assertIsNone(user, "User was not deleted")
        print(" -> User deleted successfully.")
        print(" -> [PASS] CRUD User operations verified.")

    def test_04_course_management(self):
        """Test creating, updating, and retrieving a course."""
        print("[TEST 04] Course CRUD")
        course_name = "CS999 - Automated Testing"
        updated_name = "CS999 - Updated Course"
        
        print(" -> Finding an Instructor to assign...")
        instructor = db.fetch_one("SELECT user_id FROM users WHERE role='Instructor' LIMIT 1")
        
        if not instructor:
            print(" -> [SKIP] No instructor found.")
            self.skipTest("No instructor available to assign course to.")

        # Cleanup
        db.execute_query("DELETE FROM courses WHERE course_name IN (%s, %s)", (course_name, updated_name))

        # 1. Create Course
        print(f" -> Creating course: '{course_name}'")
        db.execute_query("INSERT INTO courses (course_name, instructor_id) VALUES (%s, %s)",
                         (course_name, instructor['user_id']))

        # Verify Creation
        course = db.fetch_one("SELECT * FROM courses WHERE course_name=%s", (course_name,))
        self.assertIsNotNone(course, "Course creation failed")
        
        # 2. Update Course
        print(f" -> Updating course name to: '{updated_name}'")
        db.execute_query("UPDATE courses SET course_name=%s WHERE course_id=%s", 
                         (updated_name, course['course_id']))

        # Verify Update
        course = db.fetch_one("SELECT * FROM courses WHERE course_id=%s", (course['course_id'],))
        self.assertEqual(course['course_name'], updated_name, "Course update failed")
        print(" -> Course updated successfully.")

        # Cleanup
        print(" -> Cleaning up (deleting course)...")
        db.execute_query("DELETE FROM courses WHERE course_id=%s", (course['course_id'],))
        print(" -> [PASS] Course CRUD verified.")

    def test_05_instructor_add_deadline(self):
        """Test adding and updating a deadline linked to a course."""
        print("[TEST 05] Instructor: Deadline CRUD")
        # Get an instructor and a course
        instructor = db.fetch_one("SELECT user_id FROM users WHERE role='Instructor' LIMIT 1")
        course = db.fetch_one("SELECT course_id FROM courses WHERE instructor_id=%s LIMIT 1", 
                              (instructor['user_id'],))
        
        if not course:
            print(" -> [SKIP] No course found.")
            self.skipTest("No course found for instructor, skipping deadline test.")

        title = "Automated Test Deadline"
        updated_title = "Updated Deadline"
        due_date = "2025-12-31 23:59:00"
        
        # Clean up
        db.execute_query("DELETE FROM deadlines WHERE title IN (%s, %s)", (title, updated_title))

        # 1. Add Deadline
        print(f" -> Adding deadline '{title}'")
        db.execute_query("""
            INSERT INTO deadlines (course_id, title, description, type, due_date) 
            VALUES (%s, %s, %s, %s, %s)
        """, (course['course_id'], title, "Auto Desc", "Assignment", due_date))

        # Verify Creation
        d = db.fetch_one("SELECT * FROM deadlines WHERE title=%s", (title,))
        self.assertIsNotNone(d, "Deadline not created")

        # 2. Update Deadline
        print(f" -> Updating deadline title to '{updated_title}'")
        db.execute_query("UPDATE deadlines SET title=%s WHERE deadline_id=%s", (updated_title, d['deadline_id']))

        # Verify Update
        d = db.fetch_one("SELECT * FROM deadlines WHERE deadline_id=%s", (d['deadline_id'],))
        self.assertEqual(d['title'], updated_title, "Deadline update failed")
        print(" -> Deadline updated successfully.")

        # Cleanup
        print(" -> Cleaning up (deleting deadline)...")
        db.execute_query("DELETE FROM deadlines WHERE deadline_id=%s", (d['deadline_id'],))
        print(" -> [PASS] Deadline CRUD verified.")

    def test_06_student_reminder(self):
        """Test student creating and updating a personal reminder."""
        print("[TEST 06] Student: Reminder CRUD")
        student = db.fetch_one("SELECT user_id FROM users WHERE role='Student' LIMIT 1")
        if not student:
            print(" -> [SKIP] No student found.")
            self.skipTest("No student user found.")

        title = "Auto Reminder"
        updated_title = "Updated Reminder"
        db.execute_query("DELETE FROM reminders WHERE title IN (%s, %s)", (title, updated_title))

        # 1. Create Reminder
        print(f" -> Creating reminder '{title}'")
        db.execute_query("INSERT INTO reminders (student_id, title, description, date) VALUES (%s, %s, %s, %s)",
                         (student['user_id'], title, "Desc", "2025-12-01 10:00:00"))

        r = db.fetch_one("SELECT * FROM reminders WHERE title=%s", (title,))
        self.assertIsNotNone(r, "Reminder not created")

        # 2. Update Reminder
        print(f" -> Updating reminder title to '{updated_title}'")
        db.execute_query("UPDATE reminders SET title=%s WHERE reminder_id=%s", (updated_title, r['reminder_id']))

        # Verify Update
        r = db.fetch_one("SELECT * FROM reminders WHERE reminder_id=%s", (r['reminder_id'],))
        self.assertEqual(r['title'], updated_title, "Reminder update failed")
        print(" -> Reminder updated successfully.")

        # Cleanup
        db.execute_query("DELETE FROM reminders WHERE reminder_id=%s", (r['reminder_id'],))
        print(" -> [PASS] Student reminder CRUD verified.")

if __name__ == '__main__':
    unittest.main()
