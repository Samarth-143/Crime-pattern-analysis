import utils
import os

def initialize_database():
    """Initialize the database with required tables"""
    try:
        # Get the absolute path to the SQL file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        sql_file = os.path.join(current_dir, 'db', 'users.sql')
        
        print("Initializing database...")
        utils.execute_sql_file(sql_file)
        print("Database initialized successfully!")
        
    except Exception as e:
        print(f"Error initializing database: {str(e)}")
        raise

if __name__ == "__main__":
    initialize_database()