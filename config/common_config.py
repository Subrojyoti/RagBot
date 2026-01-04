from pathlib import Path
from dotenv import load_dotenv
import os
load_dotenv(override=True)

options = dict()

options["gemini_api_key"] = os.getenv("GEMINI_API_KEY")

# Check if gemini_api_key is properly set
if not options["gemini_api_key"]:
    print("WARNING: GEMINI_API_KEY environment variable is not set.")
    print("Please set GEMINI_API_KEY in your environment or .env file.")
options["data_dir"] = Path(os.getcwd()) / "data"
if not os.path.exists(options["data_dir"]):
    os.mkdir(options["data_dir"])
options["WORKING_DIR"] = f"{options['data_dir']}/rag_storage"
if not os.path.exists(options["WORKING_DIR"]):
    os.mkdir(options["WORKING_DIR"])