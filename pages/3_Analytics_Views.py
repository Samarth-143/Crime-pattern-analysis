import streamlit as st
import plotly.express as px
from utils import get_all_records

def app():
    st.title("📈 Crime Analytics Dashboard")
    st.write("Access and analyze crime data through specialized analytical views")

    # Available analytics views with descriptions
    views = {
        'Crime Hotspots': {
            'table': 'v_crime_hotspots',
            'description': 'Analyze areas with high crime rates and identify patterns in crime locations.'
        },
        'Crime Statistics': {
            'table': 'v_crime_statistics',
            'description': 'Overview of crime rates, solved cases, and clearance rates.'
        },
        'Officer Performance': {
            'table': 'v_officer_performance',
            'description': 'Track and analyze officer performance metrics and case resolution.'
        },
        'Serial Criminals': {
            'table': 'v_serial_criminals',
            'description': 'Identify and track repeat offenders and their criminal patterns.'
        }
    }

    # View selection
    selected_view = st.sidebar.selectbox("Select Analytics View", list(views.keys()))
    st.header(selected_view)
    st.info(views[selected_view]['description'])

    # Get data from the selected view
    df = get_all_records(views[selected_view]['table'])
    
    # Add refresh button
    if st.button("🔄 Refresh Data"):
        st.experimental_rerun()

    # Display the data with improved layout
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader("Data Analysis")
        st.dataframe(df, use_container_width=True)
    
    with col2:
        st.subheader("Quick Stats")
        st.metric("Total Records", len(df))
        if 'priority_level' in df.columns:
            high_priority = len(df[df['priority_level'] == 'HIGH PRIORITY'])
            st.metric("High Priority Cases", high_priority)
        if 'total_crimes' in df.columns:
            st.metric("Total Crimes", df['total_crimes'].sum())
    
    st.markdown("---")
    st.subheader("Visualizations")
    
    # Create visualizations based on the view
    if selected_view == 'Crime Hotspots':
        if 'latitude' in df.columns and 'longitude' in df.columns:
            st.subheader("Crime Locations Map")
            st.map(df)

        if 'location' in df.columns and 'crime_count' in df.columns:
            fig = px.bar(df, x='location', y='crime_count', title='Crimes by Location')
            st.plotly_chart(fig)

    elif selected_view == 'Crime Statistics':
        if 'crime_type' in df.columns and 'count' in df.columns:
            fig = px.pie(df, names='crime_type', values='count', title='Crime Distribution')
            st.plotly_chart(fig)

    elif selected_view == 'Officer Performance':
        if 'officer_name' in df.columns and 'cases_solved' in df.columns:
            fig = px.bar(df, x='officer_name', y='cases_solved', 
                        title='Cases Solved by Officers')
            st.plotly_chart(fig)

    elif selected_view == 'Serial Criminals':
        if 'criminal_name' in df.columns and 'crime_count' in df.columns:
            fig = px.bar(df, x='criminal_name', y='crime_count',
                        title='Repeat Offenders')
            st.plotly_chart(fig)

    elif selected_view == 'Unresolved Cases':
        if 'date_reported' in df.columns and 'crime_type' in df.columns:
            st.subheader("Unresolved Cases Timeline")
            fig = px.timeline(df, x_start='date_reported', x_end='date_reported',
                            y='crime_type', title='Unresolved Cases by Type')
            st.plotly_chart(fig)

    # Export option
    if not df.empty:
        csv = df.to_csv(index=False)
        st.download_button(
            "Download Data as CSV",
            csv,
            f"{views[selected_view]}.csv",
            "text/csv"
        )