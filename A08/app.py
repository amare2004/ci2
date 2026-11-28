"""A small Flask app for looking up SMILES structures in ChEMBL."""

import argparse
import json
import logging
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from flask import Flask, current_app, render_template_string, request

app = Flask(__name__)

CHEMBL_SIMILARITY_URL = "https://www.ebi.ac.uk/chembl/api/data/similarity"
REQUEST_TIMEOUT_SECONDS = 20

PAGE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ChEMBL SMILES lookup</title>
    <style>
      body { font-family: sans-serif; line-height: 1.5; margin: 2rem auto;
             max-width: 48rem; padding: 0 1rem; color: #222; }
      input { box-sizing: border-box; max-width: 100%; padding: .5rem; width: 36rem; }
      button { cursor: pointer; margin-top: .5rem; padding: .5rem .8rem; }
      dt { font-weight: bold; margin-top: .7rem; }
      dd { margin-left: 0; overflow-wrap: anywhere; }
      .error { background: #fff0f0; border-left: .25rem solid #b00020;
               padding: .6rem .8rem; }
    </style>
  </head>
  <body>
    <h1>ChEMBL SMILES lookup</h1>
    <form method="post">
      <label for="smiles">Chemical structure (SMILES)</label><br>
      <input id="smiles" name="smiles" value="{{ smiles }}" required>
      <br><button type="submit">Search ChEMBL</button>
    </form>

    {% if error %}
      <p class="error" role="alert">{{ error }}</p>
    {% endif %}

    {% if compound %}
      <h2>First matching compound</h2>
      <dl>
        {% for label, value in compound %}
          <dt>{{ label }}</dt>
          <dd>{{ value }}</dd>
        {% endfor %}
      </dl>
    {% elif searched and not error %}
      <p>No matching compound was found in ChEMBL.</p>
    {% endif %}
  </body>
</html>
"""


class ChEMBLResponseError(Exception):
    """Raised when ChEMBL returns a response in an unexpected format."""


def fetch_compounds(smiles: str) -> list[dict]:
    """Fetch exact-structure matches using ChEMBL's 100% similarity endpoint."""
    # Encode the SMILES as one URL path segment (it may contain reserved characters).
    encoded_smiles = quote(smiles, safe="")
    url = f"{CHEMBL_SIMILARITY_URL}/{encoded_smiles}/100.json"
    api_request = Request(url, headers={"User-Agent": "A08-ChEMBL-SMILES-Lookup"})

    with urlopen(api_request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))

    compounds = payload.get("molecules") if isinstance(payload, dict) else None
    if not isinstance(compounds, list):
        raise ChEMBLResponseError("ChEMBL's response did not contain a molecule list.")
    if any(not isinstance(compound, dict) for compound in compounds):
        raise ChEMBLResponseError("ChEMBL returned a molecule in an unexpected format.")
    return compounds


def compound_details(compound: dict) -> list[tuple[str, str]]:
    """Select available compound fields for display."""
    structure = compound.get("molecule_structures") or {}
    properties = compound.get("molecule_properties") or {}
    if not isinstance(structure, dict) or not isinstance(properties, dict):
        raise ChEMBLResponseError("ChEMBL returned compound details in an unexpected format.")

    # Some properties may be absent, so only display values ChEMBL actually returned.
    fields = [
        ("ChEMBL ID", compound.get("molecule_chembl_id")),
        ("Preferred name", compound.get("pref_name")),
        ("Molecule type", compound.get("molecule_type")),
        ("Canonical SMILES", structure.get("canonical_smiles")),
        ("InChI key", structure.get("standard_inchi_key")),
        ("Molecular formula", properties.get("full_molformula")),
        ("Molecular weight", properties.get("full_mwt")),
        ("AlogP", properties.get("alogp")),
        ("Hydrogen-bond acceptors", properties.get("hba")),
        ("Hydrogen-bond donors", properties.get("hbd")),
        ("Maximum clinical phase", compound.get("max_phase")),
    ]
    return [(label, str(value)) for label, value in fields if value is not None and value != ""]


def lookup_page():
    """Render the search form and, for POST requests, its ChEMBL result."""
    smiles = ""
    searched = request.method == "POST"
    compound = None
    error = None

    if searched:
        smiles = request.form.get("smiles", "").strip()
        if not smiles:
            error = "Enter a SMILES structure to search."
        else:
            try:
                results = fetch_compounds(smiles)
                if results:
                    # The assignment asks to present the first compound in the result.
                    compound = compound_details(results[0])
            except HTTPError as exc:
                current_app.logger.warning("ChEMBL returned HTTP %s", exc.code)
                error = f"ChEMBL returned an HTTP error ({exc.code}). Please try again."
            except URLError:
                current_app.logger.exception("Could not connect to ChEMBL")
                error = "Could not connect to ChEMBL. Check your internet connection and try again."
            except TimeoutError:
                current_app.logger.exception("ChEMBL request timed out")
                error = "The ChEMBL request timed out. Please try again."
            except (json.JSONDecodeError, UnicodeDecodeError):
                current_app.logger.exception("ChEMBL returned invalid JSON")
                error = "ChEMBL returned data that could not be read. Please try again."
            except ChEMBLResponseError as exc:
                current_app.logger.exception("Unexpected response from ChEMBL")
                error = str(exc)

    return render_template_string(
        PAGE, smiles=smiles, searched=searched, compound=compound, error=error
    )


app.add_url_rule("/", view_func=lookup_page, methods=["GET", "POST"])


def main(argv: list[str] | None = None) -> None:
    """Start the Flask development server."""
    parser = argparse.ArgumentParser(description="Look up SMILES structures in ChEMBL.")
    parser.add_argument("--host", default="127.0.0.1", help="interface to listen on")
    parser.add_argument("--port", type=int, default=5000, help="port to listen on")
    args = parser.parse_args(argv)
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(sys.argv[1:])