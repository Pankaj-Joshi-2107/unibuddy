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
│   ├── pdf_to_text.py    # Read PDF pages into text
│   ├── chunk_text.py     # Split text and keep page numbers
│   ├── embed_chunks.py   # Turn chunks into vectors
│   └── store_vectors.py  # Save vectors in a local database
├── requirements.txt      # Python libraries this project needs
├── .env.example          # Safe template for the API key setting
├── .gitignore            # Keeps secrets and course files out of Git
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

## Day 3 milestone: create embeddings

An embedding is a list of numbers that represents the meaning of a text chunk. UniBuddy will later compare a question's vector to the chunk vectors to find related content.

```text
5 page-aware chunks → OpenAI Embeddings API → 5 numerical vectors + original page metadata
```

The code uses the `text-embedding-3-small` model from the roadmap. Its default output has 1,536 numbers per input. The returned vectors are saved beside each chunk in `data/course.chunks.embeddings.json`.

### Keep your API key private

The OpenAI Python library reads `OPENAI_API_KEY` from the environment. For this project, `python-dotenv` loads that setting from a local `.env` file. The `.env` file is ignored by Git; `.env.example` is only a template. Never put a real key in Python code, Git, or this chat.

1. Create your API key in the [OpenAI API keys page](https://platform.openai.com/api-keys).
2. In PowerShell, copy the template: `Copy-Item .env.example .env`.
3. Open `.env` in a text editor and replace the example value with your key.
4. Install the added libraries: `python -m pip install -r requirements.txt`.
5. Run the embedder: `python src\embed_chunks.py data\course.chunks.json`.

Running this command sends the chunk text to OpenAI's API. Use a document you are allowed to share with the service. API usage is billed by input tokens; the script prints the token count returned by the API.

### Run embeddings locally

If the API reports that the account has no credits, use the local model instead. FastEmbed runs an embedding model on this computer; it needs no OpenAI key or API credits. It downloads its model the first time and then creates 384-number vectors on the CPU.

```powershell
python -m pip install -r requirements-local.txt
python src\embed_chunks.py data\course.chunks.json --provider local
```

The local run saves vectors to the same `.embeddings.json` output format. Local and OpenAI vectors have different dimensions and must not be mixed in one similarity search. The project records the provider and model in the output file for this reason.

FastEmbed supports Python 3.13 and provides a CPU-based embedding option. Read its [official quickstart](https://github.com/qdrant/fastembed#-quickstart) for details.

## Day 4 milestone: store vectors in Chroma

Chroma is a local vector database. It stores a chunk's vector beside its text and page metadata so a later search can return the text and citation together. We reuse the local FastEmbed vectors; Chroma does not create new embeddings in this step.

```text
vectors + text + page details → Chroma collection → saved in data/chroma_db/
```

Install Chroma if it is not installed yet, then store the embeddings:

```powershell
python -m pip install -r requirements-local.txt
python src\store_vectors.py data\course.chunks.embeddings.json
```

The script uses `upsert`, so running it again updates the same chunk IDs instead of duplicating them. It also keeps a single embedding model in the collection; vectors from different models have different dimensions and should be stored separately. The database stays local in `data/chroma_db/`, which Git ignores.

Chroma's [Python usage guide](https://docs.trychroma.com/docs/overview/getting-started) documents persistent local storage and adding existing embeddings, documents, IDs, and metadata.

## Official reference

- [PyMuPDF installation](https://pymupdf.readthedocs.io/en/latest/installation.html)
- [PyMuPDF text extraction](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)
- [OpenAI API quickstart](https://developers.openai.com/api/docs/quickstart)
- [OpenAI embeddings guide](https://developers.openai.com/api/docs/guides/embeddings)
