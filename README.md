# UniBuddy — Smart Librarian

![UniBuddy — Your Smart Librarian](assets/unibuddy-banner.png)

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
│   ├── store_vectors.py  # Save vectors in a local database
│   ├── search_chunks.py  # Retrieve chunks related to a question
│   ├── answer_question.py # Draft an answer from retrieved chunks
│   ├── document_pipeline.py # Run the existing PDF steps for browser uploads
│   ├── document_library.py  # List and remove indexed documents
│   ├── evaluate_search.py # Check retrieval with known questions
│   └── app.py            # Browser question-and-answer page
├── assets/               # UniBuddy logo, assistant art, and banner
├── tests/
│   ├── test_answer_question.py # Check answer citation validation
│   ├── test_app.py        # Check dashboard controls and navigation
│   ├── test_document_pipeline.py # Check upload processing orchestration
│   ├── test_document_library.py # Check listing and safe removal
│   ├── test_store_vectors.py # Check document metadata and old CLI behavior
│   └── search_cases.json # Example questions and expected chunks
├── requirements.txt      # Python libraries this project needs
├── requirements-local.txt # Local models, Chroma, and the browser UI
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

Chroma's [Python usage guide](https://github.com/chroma-core/docs/blob/main/docs/usage-guide.md) documents persistent local storage and adding existing embeddings, documents, IDs, and metadata.

## Day 5 milestone: retrieve related chunks

The question is turned into a vector using the same local model as the PDF chunks. Chroma compares it with the stored vectors and returns the closest text pieces, along with their page metadata.

```text
Question → local query vector → Chroma nearest-neighbor search → matching chunks + pages
```

Run it from the project folder with a question whose answer appears in your PDF:

```powershell
python src\search_chunks.py "What is the main topic of this course?"
```

By default, the script shows the three closest chunks. You can change that with `--top-k 1` or `--top-k 5`. Chroma's cosine distance ranks closeness: a smaller value means a closer match. A distance is a ranking signal, not a guarantee that the chunk answers the question. [Chroma query guide](https://github.com/chroma-core/docs/blob/main/docs/usage-guide.md)

This milestone retrieves evidence. The next one will use the retrieved text to draft an answer with citations.

## Day 6 milestone: draft an answer locally

The answer script reuses the Day 5 search, sends the question and retrieved excerpts to a local Ollama model, and prints its draft answer plus the passages it received. The prompt asks the model to use only those excerpts and cite page numbers. Check the answer against the printed passages; generated citations are not guaranteed to be correct.

