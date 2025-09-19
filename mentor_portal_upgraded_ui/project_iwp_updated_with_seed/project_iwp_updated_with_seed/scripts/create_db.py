#!/usr/bin/env python3
"""
Create database schema and seed initial users.
Edit MySQL connection settings as needed or set env vars: MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB
"""
import os
import MySQLdb
from werkzeug.security import generate_password_hash

host = os.environ.get("MYSQL_HOST","localhost")
user = os.environ.get("MYSQL_USER","root")
password = os.environ.get("MYSQL_PASSWORD","")
db_name = os.environ.get("MYSQL_DB","mentor_portal")

conn = MySQLdb.connect(host=host, user=user, passwd=password, charset='utf8mb4')
cursor = conn.cursor()
cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} DEFAULT CHARACTER SET utf8mb4;")
conn.commit()
cursor.close()
conn.close()

conn = MySQLdb.connect(host=host, user=user, passwd=password, db=db_name, charset='utf8mb4')
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(100) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('mentor','mentee') NOT NULL
) ENGINE=InnoDB;
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS mentees (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255),
  email VARCHAR(255),
  marks INT DEFAULT 0,
  mentor_id INT,
  user_id INT,
  FOREIGN KEY (mentor_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS meetings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(255),
  mentee_id INT,
  mentor_id INT,
  scheduled_at DATETIME
) ENGINE=InnoDB;
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS feedback (
  id INT AUTO_INCREMENT PRIMARY KEY,
  mentee_id INT,
  mentor_id INT,
  content TEXT,
  by_user_id INT
) ENGINE=InnoDB;
""")

# Seed users
def seed_user(username, password, role):
    pw_hash = generate_password_hash(password)
    cursor.execute("SELECT id FROM users WHERE username=%s", (username,))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (username,password_hash,role) VALUES (%s,%s,%s)", (username, pw_hash, role))
        conn.commit()
        print("Created user:", username)

seed_user("mentor1", "MentorPass123", "mentor")
seed_user("mentee1", "MenteePass123", "mentee")

cursor.close()
conn.close()
print("Database setup complete.")
