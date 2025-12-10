import streamlit as st
import utils
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
from db.audit_wrapper import AuditWrapper

def app():
    if 'user' not in st.session_state:
        st.error("Please log in first!")
        return
        
    st.title("🔄 Transaction Management")
    st.write("Manage and monitor database transactions and batch operations")

    # Create tabs for different operations
    tab1, tab2, tab3 = st.tabs([
        "Multi-Table Insert",
        "Transaction History",
        "Manual Transaction"
    ])

    with tab1:
        st.header("Multi-Table Insert")
        st.info("Insert related records into Crime and Victim tables simultaneously.")

        with st.form("multi_table_insert"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Crime Details")
                crime_id = utils.get_next_id('crime')
                st.info(f"Next Crime ID: {crime_id}")
                
                crime_type = st.text_input("Crime Type")
                description = st.text_area("Description")
                date_of_crime = st.date_input("Date of Crime")
                location = st.text_input("Location")

            with col2:
                st.subheader("Victim Details")
                victim_id = utils.get_next_id('victim')
                st.info(f"Next Victim ID: {victim_id}")
                
                victim_name = st.text_input("Victim Name")
                victim_age = st.number_input("Age", min_value=0, max_value=120)
                victim_gender = st.selectbox("Gender", ["Male", "Female", "Other"])
                victim_address = st.text_input("Victim Address")

            submitted = st.form_submit_button("Insert Records")
            
            if submitted:
                if not all([crime_type, description, location, victim_name, victim_address]):
                    st.error("Please fill in all required fields")
                else:
                    try:
                        with utils.Transaction() as transaction:
                            # Insert crime record
                            crime_query = """
                                INSERT INTO crime (crime_id, crime_type, descript, D_O_C, location) 
                                VALUES (%s, %s, %s, %s, %s)
                            """
                            crime_params = (
                                int(crime_id),
                                crime_type,
                                description,
                                date_of_crime.strftime('%Y-%m-%d'),
                                location
                            )
                            transaction.execute(crime_query, crime_params)
                            st.success("✅ Crime record inserted!")

                            # Insert victim record
                            victim_query = """
                                INSERT INTO victim (victim_id, victim_name, age, gender, address)
                                VALUES (%s, %s, %s, %s, %s)
                            """
                            victim_params = (
                                int(victim_id),
                                victim_name,
                                int(victim_age),
                                victim_gender,
                                victim_address
                            )
                            transaction.execute(victim_query, victim_params)
                            st.success("✅ Victim record inserted!")

                            # Create crime report
                            report_id = utils.get_next_id('crime_report')
                            report_query = """
                                INSERT INTO crime_report (report_id, crime_id, victim_id, descript, D_O_C)
                                VALUES (%s, %s, %s, %s, %s)
                            """
                            report_params = (
                                int(report_id),
                                int(crime_id),
                                int(victim_id),
                                description,
                                date_of_crime.strftime('%Y-%m-%d')
                            )
                            transaction.execute(report_query, report_params)
                            st.success("✅ Crime report created!")

                            utils.log_audit(
                                st.session_state.user,
                                'MULTI_INSERT',
                                'multiple',
                                None,
                                f"Added Crime ID: {crime_id}, Victim ID: {victim_id}, Report ID: {report_id}"
                            )
                            
                            st.success("🎉 All records inserted successfully!")

                    except Exception as e:
                        st.error(f"Error during transaction: {str(e)}")
                        st.warning("❌ All changes were rolled back to maintain data consistency.")

    
    with tab2:
        st.header("Transaction History")
        st.write("View complete history of all database operations and transactions")
        
        # Add filters for the audit log
        col1, col2, col3 = st.columns(3)
        with col1:
            action_type_filter = st.multiselect(
                "Filter by Action Type",
                ["INSERT", "UPDATE", "DELETE", "BEGIN", "COMMIT", "ROLLBACK", "MULTI_INSERT"],
                default=None
            )
        with col2:
            table_filter = st.multiselect(
                "Filter by Table",
                ["crime", "victim", "officer", "crime_report", "arrest", "station", "officer_station", "multiple"],
                default=None
            )
        with col3:
            date_range = st.date_input(
                "Date Range",
                value=(datetime.now().date(), datetime.now().date()),
                max_value=datetime.now().date()
            )

        try:
            # Build the query based on filters
            query = """
                SELECT 
                    log_id as 'Log ID',
                    action_type as 'Action',
                    table_name as 'Table',
                    record_id as 'Record ID',
                    action_date as 'Timestamp',
                    details as 'Details'
                FROM audit_log 
                WHERE 1=1
            """
            params = []

            if action_type_filter:
                query += " AND action_type IN (" + ",".join(["%s"] * len(action_type_filter)) + ")"
                params.extend(action_type_filter)

            if table_filter:
                query += " AND table_name IN (" + ",".join(["%s"] * len(table_filter)) + ")"
                params.extend(table_filter)

            if len(date_range) == 2:
                query += " AND DATE(action_date) BETWEEN %s AND %s"
                params.extend([date_range[0], date_range[1]])

            query += " ORDER BY action_date DESC LIMIT 1000"

            history = utils.read_sql(query, params)
            
            if not history.empty:
                # Format the timestamp column
                history['Timestamp'] = pd.to_datetime(history['Timestamp']).dt.strftime('%Y-%m-%d %H:%M:%S')
                
                # Color-code the Action column
                def color_action_type(val):
                    colors = {
                        'INSERT': 'green',
                        'UPDATE': 'orange',
                        'DELETE': 'red',
                        'BEGIN': 'blue',
                        'COMMIT': 'green',
                        'ROLLBACK': 'red',
                        'MULTI_INSERT': 'purple'
                    }
                    return f'color: {colors.get(val, "black")}'

                # Display the styled dataframe
                st.dataframe(
                    history.style.applymap(color_action_type, subset=['Action']),
                    width='stretch',
                    height=400
                )
                
                # Add export functionality
                if st.button("Export Audit Log"):
                    csv = history.to_csv(index=False)
                    st.download_button(
                        label="Download CSV",
                        data=csv,
                        file_name=f"audit_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv"
                    )
            else:
                st.info("No audit log entries found for the selected filters.")
        except Exception as e:
            st.error(f"Error fetching audit log: {str(e)}")
            st.error("SQL Query: " + query)
            st.error("Parameters: " + str(params))

    with tab3:
        st.subheader("Manual Transaction")
        st.write("Execute a series of SQL statements in a single transaction")

        # Create a multi-line text area for SQL statements
        # Provide example queries for different scenarios
        # Get next available IDs for examples
        next_crime_id = utils.get_next_id('crime')
        next_victim_id = utils.get_next_id('victim')
        next_report_id = utils.get_next_id('crime_report')
        next_officer_id = utils.get_next_id('officer')

        # Form for user input
        with st.expander("Enter Details for Query"):
            crime_type = st.text_input("Crime Type", "Theft")
            crime_desc = st.text_input("Crime Description", "Mobile phone theft from shop")
            crime_loc = st.text_input("Crime Location", "MG Road")
            crime_date = st.date_input("Date of Crime")
            
            victim_name = st.text_input("Victim Name", "Shop Owner")
            victim_age = st.number_input("Victim Age", 18, 100, 45)
            victim_gender = st.selectbox("Victim Gender", ["Male", "Female", "Other"])
            victim_addr = st.text_input("Victim Address", "MG Road Shop Complex")
            
            officer_name = st.text_input("Officer Name", "Inspector Khan")
            officer_rank = st.text_input("Officer Rank", "Inspector")
            officer_contact = st.text_input("Officer Contact", "9876543210")
            station_id = st.number_input("Station ID", 1, 100, 1)

        example_queries = {
            "Transaction Control Examples": f"""-- Start a new transaction
BEGIN;

-- Create a savepoint
SAVEPOINT before_insert;

-- Insert a new crime (test operation)
INSERT INTO crime (crime_id, crime_type, descript, D_O_C, location)
VALUES ({next_crime_id}, '{crime_type}', '{crime_desc}', '{crime_date.strftime('%Y-%m-%d')}', '{crime_loc}');

-- Create another savepoint after successful insert
SAVEPOINT after_insert;

-- Example of rolling back to a specific savepoint
ROLLBACK TO SAVEPOINT before_insert;

-- Insert different data
INSERT INTO crime (crime_id, crime_type, descript, D_O_C, location)
VALUES ({next_crime_id}, 'Different Crime', 'Testing rollback', '{crime_date.strftime('%Y-%m-%d')}', 'Test Location');

-- Commit the transaction
COMMIT;""",

            "Insert Related Records": f"""-- Insert a new crime record
INSERT INTO crime (crime_id, crime_type, descript, D_O_C, location)
VALUES ({next_crime_id}, '{crime_type}', '{crime_desc}', '{crime_date.strftime('%Y-%m-%d')}', '{crime_loc}');

-- Insert the victim record
INSERT INTO victim (victim_id, victim_name, age, gender, address)
VALUES ({next_victim_id}, '{victim_name}', {victim_age}, '{victim_gender}', '{victim_addr}');

-- Create crime report linking both
INSERT INTO crime_report (report_id, crime_id, victim_id, descript, D_O_C)
VALUES ({next_report_id}, {next_crime_id}, {next_victim_id}, '{crime_desc}', '{crime_date.strftime('%Y-%m-%d')}');""",

            "Update Multiple Records": f"""-- Update crime location
UPDATE crime SET location = '{crime_loc}' WHERE crime_id = {next_crime_id - 1};

-- Update related victim address
UPDATE victim SET address = '{victim_addr}' WHERE victim_id = {next_victim_id - 1};""",

            "Delete Related Records": f"""-- Delete the crime report first (due to foreign key)
DELETE FROM crime_report WHERE crime_id = {next_crime_id - 1};

-- Delete the victim
DELETE FROM victim WHERE victim_id = {next_victim_id - 1};

-- Delete the crime
DELETE FROM crime WHERE crime_id = {next_crime_id - 1};""",

            "Complex Operation": f"""-- Insert new officer
INSERT INTO officer (officer_id, officer_name, officer_rank, contact)
VALUES ({next_officer_id}, '{officer_name}', '{officer_rank}', '{officer_contact}');

-- Assign to station
INSERT INTO officer_station 
(officer_id, station_id, assignment_date, role, is_current)
VALUES ({next_officer_id}, {station_id}, '{crime_date.strftime('%Y-%m-%d')}', 'Investigation Officer', 1);

-- Update previous officer's assignment
UPDATE officer_station 
SET is_current = 0, end_date = '{crime_date.strftime('%Y-%m-%d')}'
WHERE officer_id != {next_officer_id} AND station_id = {station_id} AND is_current = 1;"""
        }

        # Let user choose an example or write custom query
        query_type = st.selectbox(
            "Choose query type or write custom",
            ["Custom Query"] + list(example_queries.keys())
        )

        if query_type == "Custom Query":
            sql_statements = st.text_area(
                "Enter SQL statements (one per line):",
                height=200,
                help="Enter one SQL statement per line. They will be executed in order within a single transaction."
            )
        else:
            sql_statements = st.text_area(
                "Edit the example query as needed:",
                value=example_queries[query_type],
                height=400
            )

        if st.button("Execute Transaction"):
            if sql_statements.strip():
                # Split statements, remove comments and empty lines
                raw_statements = sql_statements.split(';')
                statements = []
                
                for stmt in raw_statements:
                    # Process each statement
                    cleaned_stmt = ''
                    for line in stmt.split('\n'):
                        # Remove SQL comments
                        line = line.split('--')[0].strip()
                        if line:
                            cleaned_stmt += ' ' + line
                    
                    cleaned_stmt = cleaned_stmt.strip()
                    if cleaned_stmt:
                        statements.append(cleaned_stmt)
                
                if not statements:
                    st.warning("No valid SQL statements found. Please check your input.")
                    return
                
                results = []
                try:
                    with utils.Transaction() as transaction:
                        # Log transaction begin
                        utils.log_audit(
                            st.session_state.user,
                            'BEGIN',
                            'transaction',
                            None,
                            f"Started transaction with {len(statements)} statements"
                        )
                        
                        for i, stmt in enumerate(statements, 1):
                            # Basic SQL validation
                            valid_keywords = [
                                'SELECT', 'INSERT', 'UPDATE', 'DELETE',
                                'START TRANSACTION', 'BEGIN', 'COMMIT', 'ROLLBACK',
                                'SAVEPOINT', 'SET TRANSACTION', 'SET'
                            ]
                            if not any(keyword.lower() in stmt.lower() for keyword in valid_keywords):
                                raise ValueError(f"Statement {i} doesn't appear to be a valid SQL statement. Must contain one of: {', '.join(valid_keywords)}")
                            
                            # Create savepoint before each statement
                            savepoint_name = f"statement_{i}"
                            transaction.create_savepoint(savepoint_name)
                            
                            try:
                                # Execute the statement
                                affected_rows = transaction.execute(stmt)
                                results.append({
                                    'Statement #': i,
                                    'SQL': stmt,
                                    'Status': '✅ Success',
                                    'Affected Rows': affected_rows
                                })
                            except Exception as e:
                                # If statement fails, rollback to savepoint
                                transaction.rollback_to_savepoint(savepoint_name)
                                results.append({
                                    'Statement #': i,
                                    'SQL': stmt,
                                    'Status': '❌ Failed',
                                    'Error': str(e)
                                })
                                raise Exception(f"Error executing statement {i}: {str(e)}\n\nFailed SQL:\n{stmt}")
                        
                        # Log successful completion
                        utils.log_audit(
                            st.session_state.user,
                            'COMMIT',
                            'transaction',
                            None,
                            f"Successfully completed transaction with {len(statements)} statements"
                        )
                        
                        # Show results
                        st.success("Transaction completed successfully!")
                        st.write("Results:")
                        st.table(pd.DataFrame(results))
                        
                except Exception as e:
                    # Log rollback
                    utils.log_audit(
                        st.session_state.user,
                        'ROLLBACK',
                        'transaction',
                        None,
                        f"Transaction rolled back: {str(e)}"
                    )
                    
                    st.error("Transaction rolled back due to error!")
                    st.error(str(e))
                    if results:
                        st.write("Execution results before error:")
                        st.table(pd.DataFrame(results))
            else:
                st.warning("Please enter SQL statements to execute.")