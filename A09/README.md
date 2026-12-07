# A09
This script uses Flask to keep the search and results on one page and JavaScript to send the entered SMILES to a Flask JSON endpoint. The server retrieves the first exact-structure match from ChEMBL, uses Open Babel to create a 3D POV-Ray scene, renders a PNG image, and returns the compound data and image URL as JSON.

## How to run the script
Clone the repository from GitHub and go to the correct directory.
```bash
git clone git@github.com:amare2004/ci2.git
cd ci2/A09
```
Create and activate a virtual environment and then install the required package from the file; requirements.txt
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Install system applications
Make sure that Open Babel and POV-Ray are installed
```bash
sudo apt update
sudo apt install python3-venv openbabel povray
```

## Run and use the app

Start the Flask development server:

```bash
python app.py
```

The script activates the server and prints the address to the webpage, `http://127.0.0.1:5000`. Open this webpage in a browser and keep the server running in the terminal. 

Enter a SMILES code and click Search. The following SMILES code for edetic acid can be used.

```text
C(C(=O)O)N(CCN(CC(=O)O)CC(=O)O)CC(=O)O
```

The page should display the information about edetic acid and its structure.
