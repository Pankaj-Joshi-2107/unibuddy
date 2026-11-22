# UniBuddy learning log

## Day 1 — Project setup and PDF text extraction

- **Goal:** Set up the project and turn a text-based PDF into a `.txt` file.
- **Concepts:** Project folders, a Python virtual environment, a dependency, file paths, functions, loops, and Git basics.
- **Local setup observed:** `.venv` exists and PyMuPDF 1.28.2 is installed.
- **Your PDF used:** `data/course.pdf`.
- **What the program produced:** `data/course.txt` exists. Add your note about its contents after reviewing it.
- **In my own words, what does `extract_pdf_text` do?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 2 — Split PDF text into chunks

- **Goal:** Split extracted text into smaller pieces while keeping each piece's page number.
- **Concepts:** Character counts, overlap, lists, dictionaries, JSON.
- **Chunk settings:** 500 characters per chunk; 50 characters of overlap.
- **What the program produced:** `data/course.chunks.json` contains 5 chunks from page 1.
- **In my own words, why do neighboring chunks overlap?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 3 — Create embeddings

- **Goal:** Turn each text chunk into a numerical vector and keep its page information.
- **Concepts:** Embeddings, vectors, API request and response, environment variables, API keys, token usage.
- **Model:** `text-embedding-3-small`.
- **Local result:** `data/course.chunks.embeddings.json` contains 5 vectors with 384 numbers each, made using FastEmbed.
- **OpenAI API attempt:** The API returned error 429 because the account has no credits remaining.
- **Local option:** `embed_chunks.py --provider local` uses FastEmbed without API credits.
- **In my own words, what does one embedding represent?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 4 — Store vectors in Chroma

- **Goal:** Save vectors, chunk text, and source page metadata in a local vector database.
- **Concepts:** Collections, persistent storage, IDs, metadata, upsert.
- **Embedding model:** `BAAI/bge-small-en-v1.5` (384 dimensions).
- **What the program produced:** _Fill this in after running `store_vectors.py`._
- **In my own words, what does the database keep together for each chunk?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._
- **In my own words, what does one embedding represent?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._
