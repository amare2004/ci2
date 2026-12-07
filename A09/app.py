"""Single-page Flask app for ChEMBL lookups and 3D molecule images."""

import argparse
import json
import logging
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from flask import Flask, jsonify, render_template, request, url_for

app = Flask(__name__)

CHEMBL_SIMILARITY_URL = "https://www.ebi.ac.uk/chembl/api/data/similarity"
REQUEST_TIMEOUT_SECONDS = 20
RENDER_TIMEOUT_SECONDS = 60
IMAGE_WIDTH = 900
IMAGE_HEIGHT = 700
MAX_SMILES_LENGTH = 2000


class ChEMBLResponseError(Exception):
    """Raised when ChEMBL returns data in an unexpected format."""


class MoleculeRenderError(Exception):
    """Raised when Open Babel or POV-Ray cannot create a molecule image."""


def fetch_compounds(smiles: str) -> list[dict]:
    """Return exact-structure matches from ChEMBL's similarity endpoint."""
    # Encode SMILES as one URL path segment because it contains reserved characters.
    encoded_smiles = quote(smiles, safe="")
    url = f"{CHEMBL_SIMILARITY_URL}/{encoded_smiles}/100.json"
    api_request = Request(url, headers={"User-Agent": "A09-ChEMBL-SMILES-Lookup"})

    with urlopen(api_request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        payload = json.loads(response.read().decode("utf-8"))

    compounds = payload.get("molecules") if isinstance(payload, dict) else None
    if not isinstance(compounds, list):
        raise ChEMBLResponseError("ChEMBL's response did not contain a molecule list.")
    if any(not isinstance(compound, dict) for compound in compounds):
        raise ChEMBLResponseError("ChEMBL returned a molecule in an unexpected format.")
    return compounds


def compound_details(compound: dict) -> dict[str, str]:
    """Select the available fields of a ChEMBL molecule for the browser."""
    structure = compound.get("molecule_structures") or {}
    properties = compound.get("molecule_properties") or {}
    if not isinstance(structure, dict) or not isinstance(properties, dict):
        raise ChEMBLResponseError("ChEMBL returned compound details in an unexpected format.")

    fields = {
        "ChEMBL ID": compound.get("molecule_chembl_id"),
        "Preferred name": compound.get("pref_name"),
        "Molecule type": compound.get("molecule_type"),
        "Canonical SMILES": structure.get("canonical_smiles"),
        "InChI key": structure.get("standard_inchi_key"),
        "Molecular formula": properties.get("full_molformula"),
        "Molecular weight": properties.get("full_mwt"),
        "AlogP": properties.get("alogp"),
        "Hydrogen-bond acceptors": properties.get("hba"),
        "Hydrogen-bond donors": properties.get("hbd"),
        "Maximum clinical phase": compound.get("max_phase"),
    }
    # Leave out properties that ChEMBL did not provide for this molecule.
    return {
        label: str(value)
        for label, value in fields.items()
        if value is not None and value != ""
    }


def _run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess:
    """Run a chemistry utility and report its diagnostics if it fails."""
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=RENDER_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError as exc:
        raise MoleculeRenderError(
            f"Required command was not found: {command[0]}. Install Open Babel and POV-Ray."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise MoleculeRenderError(f"{command[0]} timed out while processing the molecule.") from exc

    if result.returncode != 0:
        diagnostic = (result.stderr or result.stdout).strip()
        raise MoleculeRenderError(
            f"{command[0]} failed to process the molecule."
            + (f" Details: {diagnostic[-1000:]}" if diagnostic else "")
        )
    return result


def create_molecule_image(smiles: str) -> str:
    """Generate a 3D PNG in the app's static directory and return its URL."""
    app_root = Path(__file__).resolve().parent
    include_file = app_root / "babel_povray3.inc"
    if not include_file.is_file():
        raise MoleculeRenderError("The bundled babel_povray3.inc support file is missing.")

    image_directory = Path(app.static_folder) / "generated"
    image_directory.mkdir(parents=True, exist_ok=True)
    # Unique names prevent concurrent searches from replacing each other's images.
    image_name = f"molecule-{uuid.uuid4().hex}.png"

    with tempfile.TemporaryDirectory(prefix="a09-molecule-") as temporary_directory:
        work_directory = Path(temporary_directory)
        smiles_file = work_directory / "molecule.smi"
        pov_file = work_directory / "molecule.pov"
        smiles_file.write_text(smiles + "\n", encoding="utf-8")
        # POV-Ray resolves this Open Babel include relative to its working directory.
        shutil.copyfile(include_file, work_directory / include_file.name)

        _run_command(
            [
                "obabel",
                "-ismi",
                str(smiles_file),
                "-opov",
                "--gen3D",
                "-O",
                str(pov_file),
            ],
            cwd=work_directory,
        )
        if not pov_file.is_file() or pov_file.stat().st_size == 0:
            raise MoleculeRenderError("Open Babel did not produce a POV-Ray scene.")

        image_path = image_directory / image_name
        _run_command(
            [
                "povray",
                f"+I{pov_file}",
                f"+O{image_path}",
                f"+W{IMAGE_WIDTH}",
                f"+H{IMAGE_HEIGHT}",
                "+FN",
                "+A",
                "-D",
            ],
            cwd=work_directory,
        )

    if not image_path.is_file() or image_path.stat().st_size == 0:
        raise MoleculeRenderError("POV-Ray did not produce a PNG image.")
    return url_for("static", filename=f"generated/{image_name}")


@app.get("/")
def home():
    """Serve the only HTML page; all lookups happen asynchronously."""
    return render_template("index.html")


@app.post("/api/search")
def search():
    """Look up a SMILES and return ChEMBL data and its generated image URL."""
    if not request.is_json:
        return jsonify(error="Send the SMILES in a JSON request body."), 415

    payload = request.get_json(silent=True)
    smiles = payload.get("smiles") if isinstance(payload, dict) else None
    if not isinstance(smiles, str) or not smiles.strip():
        return jsonify(error="Enter a SMILES structure to search."), 400
    smiles = smiles.strip()
    if "\n" in smiles or "\r" in smiles or len(smiles) > MAX_SMILES_LENGTH:
        return jsonify(error="Enter a single SMILES line no longer than 2000 characters."), 400

    try:
        compounds = fetch_compounds(smiles)
        image_url = create_molecule_image(smiles)
        # Keep the 3D image available even when ChEMBL has no exact match.
        return jsonify(
            compound=compound_details(compounds[0]) if compounds else None,
            image_url=image_url,
            searched_smiles=smiles,
        )
    except HTTPError as exc:
        app.logger.warning("ChEMBL returned HTTP %s", exc.code)
        return jsonify(error=f"ChEMBL returned an HTTP error ({exc.code}). Please try again."), 502
    except URLError:
        app.logger.exception("Could not connect to ChEMBL")
        return jsonify(error="Could not connect to ChEMBL. Check your connection and try again."), 502
    except TimeoutError:
        app.logger.exception("ChEMBL request timed out")
        return jsonify(error="The ChEMBL request timed out. Please try again."), 504
    except (json.JSONDecodeError, UnicodeDecodeError):
        app.logger.exception("ChEMBL returned invalid JSON")
        return jsonify(error="ChEMBL returned data that could not be read."), 502
    except (ChEMBLResponseError, MoleculeRenderError) as exc:
        app.logger.warning("Could not complete molecule lookup: %s", exc)
        return jsonify(error=str(exc)), 502


def main(argv: list[str] | None = None) -> None:
    """Start the Flask development server."""
    parser = argparse.ArgumentParser(description="Run the A09 chemistry web app.")
    parser.add_argument("--host", default="127.0.0.1", help="interface to listen on")
    parser.add_argument("--port", type=int, default=5000, help="port to listen on")
    args = parser.parse_args(argv)
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main(sys.argv[1:])
