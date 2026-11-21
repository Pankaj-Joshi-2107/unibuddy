# UniBuddy — Smart Librarian

UniBuddy will grow into a question-answering assistant for course PDFs. We are building it a feature at a time and learning each concept when the project needs it.

## Day 1 milestone: PDF to text

Today the program takes a PDF, extracts selectable text page by page, and saves a `.txt` file beside the PDF. Page labels keep the source page visible for later citations.

```text
PDF file → PyMuPDF reads each page → extracted text → TXT file
```

This first milestone does not use an LLM or answer questions yet. A scanned PDF may contain page images instead of selectable text, so this version will report that it found no text. We can add OCR when we reach that feature.

## Project layout

```text
unibuddy/
├── data/                 # Put a practice PDF here
├── src/
│   └── pdf_to_text.py    # The first small program
├── requirements.txt      # Python libraries this project needs
├── .gitignore            # Keeps the virtual environment and PDFs out of Git
└── LEARNING_LOG.md       # Record what you learn after each session
```

## Set up on Windows PowerShell

Run these commands from this project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The virtual environment (`.venv`) is a private box for this project's Python libraries. It prevents this project’s dependencies from mixing with other Python projects on your computer.

If PowerShell blocks activation, you can use the environment's Python directly instead:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the PDF reader

Copy a text-based PDF into `data/`, for example `data/course.pdf`, then run:

```powershell
python src\pdf_to_text.py data\course.pdf
```

The program creates `data/course.txt`. You can also pass a full path to a PDF instead of putting it in `data/`.

If you did not activate the environment, use its Python explicitly:

```powershell
.\.venv\Scripts\python.exe src\pdf_to_text.py data\course.pdf
```

## Concepts used today

- **Path:** the address of a file on your computer.
- **Library:** code someone else wrote that our program can use. PyMuPDF does the PDF-specific reading.
- **Function:** a named set of steps. `extract_pdf_text` receives a file path and gives text back.
- **Loop:** `for page in document` repeats the extraction steps once for each page.
- **UTF-8:** a common way to save text so characters from different languages are preserved.
- **Git:** a history of project changes. The local repository is set up for this project; your first commit is part of the Day 1 practice.

## Day 2 milestone: page-aware chunks

Question answering systems work with smaller pieces of a document. This program splits each page's extracted text into chunks of up to 500 characters, with 50 characters repeated between neighboring chunks on the same page. Keeping the page number with each chunk will let UniBuddy cite its source later.

```text
course.txt → page sections → overlapping chunks + page number → course.chunks.json
```

Run it after the Day 1 PDF reader:

```powershell
python src\chunk_text.py data\course.txt
```

The result is `data/course.chunks.json`. To experiment with smaller chunks and no overlap:

```powershell
python src\chunk_text.py data\course.txt --chunk-size 300 --overlap 0
```

The output is JSON: a familiar text format that stores a list of objects. Each object has the page number, its chunk number on that page, and the chunk text. JSON is useful here because the text stays connected to its citation information.

The 500 and 50 settings are character counts for this learning milestone. Real language models count tokens, and later we can compare this simple splitter with the roadmap's `RecursiveCharacterTextSplitter`.

## Official reference

- [PyMuPDF installation](https://pymupdf.readthedocs.io/en/latest/installation.html)
- [PyMuPDF text extraction](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)
