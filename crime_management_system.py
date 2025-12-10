import streamlit as st
import pandas as pd
import mysql.connector
import hashlib
import logging
from typing import Optional, Dict, Any, List, Union, Tuple
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Database Connection Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Set your MySQL root password here
    'database': 'crimepattern'
}

def get_connection():
    """Create and return a database connection"""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Exception as e:
        raise ConnectionError(f"Failed to connect to database: {str(e)}")

# Database Utility Functions
def read_sql(query: str, params: Optional[Union[List, Dict]] = None) -> pd.DataFrame:
    """Execute a SELECT query and return results as a DataFrame."""
    conn = get_connection()
    try:
        df = pd.read_sql(query, conn, params=params)
        return df
    except Exception as e:
        raise Exception(f"Failed to execute query: {str(e)}")
    finally:
        conn.close()

def execute(query: str, params: Optional[Union[List, Dict]] = None) -> int:
    """Execute an INSERT, UPDATE, or DELETE query."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(query, params or [])
        conn.commit()
        affected_rows = cur.rowcount
        return affected_rows
    except Exception as e:
        conn.rollback()
        raise Exception(f"Failed to execute query: {str(e)}")
    finally:
        cur.close()
        conn.close()

# User Management Functions
def create_user(username: str, password: str) -> None:
    """Create a new MySQL user."""
    if not username or not password:
        raise ValueError("Username and password are required")

    host = 'localhost'
    user_spec = f"'{username}'@'{host}'"

    conn = get_connection()
    cur = conn.cursor()
    try:
        try:
            cur.execute(f"CREATE USER IF NOT EXISTS {user_spec} IDENTIFIED BY %s", (password,))
        except Exception as e:
            err_no = getattr(e, 'errno', None)
            if err_no == 1396:
                cur.execute(f"ALTER USER {user_spec} IDENTIFIED BY %s", (password,))
            else:
                raise
        conn.commit()
    finally:
        cur.close()
        conn.close()

def grant_permissions(username: str, permissions: List[str], table_name: str) -> None:
    """Grant specific permissions to a user on a table."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        perms = ', '.join(permissions)
        cur.execute(f"GRANT {perms} ON crimepattern.{table_name} TO '{username}'@'localhost'")
        conn.commit()
    finally:
        cur.close()
        conn.close()

