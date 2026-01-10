import subprocess
import sys
import os

# Make sure the path is correct
streamlit_script = os.path.join(os.path.dirname(__file__), 'chatbot2.py')

# Run the Streamlit app
subprocess.run([sys.executable, "-m", "streamlit", "run", streamlit_script])
