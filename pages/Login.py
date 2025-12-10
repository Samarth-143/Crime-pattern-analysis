import streamlit as st
import utils
from db.connection import get_connection
import hashlib

def hash_password(password):
    """Hash a password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def verify_credentials(username, password):
    """Verify user credentials against the database"""
    try:
        # Hash the provided password
        hashed_password = hash_password(password)
        
        # Query the database for user
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT user_id, username, role, is_active 
                FROM users 
                WHERE username = %s AND password = %s
            """, (username, hashed_password))
            
            user = cursor.fetchone()
            
            if user:
                user_id, username, role, is_active = user
                if not is_active:
                    return False, "Account is deactivated. Please contact administrator."
                return True, {
                    "user_id": user_id,
                    "username": username,
                    "role": role,
                    "is_active": is_active
                }
            return False, "Invalid username or password"
            
    except Exception as e:
        return False, f"Database error: {str(e)}"

def app():
    if not 'login_attempts' in st.session_state:
        st.session_state.login_attempts = 0
        
    st.title("Login")
    
    # Check if user is already logged in
    if 'user' in st.session_state:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.success(f"Already logged in as {st.session_state.user['username']}")
        with col2:
            if st.button("Logout", key="logout_button"):
                # Log the logout action
                utils.log_audit(
                    st.session_state.user['username'],
                    'LOGOUT',
                    'users',
                    st.session_state.user['user_id'],
                    f"User {st.session_state.user['username']} logged out"
                )
                # Clear all session state
                st.session_state.clear()
                st.experimental_rerun()
        return
        
    # If too many failed attempts, show cooldown message
    if st.session_state.login_attempts >= 3:
        st.error("Too many failed login attempts. Please wait a few moments before trying again.")
        import time
        time.sleep(2)  # Add a small delay
        st.session_state.login_attempts = 0
        st.experimental_rerun()
        return

    # Use a static form key since we only have one form
    
    # Create login form
    with st.form(key="login_form", clear_on_submit=True):
        username = st.text_input("Username", key="username_input")
        password = st.text_input("Password", type="password", key="password_input")
        submitted = st.form_submit_button("Login")

        if submitted:
            if not username or not password:
                st.error("Please enter both username and password")
                return
                
            success, result = verify_credentials(username, password)
            
            if success:
                # Reset login attempts on success
                st.session_state.login_attempts = 0
                
                # Store user info in session state
                st.session_state.user = result
                
                # Log the successful login
                utils.log_audit(
                    result['username'],
                    'LOGIN',
                    'users',
                    result['user_id'],
                    f"User {username} logged in successfully"
                )
                
                st.success("Login successful!")
                st.experimental_rerun()
            else:
                # Increment failed login attempts
                st.session_state.login_attempts += 1
                st.error(result)
                
                # Log failed login attempt
                utils.log_audit(
                    "system",
                    'LOGIN_FAILED',
                    'users',
                    None,
                    f"Failed login attempt for username: {username}"
                )

    # Add a note about default admin credentials
    with st.expander("Help"):
        st.info("""
        Default admin credentials:
        - Username: admin
        - Password: admin123
        
        For security reasons, please change the admin password after first login.
        """)