Install [Ollama for Windows](https://docs.ollama.com/windows), then open PowerShell and download the small Llama 3.2 3B model (about 2 GB):

```powershell
ollama pull llama3.2:3b
```

Ollama runs a local service at `http://localhost:11434`. From the project folder, run:

```powershell
.\.venv\Scripts\python.exe src\answer_question.py "What is the main topic of this course?"
```

This uses Python's built-in `urllib` module to call Ollama on your computer. It does not send the PDF excerpts to OpenAI or require a new Python package. Change how many chunks are provided with `--top-k 1` or `--top-k 5`.

## Day 7 milestone: reject unverified page citations

A language model can ignore the prompt or invent a citation. Before displaying its answer, UniBuddy now checks that it includes a `[page N]` citation and that every cited page appears in the retrieved passages. If not, it displays a cautious fallback instead.

This check verifies that cited pages were actually retrieved; it does not prove that the cited text supports every claim. Always compare an answer with its printed passages.

Run the focused checks from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

## Day 8 milestone: evaluate search results

Before deciding whether an answer is good, check whether search found useful evidence. Try questions whose answers are in the PDF, then try one whose answer is not. Compare the first retrieved passage with the PDF itself. Search always returns the closest available chunks, even when the question is unrelated, so a result is not proof that the PDF contains an answer.

Run these examples from the project folder:

```powershell
.\.venv\Scripts\python.exe src\search_chunks.py "What is artificial intelligence?" --top-k 3
.\.venv\Scripts\python.exe src\search_chunks.py "How does machine learning learn?" --top-k 3
.\.venv\Scripts\python.exe src\search_chunks.py "What is the capital of Japan?" --top-k 3
```

In the last example, the PDF does not say Japan's capital, but Chroma still returns the closest chunks. Its distance is useful for ranking these results; it is not a universal confidence score. Record which first result actually contains the answer, then review the generated answer against the cited page if Ollama is installed.

## Day 9 milestone: abstain when the best match is distant

The three Day 8 checks gave close first matches for the two answerable questions (0.1233 and 0.2096) and a more distant first match for the unrelated question (0.6324). As a first experiment for this PDF and embedding model, `answer_question.py` now skips Ollama and returns the cautious fallback when every retrieved chunk has a cosine distance greater than `0.5`.

This `0.5` limit is a provisional learning threshold, not a universal rule or a probability. It may reject a real answer or accept a poor match on another document. Test more answerable and unanswerable questions before relying on it. Run the existing tests with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

You can try the unrelated-question path without Ollama:

```powershell
.\.venv\Scripts\python.exe src\answer_question.py "What is the capital of Japan?"
```

The expected result is the cautious fallback rather than a model-generated answer.

## Day 10 milestone: test where the distance limit can fail

Try several questions the PDF answers and several it does not. Across the Day 8 and Day 10 checks, six answerable questions had first-match distances from `0.1233` to `0.3383`; three unrelated questions had distances from `0.5361` to `0.6718`.

But distance alone is not enough. For “What are the risks of artificial intelligence?”, the first chunk had distance `0.3383`, so the `0.5` check passes. The detailed passage about AI risks appears at rank 4 (distance `0.4463`), outside the default `--top-k 3` context sent to the model. This is a false positive for the simple distance check: it lets answer generation proceed even though its three excerpts do not include the most useful evidence.

Compare the retrieval with three and five chunks:

```powershell
.\.venv\Scripts\python.exe src\search_chunks.py "What are the risks of artificial intelligence?" --top-k 3
.\.venv\Scripts\python.exe src\search_chunks.py "What are the risks of artificial intelligence?" --top-k 5
```

For now, treat the `0.5` rule as a learning experiment, not a correctness guarantee. The next improvement should check that the actual passages support an answer, not only that their distances are small.

## Day 11 milestone: include more retrieved context

The Day 10 AI-risks test showed that useful evidence can be ranked fourth. The answer script now gives the model the five closest chunks by default instead of three, so that passage is included for this question. You can still choose a different amount with `--top-k 3` or `--top-k 1`. The citation check accepts page-only citations, page-and-chunk citations, and longer excerpt labels, then verifies them against the retrieved passages.

From the project folder, compare the default answer with the smaller context:

```powershell
.\.venv\Scripts\python.exe src\answer_question.py "What are the risks of artificial intelligence?"
.\.venv\Scripts\python.exe src\answer_question.py --top-k 3 "What are the risks of artificial intelligence?"
```

Check whether the first answer uses the passage about mistakes, bias, and incorrect information, and compare it with the second. More chunks can provide evidence ranked lower, but can also add less relevant text. The distance threshold still only checks similarity; it does not prove that the passages support the answer.

Check the unanswerable-question behavior as well:

```powershell
.\.venv\Scripts\python.exe src\answer_question.py "What is the capital of Japan?"
```

In live testing, the Japan question returned the fallback as expected. The AI-risks question retrieved all five chunks, including the risk passage. Ollama's wording varied between runs: one direct model response included citations such as `[page 1, chunk 4]` and passed validation, while some full runs returned the fallback. This is intentional fail-safe behavior when a generated answer does not have a recognized citation.

## Day 12 milestone: ask questions in a browser

The Streamlit page gives UniBuddy a simple form: type a question, choose how many passages to retrieve, and press **Ask UniBuddy**. It calls the same `run_question` function as the terminal program, so the search, distance check, Ollama request, and citation validation stay in one place.

The Streamlit dashboard uses a light navy-and-purple theme from `.streamlit/config.toml` plus custom CSS; no extra UI packages are needed. The supplied logo is used in the sidebar, and a crop of its robot artwork is the assistant illustration. In the **Documents** view, drop in one text-based PDF and select **Process and add to library**. The app runs the existing extraction, chunking, local FastEmbed, and Chroma scripts in order. Each status label reflects a real step; the completion message uses the page and chunk counts produced by that pipeline.

Uploads and generated files stay under `data/uploads/`, which Git ignores. **Remove** asks for confirmation, deletes only the selected document's indexed passages, and removes only files saved by browser upload. PDFs added manually through the command line are removed from the index but their source files are left untouched. Scanned PDFs need OCR, which is not included.

On the **Ask UniBuddy** view, suggested questions fill the composer, **Send** submits the question, and the transcript shows real retrieved passages and page/chunk references. Expand **Copy answer** to use Streamlit's built-in copy control. Recent conversations live only in Streamlit session state; they are not saved after a session ends. The dashboard does not include an embedded PDF page viewer, so verify answers by inspecting the shown source passages.

Install the local project dependencies, including Streamlit:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
```

From the project folder, start the page:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

Streamlit opens the page in your browser at `http://localhost:8501`. Keep the terminal window open while using it; press `Ctrl+C` in that terminal to stop the app. Ollama must also be running for questions that pass the distance check.

## Day 13 milestone: accept and verify citation formats

The model may cite a source in a longer format such as `[Excerpt 1; source: course.pdf; page: 1; chunk: 1]`. The citation checker now recognizes that format, confirms the exact source, page, and chunk were retrieved, and changes it to the clearer `[page 1, chunk 1]` format for display. It still rejects missing or unrecognized citations and references to chunks that were not retrieved.

Run the focused checks from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Then try a question with the browser's passage selector set to 1 and 5. The model's wording may vary between runs, but citations that match a retrieved excerpt should no longer fail just because they use the longer excerpt format. A live five-passage AI-definition response using `[page 1, chunk 1]` passed validation; 15 unit tests passed, including citation-format and mismatch cases.

## Day 14 milestone: run a repeatable search check

Instead of remembering questions and expected results, keep a small test list in `tests/search_cases.json`. It has answerable questions with the chunks we expect search to find, plus questions the course PDF cannot answer.

Run the evaluation from the project folder:

```powershell
.\.venv\Scripts\python.exe src\evaluate_search.py
```

The script reports whether each answerable question retrieved an expected chunk within the selected top-k results. It also reports whether the distance threshold would allow an unanswerable question through. The final hit rate is a small-project measurement, not proof the system will work for every question or another PDF. Try `--top-k 3` and compare it with the default of 5.

On the current seven-question set, `top-k 5` retrieved the expected chunk for all 5 answerable questions; `top-k 3` retrieved it for 4 of 5, missing the AI-risks chunk ranked fourth. The threshold would abstain on both unanswerable questions in this small test. More examples are needed before treating these results as reliable.

## Day 15 milestone: check the whole question-to-answer flow

Test one question the PDF answers and one it cannot answer, using either the browser or the terminal. The answerable question should produce a concise answer with a citation; the unrelated Japan question should produce the fallback. Inspect the retrieved passages in the browser to see the evidence used.

The answer prompt now asks Ollama for only a short answer with page-and-chunk citations. Its temperature is set to `0` to reduce variation between runs. This can make the output more consistent, but it does not guarantee a correct answer; still check the quoted evidence.

From the project folder, you can test in the terminal:

```powershell
.\.venv\Scripts\python.exe src\answer_question.py "What do you mean by the term Artificial intelligence?"
.\.venv\Scripts\python.exe src\answer_question.py "What is the capital of Japan?"
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

In the current live check, the AI-definition question returned a concise answer with `[page 1, chunk 1]`; the Japan question returned the fallback. All 15 unit tests passed.

## Day 16 milestone: test the browser form

Check that the browser page shows its question box, passage selector, and Ask button. Also submit an empty question: the app should show a friendly warning instead of searching or calling the language model.

Run the app checks together with the other tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

These UI tests check the page controls and empty-question behavior. The live model is tested separately because its wording can change between runs.

The browser was also tested end to end: the AI-definition question displayed a cited answer and five retrieved passages; the Japan question displayed the fallback and its five retrieved passages. The empty-question test displays a warning without searching.

## Day 17 milestone: prepare a clean setup and final handoff

The local PDF and Chroma database are ignored by Git, so a fresh copy of the project needs its own PDF and generated database. Copy a text-based PDF you are allowed to use to `data\course.pdf`. Then, from the project folder, run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
.\.venv\Scripts\python.exe src\pdf_to_text.py data\course.pdf
.\.venv\Scripts\python.exe src\chunk_text.py data\course.txt
.\.venv\Scripts\python.exe src\embed_chunks.py data\course.chunks.json --provider local
.\.venv\Scripts\python.exe src\store_vectors.py data\course.chunks.embeddings.json
ollama pull llama3.2:3b
.\.venv\Scripts\python.exe -m streamlit run src\app.py
```

This assumes Ollama is installed and running. The first model download and answers may take time. In a separate terminal, check retrieval and tests:

```powershell
.\.venv\Scripts\python.exe src\evaluate_search.py --top-k 5
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Before sharing the project, review the README and learning log, confirm no `.env` file or private PDF is staged, and inspect `git status`. If you want to save a final Git checkpoint:

```powershell
git add README.md LEARNING_LOG.md requirements-local.txt src tests
git status
git commit -m "Complete UniBuddy PDF assistant capstone"
```

Known limits: scanned-PDF OCR, an embedded PDF page viewer, conversations saved between sessions, and production deployment are not implemented. Browser uploads are processed one at a time and require selectable PDF text. Citation validation checks that a cited passage was retrieved, not that it proves every statement. Retrieval evaluation uses a small hand-written question set.

Final local check: the search evaluation found expected chunks for 5/5 answerable examples at top-k 5 and abstained for both unanswerable examples; all 27 unit and UI tests passed. These checks cover the current sample PDF, not all documents or every possible question.

## Official reference

- [PyMuPDF installation](https://pymupdf.readthedocs.io/en/latest/installation.html)
- [PyMuPDF text extraction](https://pymupdf.readthedocs.io/en/latest/recipes-text.html)
- [OpenAI API quickstart](https://developers.openai.com/api/docs/quickstart)
- [OpenAI embeddings guide](https://developers.openai.com/api/docs/guides/embeddings)
- [FastEmbed query embedding method](https://github.com/qdrant/fastembed/blob/main/fastembed/text/text_embedding.py)
- [Ollama Windows installation](https://docs.ollama.com/windows)
- [Ollama chat API](https://docs.ollama.com/api/chat)
- [Llama 3.2 model details](https://ollama.com/library/llama3.2)
