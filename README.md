# nb2pdf Agent

An AI-powered agent that converts any Jupyter Notebook (.ipynb) file into a professionally formatted PDF report automatically.

---

## What It Does

- Reads any `.ipynb` Jupyter Notebook file
- Extracts markdown cells, code cells, and outputs
- Converts markdown to formatted headings, bold text, and lists
- Displays Python code in styled grey code blocks
- Shows cell outputs in styled output blocks
- Handles errors with red error blocks
- Embeds images and charts from notebook outputs
- Generates a single professional PDF with:
  - Title page
  - Table of Contents
  - Header on every page
  - Page numbers at the bottom

---

## Requirements

Make sure you have Python installed, then run:
```
pip install reportlab mistune pygments nbformat
```

Or if you are using uv:
```
uv add reportlab mistune pygments nbformat
```

---

## How To Run
```
python nb2pdf_agent.py your_notebook.ipynb output.pdf
```

### Example
```
python nb2pdf_agent.py sample.ipynb sample_output.pdf
```

---

## Project Structure
```
nb2pdf_agent/
│
├── nb2pdf_agent.py       # Main agent script
├── README.md             # Setup instructions and usage
└── sample_output.pdf     # Demo PDF generated from sample notebook
```

---

## Output

The generated PDF includes:

- Clean title page with notebook name and date
- Table of contents built from markdown headings
- Formatted markdown text with proper headings and lists
- Syntax highlighted Python code in grey boxes
- Output blocks in blue styled boxes
- Error tracebacks in red styled boxes
- Charts and images embedded directly in the PDF
- Page numbers and header on every page