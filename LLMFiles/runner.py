import json
import requests

# Load the JSON file
with open('gh-tree.json') as f:
    data = json.load(f)

# Extracting values
owner = data['owner']
repo = data['repo']
sha = data['sha']
path_prefix = data['pathPrefix']

# GitHub API endpoint
github_url = f'https://api.github.com/repos/{owner}/{repo}/git/trees/{sha}?recursive=1'

# Make a GET request to the API
response = requests.get(github_url)

# Check if the request was successful
if response.status_code == 200:
    tree_data = response.json()
    # Count .md files under pathPrefix
    md_files_count = sum(1 for item in tree_data['tree'] if item['path'].startswith(path_prefix) and item['path'].endswith('.md'))
else:
    md_files_count = 0

# Calculate offset
email_length = len('21f2000516@ds.study.iitm.ac.in')
offset = email_length % 2

# Final answer
final_answer = md_files_count + offset

final_answer