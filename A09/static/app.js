"use strict";

const form = document.querySelector("#search-form");
const input = document.querySelector("#smiles");
const button = document.querySelector("#submit-button");
const statusMessage = document.querySelector("#status");
const resultSection = document.querySelector("#result");
const detailsList = document.querySelector("#compound-details");
const moleculeImage = document.querySelector("#molecule-image");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  resultSection.hidden = true;
  detailsList.replaceChildren();
  moleculeImage.removeAttribute("src");
  statusMessage.textContent = "Searching ChEMBL and generating the 3D image...";
  button.disabled = true;

  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ smiles: input.value.trim() }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "The search could not be completed.");
    }

    if (data.compound) {
      document.querySelector("#compound-title").textContent = "First matching compound";
      for (const [label, value] of Object.entries(data.compound)) {
        const term = document.createElement("dt");
        const description = document.createElement("dd");
        term.textContent = label;
        description.textContent = value;
        detailsList.append(term, description);
      }
    } else {
      document.querySelector("#compound-title").textContent =
        "No exact-structure match was found in ChEMBL.";
    }

    moleculeImage.src = data.image_url;
    resultSection.hidden = false;
    statusMessage.textContent = `Results for ${data.searched_smiles}`;
  } catch (error) {
    statusMessage.textContent = error.message || "The search failed. Please try again.";
  } finally {
    button.disabled = false;
  }
});
