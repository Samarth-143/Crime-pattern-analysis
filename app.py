import streamlit as st
import os
import importlib

st.set_page_config(page_title="Crime Pattern Database", layout="wide")

def show_login_page():
    """Show the login page"""
    login_module = importlib.import_module("pages.Login")
    login_module.app()

def main():
    # Check authentication status
    if 'user' not in st.session_state:
        show_login_page()
        return
        
    st.title("🚔 Crime Pattern Management System")

    # Welcome message with user info
    st.sidebar.success(f"Welcome, {st.session_state.user['username']} ({st.session_state.user['role']})")
    
    # --- Auto-detect all Python files in 'pages' folder ---
    pages_dir = "pages"
    page_files = [f for f in os.listdir(pages_dir) 
                  if f.endswith(".py") 
                  and not f.startswith("__")
                  and f != "Login.py"]  # Exclude login page from navigation

    # Create a friendly name from filename
    def format_page_name(filename):
        # Example: "1_Manage_Crimes.py" -> "Manage Crimes"
        name = filename.replace(".py", "")
        name = name.split("_", 1)[-1] if "_" in name else name
        return name.replace("_", " ").title()

    # Dictionary mapping user-friendly names to modules
    pages = {format_page_name(f): f.replace(".py", "") for f in page_files}

    # Add logout button to sidebar
    st.sidebar.header("Navigation")
    
    if st.sidebar.button("Logout"):
        # Log the logout action if user exists in session
        if 'user' in st.session_state:
            try:
                import utils
                utils.log_audit(
                    st.session_state.user,
                    'LOGOUT',
                    'users',
                    st.session_state.user['user_id'],
                    f"User {st.session_state.user['username']} logged out"
                )
            except Exception as e:
                st.error(f"Error logging logout: {str(e)}")
                
        # Clear session and redirect to login
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.experimental_rerun()
        return

    # Sidebar menu for page navigation
    selected_page = st.sidebar.selectbox("Choose a page", list(pages.keys()))

    # Dynamically import and run the selected page
    module_name = f"{pages_dir}.{pages[selected_page]}"
    try:
        module = importlib.import_module(module_name)
        if hasattr(module, "app"):
            module.app()
        else:
            st.error(f"The page **{selected_page}** does not have an `app()` function.")
    except Exception as e:
        st.error(f"Error loading page {selected_page}: {str(e)}")

if __name__ == "__main__":
    main()