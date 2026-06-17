import mysql.connector
from mysql.connector import Error

def get_db_connection():
    """Create and return database connection"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='library_db',
            user='root',
            password='Saurabh@123'  # Change this to YOUR MySQL password
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

def close_db_connection(connection):
    """Close database connection"""
    if connection and connection.is_connected():
        connection.close()