def revoke_permissions(username: str, permissions: List[str], table_name: str) -> None:
    """Revoke specific permissions from a user on a table."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        perms = ', '.join(permissions)
        cur.execute(f"REVOKE {perms} ON crimepattern.{table_name} FROM '{username}'@'localhost'")
        conn.commit()
    finally:
        cur.close()
        conn.close()

# Crime Management Functions
def add_crime(crime_data: Dict[str, Any]) -> int:
    """Add a new crime record to the database."""
    columns = ', '.join(crime_data.keys())
    placeholders = ', '.join(['%s'] * len(crime_data))
    query = f"INSERT INTO crime ({columns}) VALUES ({placeholders})"
    
    return execute(query, list(crime_data.values()))

def update_crime(crime_id: int, crime_data: Dict[str, Any]) -> None:
    """Update an existing crime record."""
    set_clause = ', '.join([f"{k} = %s" for k in crime_data.keys()])
    query = f"UPDATE crime SET {set_clause} WHERE crime_id = %s"
    params = list(crime_data.values()) + [crime_id]
    
    execute(query, params)

def delete_crime(crime_id: int) -> None:
    """Delete a crime record."""
    query = "DELETE FROM crime WHERE crime_id = %s"
    execute(query, [crime_id])

def get_crime(crime_id: int) -> pd.DataFrame:
    """Get details of a specific crime."""
    query = "SELECT * FROM crime WHERE crime_id = %s"
    return read_sql(query, [crime_id])

# Page Functions
def login_page():
    """Login page for user authentication."""
    st.title("🔒 Crime Pattern Analysis System - Login")
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        
        if st.form_submit_button("Login"):
            if not username or not password:
                st.error("Please enter both username and password")
                return False
            
            # Hash the password
            hashed_password = hashlib.sha256(password.encode()).hexdigest()
            
            # Check credentials
            query = "SELECT * FROM users WHERE username = %s AND password = %s"
            try:
                result = read_sql(query, [username, hashed_password])
                if not result.empty:
                    st.session_state['user'] = username
                    st.session_state['role'] = result.iloc[0]['role']
                    st.success("Login successful!")
                    return True
                else:
                    st.error("Invalid username or password")
                    return False
            except Exception as e:
                st.error(f"Login error: {str(e)}")
                return False
    
    return False

def manage_crimes_page():
    """Page for managing crime records."""
    st.title("🚨 Manage Crimes")
    
    # Create tabs for different operations
    tab1, tab2, tab3 = st.tabs(["Add Crime", "View/Edit Crimes", "Delete Crime"])
    
    with tab1:
        st.subheader("Add New Crime")
        with st.form("add_crime_form"):
            crime_type = st.text_input("Crime Type")
            description = st.text_area("Description")
            date = st.date_input("Date")
            location = st.text_input("Location")
            status = st.selectbox("Status", ["Open", "Closed", "Under Investigation"])
            
            if st.form_submit_button("Add Crime"):
                try:
                    crime_data = {
                        'crime_type': crime_type,
                        'description': description,
                        'date': date,
                        'location': location,
                        'status': status
                    }
                    add_crime(crime_data)
                    st.success("Crime record added successfully!")
                except Exception as e:
                    st.error(f"Error adding crime record: {str(e)}")
    
    with tab2:
        st.subheader("View/Edit Crimes")
        crimes_df = read_sql("SELECT * FROM crime ORDER BY date DESC")
        st.dataframe(crimes_df)
        
        # Edit form
        with st.form("edit_crime_form"):
            crime_id = st.number_input("Crime ID to Edit", min_value=1)
            new_status = st.selectbox("New Status", ["Open", "Closed", "Under Investigation"])
            new_description = st.text_area("New Description")
            
            if st.form_submit_button("Update Crime"):
                try:
                    update_data = {
                        'status': new_status,
                        'description': new_description
                    }
                    update_crime(crime_id, update_data)
                    st.success("Crime record updated successfully!")
                except Exception as e:
                    st.error(f"Error updating crime record: {str(e)}")
    
    with tab3:
        st.subheader("Delete Crime")
        with st.form("delete_crime_form"):
            crime_id = st.number_input("Crime ID to Delete", min_value=1)
            
            if st.form_submit_button("Delete Crime"):
                try:
                    delete_crime(crime_id)
                    st.success("Crime record deleted successfully!")
                except Exception as e:
                    st.error(f"Error deleting crime record: {str(e)}")

def manage_users_page():
    """Page for user management."""
    st.title("👥 User Management")
    
    # Available permissions
    AVAILABLE_PERMISSIONS = ['SELECT', 'INSERT', 'UPDATE', 'DELETE']
    AVAILABLE_TABLES = ['crime', 'criminal', 'victim', 'location', 'officer']
    
    action = st.radio("Select Operation", ["Create User", "Manage Permissions"])
    
    if action == "Create User":
        st.subheader("Create New User")
        
        with st.form("create_user_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            role = st.selectbox("Role", ["data_entry", "analyst", "officer", "admin"])
            
            # Select database permissions
            st.write("Database Permissions")
            selected_tables = st.multiselect("Select Tables", AVAILABLE_TABLES)
            selected_permissions = st.multiselect("Select Permissions", AVAILABLE_PERMISSIONS)
            
            if st.form_submit_button("Create User"):
                try:
                    # Create MySQL user
                    create_user(username, password)
                    
                    # Create application user
                    hashed_password = hashlib.sha256(password.encode()).hexdigest()
                    query = "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)"
                    execute(query, [username, hashed_password, role])
                    
                    st.success(f"User '{username}' created successfully!")
                    
                    # Grant permissions
                    if selected_tables and selected_permissions:
                        for table in selected_tables:
                            grant_permissions(username, selected_permissions, table)
                        st.success("Database permissions granted successfully!")
                    
                    # Display current users
                    st.subheader("Current Users")
                    users_df = read_sql("SELECT user_id, username, role, created_at FROM users ORDER BY created_at DESC")
                    st.dataframe(users_df)
                    
                except Exception as e:
                    st.error(f"Error creating user: {str(e)}")
    
    elif action == "Manage Permissions":
        st.subheader("Manage User Permissions")
        
        try:
            users_df = read_sql("SELECT User FROM mysql.user WHERE Host = 'localhost'")
            users = users_df['User'].tolist()
            
            username = st.selectbox("Select User", users)
            operation = st.radio("Operation", ["Grant Permissions", "Revoke Permissions"])
            
            with st.form("manage_permissions_form"):
                selected_tables = st.multiselect("Select Tables", AVAILABLE_TABLES)
                selected_permissions = st.multiselect("Select Permissions", AVAILABLE_PERMISSIONS)
                
                if st.form_submit_button("Apply Changes"):
                    try:
                        for table in selected_tables:
                            if operation == "Grant Permissions":
                                grant_permissions(username, selected_permissions, table)
                                st.success(f"Permissions granted to {username} for table {table}")
                            else:
                                revoke_permissions(username, selected_permissions, table)
                                st.success(f"Permissions revoked from {username} for table {table}")
                    except Exception as e:
                        st.error(f"Error managing permissions: {str(e)}")
        
        except Exception as e:
            st.error(f"Error loading users: {str(e)}")

def analytics_page():
    """Page for crime analytics and visualization."""
    st.title("📊 Crime Analytics")
    
    # Create tabs for different analyses
    tab1, tab2 = st.tabs(["Crime Statistics", "Trends Analysis"])
    
    with tab1:
        st.subheader("Crime Statistics")
        
        # Crime type distribution
        crime_stats = read_sql("""
            SELECT crime_type, COUNT(*) as count 
            FROM crime 
            GROUP BY crime_type 
            ORDER BY count DESC
        """)
        
        st.bar_chart(crime_stats.set_index('crime_type'))
        
        # Status distribution
        status_stats = read_sql("""
            SELECT status, COUNT(*) as count 
            FROM crime 
            GROUP BY status
        """)
        
        st.pie_chart(status_stats.set_index('status'))
    
    with tab2:
        st.subheader("Crime Trends")
        
        # Monthly trend
        monthly_trend = read_sql("""
            SELECT DATE_FORMAT(date, '%Y-%m') as month, COUNT(*) as count 
            FROM crime 
            GROUP BY month 
            ORDER BY month
        """)
        
        st.line_chart(monthly_trend.set_index('month'))

def main():
    """Main application function."""
    st.set_page_config(
        page_title="Crime Pattern Analysis System",
        page_icon="🚨",
        layout="wide"
    )
    
    # Initialize session state
    if 'user' not in st.session_state:
        st.session_state['user'] = None
        st.session_state['role'] = None
    
    # Sidebar navigation
    if st.session_state['user']:
        st.sidebar.title(f"Welcome, {st.session_state['user']}")
        
        # Navigation menu based on user role
        if st.session_state['role'] == 'admin':
            page = st.sidebar.radio("Navigation", [
                "Manage Crimes",
                "User Management",
                "Analytics"
            ])
        else:
            page = st.sidebar.radio("Navigation", [
                "Manage Crimes",
                "Analytics"
            ])
        
        # Logout button
        if st.sidebar.button("Logout"):
            st.session_state['user'] = None
            st.session_state['role'] = None
            st.experimental_rerun()
        
        # Display selected page
        if page == "Manage Crimes":
            manage_crimes_page()
        elif page == "User Management" and st.session_state['role'] == 'admin':
            manage_users_page()
        elif page == "Analytics":
            analytics_page()
    
    else:
        # Show login page if user is not logged in
        login_page()

if __name__ == "__main__":
    main()