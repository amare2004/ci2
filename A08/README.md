# A08 - Number 10
This script creates a Flask web app that can extract and present chemical data from ChEMBL from SMILES codes for specific molecules.

## How to run the script
Clone the repository from GitHub and go to the correct directory.
```bash
git clone git@github.com:amare2004/ci2.git
cd ci2/A08
```
Create and activate a virtual environment and then install the required package from the file; requirements.txt
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## Run the script
To run the script write.
```bash
python3 app.py
```
The script activates the server and prints the address to the webpage - http://127.0.0.1:5000. Open this webpage in a browser and keep the server running in the terminal.

Enter a SMILES code and click Search ChEMBL. The SMILES code for edetic acid - C(C(=O)O)N(CCN(CC(=O)O)CC(=O)O)CC(=O)O can be used to test the website. The page should display:

First matching compound
ChEMBL ID
CHEMBL858
Preferred name
EDETIC ACID
Molecule type
Small molecule
Canonical SMILES
O=C(O)CN(CCN(CC(=O)O)CC(=O)O)CC(=O)O
InChI key
KCXVZYZYPLLWCC-UHFFFAOYSA-N
Molecular formula
C10H16N2O8
Molecular weight
292.24
AlogP
-2.07
Hydrogen-bond acceptors
6
Hydrogen-bond donors
4
Maximum clinical phase
3.0