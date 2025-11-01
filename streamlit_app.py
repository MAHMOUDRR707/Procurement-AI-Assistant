"""
Streamlit Chat Interface for Procurement AI Assistant
Provides a conversational interface for querying procurement data.
"""
import streamlit as st
from src.agent.router import plan, execute
from src.config import load_settings
from src.db import client

# Page configuration
st.set_page_config(
    page_title="Procurement AI Assistant",
    page_icon="📊",
    layout="wide"
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "settings_loaded" not in st.session_state:
    try:
        st.session_state.settings = load_settings()
        st.session_state.settings_loaded = True
        # Test MongoDB connection
        st.session_state.db_connected = client.server_info() is not None
    except Exception as e:
        st.session_state.settings_loaded = False
        st.session_state.db_error = str(e)

# Title and description
st.title("📊 Procurement AI Assistant")
st.markdown("""
Ask questions about California procurement data in natural language. 
I can help you find information about orders, spending, vendors, and line items.
""")

# Sidebar with info and settings
with st.sidebar:
    st.header("ℹ️ About")
    st.markdown("""
    This AI assistant can answer questions about procurement data:
    
    - **Total orders** in a specific time period
    - **Highest spending quarter** in a fiscal year
    - **Most frequently ordered** line items
    - **Top vendor spending** in a date range
    
    Try asking questions like:
    - "How many orders in July 2022?"
    - "Which quarter had the highest spending in 2021?"
    - "Show me the top 5 most frequent line items"
    - "What were the top 10 vendors by spending in 2022?"
    """)
    
    st.divider()
    st.header("🔧 Status")
    if st.session_state.get("settings_loaded", False):
        st.success(" Configuration loaded")
        if st.session_state.get("db_connected", False):
            st.success(" Database connected")
        else:
            st.error(" Database connection failed")
    else:
        st.error(f" Configuration error: {st.session_state.get('db_error', 'Unknown error')}")
    
    if st.button("🔄 Clear Chat History"):
        st.session_state.messages = []
        st.rerun()

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("plan"):
            with st.expander("🔍 View Query Plan"):
                st.json(message["plan"])

# Chat input
if prompt := st.chat_input("Ask a question about procurement data..."):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Generate response
    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                # Plan the query
                plan_result = plan(prompt)
                
                # Execute the query
                response = execute(plan_result)
                
                # Display response
                st.markdown(response)
                
                # Add assistant response to chat history
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": response,
                    "plan": plan_result
                })
                
            except Exception as e:
                error_msg = f"Sorry, I encountered an error: {str(e)}"
                st.error(error_msg)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_msg
                })

