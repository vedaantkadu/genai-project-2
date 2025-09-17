# end to end text to sql llm app along with querying SQL database using Gemini Pro
from dotenv import load_dotenv
load_dotenv()
import os
import sqlite3
import re
import streamlit as st
import google.generativeai as genai

# configure api key
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

# function to clean the SQL response from the model
def clean_sql_response(response):
    # Remove markdown code blocks if present
    response = re.sub(r'```sql\n?', '', response)
    response = re.sub(r'```\n?', '', response)
    
    # Remove the word SQL if it appears at the beginning
    response = re.sub(r'^(SQL|sql):?\s*', '', response)
    
    # Remove any leading/trailing whitespace
    response = response.strip()
    
    return response

# function to load gemini pro model and provide sql query based on prompt
def get_sql_query(question, prompt):
    try:
        model = genai.GenerativeModel('models/gemini-2.5-flash')
        response = model.generate_content(f"{prompt}\n\nQuestion: {question}")
        cleaned_response = clean_sql_response(response.text)
        return cleaned_response
    except Exception as e:
        st.error(f"Error generating SQL query: {e}")
        return None

# function to retrieve query from sql database
def execute_query(query, db):
    try:
        conn = sqlite3.connect(db)
        cur = conn.cursor()
        cur.execute(query)
        results = cur.fetchall()
        conn.close()
        return results
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return None
    except Exception as e:
        st.error(f"Error executing query: {e}")
        return None

# define your prompt
prompt = """
You are an expert in converting English question to SQL query!
The SQL database has the name STUDENT and has the following columns - NAME, CLASS, SECTION, MARKS

For example,
Example 1 - How many students are there?
The SQL command will be something like this SELECT COUNT(*) FROM STUDENT;

Example 2 - Tell me the marks of Chaitanya
The SQL command will be something like this SELECT MARKS FROM STUDENT WHERE NAME = 'Chaitanya';

Important instructions:
1. The SQL code should not have ``` in beginning or end
2. The output should not include the word SQL
3. Return only the SQL query, no additional text
4. Always use uppercase for SQL keywords (SELECT, FROM, WHERE, etc.)
"""

# Initialize the database with some sample data
def init_database():
    conn = sqlite3.connect('student.db')
    cur = conn.cursor()
    
    # Create table if it doesn't exist
    cur.execute('''
        CREATE TABLE IF NOT EXISTS STUDENT (
            NAME TEXT,
            CLASS TEXT,
            SECTION TEXT,
            MARKS INTEGER
        )
    ''')
    
    # Check if table is empty and insert sample data
    cur.execute("SELECT COUNT(*) FROM STUDENT")
    if cur.fetchone()[0] == 0:
        sample_data = [
            ('Chaitanya', '10', 'A', 85),
            ('Rahul', '10', 'B', 92),
            ('Priya', '9', 'A', 78),
            ('Amit', '11', 'C', 88),
            ('Sneha', '10', 'A', 95)
        ]
        cur.executemany("INSERT INTO STUDENT VALUES (?, ?, ?, ?)", sample_data)
        conn.commit()
    
    conn.close()

# Initialize the database
init_database()

# streamlit app
st.set_page_config(page_title="I can retrieve any SQL query")
st.header("Gemini App To Retrieve Any SQL Query")

question = st.text_input("Input: ", key="input")
submit = st.button("Ask the question")

# if submit is clicked
if submit:
    if question:
        with st.spinner("Generating SQL query..."):
            sql_query = get_sql_query(question, prompt)
            
        if sql_query:
            st.subheader("Generated SQL Query:")
            st.code(sql_query, language='sql')
            
            with st.spinner("Executing query..."):
                results = execute_query(sql_query, "student.db")
                
            if results is not None:
                st.subheader("Results:")
                if results:
                    # Display as table for better readability
                    st.table(results)
                else:
                    st.info("No results found for this query.")
    else:
        st.warning("Please enter a question.")