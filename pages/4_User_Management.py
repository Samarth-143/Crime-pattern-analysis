import streamlit as st
import utils
import pandas as pd
from typing import List

def app():
    st.title("👥 User Management")
    st.write("Manage database users and their permissions")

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
                    # Create MySQL user for database access
                    utils.create_user(username, password)
                    
                    # Create application user for login
                    import hashlib
                    hashed_password = hashlib.sha256(password.encode()).hexdigest()
                    
                    # Insert into users table
                    query = """
                        INSERT INTO users (username, password, role) 
                        VALUES (%s, %s, %s)
                    """
                    utils.execute(query, [username, hashed_password, role])
                    
                    st.success(f"User '{username}' created successfully!")
                    
                    # Grant initial database permissions if selected
                    if selected_tables and selected_permissions:
                        for table in selected_tables:
                            utils.grant_permissions(username, selected_permissions, table)
                        st.success("Database permissions granted successfully!")
                    
                    # Display current users table
                    st.subheader("Current Users")
                    try:
                        users_df = utils.read_sql("SELECT user_id, username, role, created_at FROM users ORDER BY created_at DESC")
                        if not users_df.empty:
                            st.dataframe(users_df)
                        else:
                            st.info("No users found in the database.")
                    except Exception as e:
                        st.warning(f"Unable to display users table: {str(e)}")
                        
                except Exception as e:
                    st.error(f"Error creating user: {str(e)}")

    elif action == "Manage Permissions":
        st.subheader("Manage User Permissions")
        
        # Get list of users from MySQL
        try:
            users_df = utils.read_sql("SELECT User FROM mysql.user WHERE Host = 'localhost'")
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
                                utils.grant_permissions(username, selected_permissions, table)
                                st.success(f"Permissions granted to {username} for table {table}")
                            else:
                                utils.revoke_permissions(username, selected_permissions, table)
                                st.success(f"Permissions revoked from {username} for table {table}")
                    except Exception as e:
                        st.error(f"Error managing permissions: {str(e)}")
                        
        except Exception as e:
            st.error(f"Error loading users: {str(e)}")