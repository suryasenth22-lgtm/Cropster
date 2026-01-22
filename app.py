import streamlit as st
import google.generativeai as genai
import pandas as pd
import altair as alt
import os

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set page configuration
st.set_page_config(
    page_title="Cropster - Smart Crop Recommendations",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium feel
st.markdown("""
<style>
    .stApp {
        background-color: #f0f2f6;
        color: #000000;
    }
    .main-header {
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
        color: #2c3e50;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        color: white;
        background-color: #27ae60;
        border-radius: 5px;
        border: none;
        padding: 0.5rem 2rem;
        font-size: 1.2rem;
    }
    .stButton>button:hover {
        background-color: #219150;
    }
    /* Force text color for other standard Streamlit elements if needed */
    h1, h2, h3, h4, h5, h6, p, label, .stMarkdown {
        color: #000000 !important;
    }
    .stTextInput>div>div>input {
        color: #000000;
        background-color: #ffffff;
    }
    .stNumberInput>div>div>input {
        color: #000000;
    }
    .stSelectbox>div>div>div {
        color: #000000;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar for configuration
with st.sidebar:
    st.header("Configuration")
    
    # Check for env var
    env_api_key = os.getenv("GOOGLE_API_KEY")
    
    if env_api_key and env_api_key != "YOUR_API_KEY_HERE":
        st.success("API Key loaded from .env file")
        api_key = env_api_key
    else:
        api_key = st.text_input("Enter Gemini API Key", type="password", help="Get your key from Google AI Studio")
    
    if api_key:
        # Configure genai with the key
        genai.configure(api_key=api_key)
        if not env_api_key or env_api_key == "YOUR_API_KEY_HERE":
             st.success("API Key configured!")
    else:
        st.warning("Please enter your API Key to proceed.")

# Main content
st.markdown("<h1 class='main-header'>🌱 Cropster: AI-Powered Crop Recommendation</h1>", unsafe_allow_html=True)
st.write("Enter the soil and environmental parameters below to get the best crop recommendations for your land.")

# Input Form
with st.form("crop_input_form"):
    col1, col2 = st.columns(2)
    
    with col1:
        nitrogen = st.number_input("Nitrogen (N)", min_value=0, max_value=300, value=50, help="Nitrogen content in soil")
        phosphorus = st.number_input("Phosphorus (P) - Note: User requested Potassium, checking if P is needed too, assumed generic NPK but will stick to prompt reqs if distinct", min_value=0, max_value=300, value=50) # Prompt said Nitrogen, Potassium. User usually means NPK. I will stick to User prompt: Nitrogen, Potassium.
        potassium = st.number_input("Potassium (K)", min_value=0, max_value=300, value=50)
        ph = st.number_input("Soil pH", min_value=0.0, max_value=14.0, value=7.0, step=0.1)
        
    with col2:
        temperature = st.number_input("Temperature (°C)", min_value=-10.0, max_value=60.0, value=25.0, step=0.1)
        humidity = st.number_input("Humidity (%)", min_value=0.0, max_value=100.0, value=70.0, step=0.1)
        rainfall = st.number_input("Annual Rainfall (mm)", min_value=0.0, max_value=5000.0, value=1000.0)
        soil_type = st.selectbox("Soil Type", ["Clay", "Sandy", "Loamy", "Silt", "Peaty", "Chalky", "Black", "Red", "Laterite"])

    submit_button = st.form_submit_button("Get Recommendations")

if submit_button:
    if not api_key:
        st.error("Please provide a valid Gemini API Key in the sidebar.")
    else:
        with st.spinner("Analyzing soil data with Gemini AI..."):
            try:
                # Construct the prompt
                prompt = f"""
                Act as an agricultural expert. Based on the following soil and environmental conditions, recommend the top 5 most suitable Indian crops to grow.
                
                Conditions:
                - Nitrogen: {nitrogen}
                - Phosphorus: {phosphorus}
                - Potassium: {potassium}
                - pH: {ph}
                - Temperature: {temperature}°C
                - Humidity: {humidity}%
                - Rainfall: {rainfall} mm
                - Soil Type: {soil_type}
                
                For each crop, provide:
                1. Crop Name
                2. Suitability Score (0-100) estimated based on how well the conditions match.
                3. Maintenance Tips (brief bullet points).
                4. Growing Conditions (brief summary of ideal conditions).
                
                Return the output STRICTLY as a JSON list of objects with keys: "crop_name", "suitability_score", "maintenance", "conditions".
                Do not include any markdown formatting (like ```json) in the response, just the raw JSON string.
                """
                
                model = genai.GenerativeModel('gemini-2.5-flash')
                response = model.generate_content(prompt)
                
                # Parse JSON
                import json
                try:
                    text_response = response.text.strip()
                    # Clean up potential markdown code blocks if Gemini adds them despite instructions
                    if text_response.startswith("```json"):
                        text_response = text_response[7:-3].strip()
                    elif text_response.startswith("```"):
                        text_response = text_response[3:-3].strip()
                        
                    crops_data = json.loads(text_response)
                    
                    # Display Results
                    st.success("Analysis Complete! Here are your top 5 crops:")
                    
                    # Create DataFrame for Graph
                    df = pd.DataFrame(crops_data)
                    
                    # Display Graph
                    st.subheader("Suitability Overview")
                    chart = alt.Chart(df).mark_bar().encode(
                        x=alt.X('crop_name', sort='-y', title='Crop'),
                        y=alt.Y('suitability_score', title='Suitability Score (0-100)'),
                        color=alt.Color('suitability_score', scale=alt.Scale(scheme='greens'), legend=None),
                        tooltip=['crop_name', 'suitability_score']
                    ).properties(
                        height=400
                    )
                    st.altair_chart(chart, use_container_width=True)
                    
                    # Display Details
                    st.subheader("Detailed Recommendations")
                    for crop in crops_data:
                        with st.expander(f"**{crop['crop_name']}** (Score: {crop['suitability_score']}/100)", expanded=True):
                            col_a, col_b = st.columns(2)
                            with col_a:
                                st.markdown("### 🌱 Growing Conditions")
                                st.write(crop['conditions'])
                            with col_b:
                                st.markdown("### 🛠 Maintenance")
                                if isinstance(crop['maintenance'], list):
                                    for tip in crop['maintenance']:
                                        st.write(f"- {tip}")
                                else:
                                    st.write(crop['maintenance'])
                                    
                except json.JSONDecodeError:
                    st.error("Failed to parse the response from Gemini. The AI might provide a non-JSON response. Please try again.")
                    with st.expander("Raw Response for Debugging"):
                        st.write(response.text)
                        
            except Exception as e:
                st.error(f"An error occurred: {e}")

        
