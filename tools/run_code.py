
import subprocess
from langchain_core.tools import tool
from dotenv import load_dotenv
import os

load_dotenv()


def strip_code_fences(code: str) -> str:
    code = code.strip()
    # Remove ```python ... ``` or ``` ... ```
    if code.startswith("```"):
        # remove first line (```python or ```)
        code = code.split("\n", 1)[1]
    if code.endswith("```"):
        code = code.rsplit("\n", 1)[0]
    return code.strip()

@tool
def run_code(code: str) -> dict:
    """
    Executes a Python code 
    This tool:
      1. Takes in python code as input
      3. Writes code into a temporary .py file
      4. Executes the file
      5. Returns its output

    Parameters
    ----------
    code : str
        Python source code to execute.

    Returns
    -------
    dict
        {
            "stdout": <program output>,
            "stderr": <errors if any>,
            "return_code": <exit code>
        }
    """
    try: 
        filename = "runner.py"
        os.makedirs("LLMFiles", exist_ok=True)
        with open(os.path.join("LLMFiles", filename), "w") as f:
            f.write(code)

        # Debug: Check if token exists
        if "GITHUB_TOKEN" in os.environ:
            print("DEBUG: GITHUB_TOKEN is present in environment.")
        else:
            print("DEBUG: GITHUB_TOKEN is MISSING.")

        proc = subprocess.Popen(
            ["uv", "run", filename],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd="LLMFiles",
            env=os.environ.copy() # Explicitly pass environment
        )
        stdout, stderr = proc.communicate()
        if len(stdout) >= 10000:
            return stdout[:10000] + "...truncated due to large size"
        if len(stderr) >= 10000:
            return stderr[:10000] + "...truncated due to large size"
        # --- Step 4: Return everything ---
        return {
            "stdout": stdout,
            "stderr": stderr,
            "return_code": proc.returncode
        }
    except Exception as e:
        return {
            "stdout": "",
            "stderr": str(e),
            "return_code": -1
        }