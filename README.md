# NutriVision · Streamlit demo
Use a separate GitHub repository. Upload the extracted files and directories at the root, including ui/ and samples/. Deploy streamlit_app.py on Streamlit Community Cloud using Python 3.12, Linux x86-64. No secrets required. Model downloads require access to Hugging Face on first scan and first question. Do not commit the downloaded models.
 
The Streamlit component invokes the original Flask routes in-process. No second port is needed. Images and questions are processed on the server. Use non-sensitive photos. One shared lock serializes model requests. Answers are educational estimates. CPU, memory, or download limits can prevent cloud startup.
 
Smoke test: wait for Apple, upload samples/banana.jpg and ask “How much fiber is in this serving?” then “What about two?”.
