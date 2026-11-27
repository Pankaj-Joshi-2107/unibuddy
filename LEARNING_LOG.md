# UniBuddy learning log

## Quick revision: Days 1–10

1. **PDF extraction:** PyMuPDF opens a PDF, reads selectable text from each page, adds page labels, and writes a `.txt` file.
2. **Chunking:** The text is split into 500-character pieces with 50-character overlap so related sentences are less likely to be separated.
3. **Embeddings:** An embedding converts text into a numerical vector whose position represents semantic meaning in the model's vector space.
4. **Vector storage:** Chroma stores each vector together with the original text and page metadata; matching IDs can be updated with `upsert`.
5. **Retrieval:** A question is embedded with the same model and compared with stored vectors. Cosine distance ranks nearby chunks from closest to farthest.
6. **Answer drafting:** The closest chunks become context for a local language model, which drafts an answer and is asked to cite page numbers.
7. **Citation validation:** The program can verify that a response uses `[page N]` and that the cited page was retrieved, but it cannot prove that every claim is supported.
8. **Retrieval evaluation:** Test answerable and unrelated questions. Search can return a plausible-looking chunk even when the PDF has no answer.
9. **Abstaining:** A provisional distance threshold can avoid generation when the nearest evidence appears too distant, but the threshold is not universal or a probability.
10. **Limits of ranking:** A small distance is not proof that retrieved passages answer the question or contain complete evidence; rank, content coverage, and answerability must also be checked.

## Day 1 — Project setup and PDF text extraction

- **Goal:** Set up the project and turn a text-based PDF into a `.txt` file.
- **Concepts:** Project folders, a Python virtual environment, a dependency, file paths, functions, loops, and Git basics.
- **Local setup observed:** `.venv` exists and PyMuPDF 1.28.2 is installed.
- **Your PDF used:** `data/course.pdf`.
- **What the program produced:** `data/course.txt` exists. Add your note about its contents after reviewing it.
- **In my own words, what does `extract_pdf_text` do?** It checks the PDF path, opens it with PyMuPDF, reads the selectable text from each page, adds page labels, and joins the sections into one string.
- **Question or error to revisit:** _Add anything that was confusing._
## Day 2 — Split PDF text into chunks

- **Goal:** Split extracted text into smaller pieces while keeping each piece's page number.
- **Concepts:** Character counts, overlap, lists, dictionaries, JSON.
- **Chunk settings:** 500 characters per chunk; 50 characters of overlap.
- **What the program produced:** `data/course.chunks.json` contains 5 chunks from page 1.
- **In my own words, why do neighboring chunks overlap?** Overlap repeats the end or beginning of nearby chunks so a sentence or idea split at a boundary can remain visible in both pieces.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 3 — Create embeddings

- **Goal:** Turn each text chunk into a numerical vector and keep its page information.
- **Concepts:** Embeddings, vectors, API request and response, environment variables, API keys, token usage.
- **Model:** `text-embedding-3-small`.
- **Local result:** `data/course.chunks.embeddings.json` contains 5 vectors with 384 numbers each, made using FastEmbed.
- **OpenAI API attempt:** The API returned error 429 because the account has no credits remaining.
- **Local option:** `embed_chunks.py --provider local` uses FastEmbed without API credits.
- **In my own words, what does one embedding represent?** It represents the meaning of the text as a list of numbers. Semantically similar text generally receives vectors that are closer together.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 4 — Store vectors in Chroma

- **Goal:** Save vectors, chunk text, and source page metadata in a local vector database.
- **Concepts:** Collections, persistent storage, IDs, metadata, upsert.
- **Embedding model:** `BAAI/bge-small-en-v1.5` (384 dimensions).
- **What the program produced:** The local Chroma collection contains 5 chunks. Its metadata records the local provider, BGE model, 384 dimensions, and cosine distance.
- **In my own words, what does the database keep together for each chunk?** It keeps the chunk ID, embedding vector, original chunk text, and metadata such as provider, model, dimensions, and page number.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 5 — Search for relevant chunks

- **Goal:** Embed a question locally and retrieve the closest PDF chunks with page references.
- **Concepts:** Query embeddings, nearest-neighbor search, cosine distance, top-k.
- **Model:** `BAAI/bge-small-en-v1.5` for both stored passages and questions.
- **What the program produced:** _Fill this in after running `search_chunks.py`._
- **In my own words, why should the question use the same model as the stored chunks?** Both text types must use the same vector space; otherwise their vectors are not directly comparable and search can rank unrelated chunks.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 6 — Draft an answer with a local language model

- **Goal:** Give the retrieved PDF chunks to a local model and get a draft answer with page citations.
- **Concepts:** Language model, prompt, context, local HTTP API, JSON request and response.
- **Model:** Ollama `llama3.2:3b` (downloaded separately from Python packages).
- **What the program produced:** _Fill this in after running `answer_question.py`._
- **In my own words, how does retrieved context help the model answer?** It gives the model relevant PDF excerpts so it can ground a draft response instead of relying only on general knowledge.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 7 — Reject unverified page citations

- **Goal:** Avoid displaying an answer if it has no page citation or cites a page that was not retrieved.
- **Concepts:** Validation, regular expressions, sets, fallback responses, unit tests.
- **What the program produced:** _Fill this in after testing with Ollama._
- **In my own words, what does the citation check verify, and what can it not verify?** It verifies that the answer has a page citation in the expected format and that the cited page was in the retrieved passages. It does not verify whether each claim is actually supported by the cited text.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 8 — Check whether search finds useful evidence

- **Goal:** Compare search results for questions answered by the PDF and a question it does not answer.
- **Concepts:** Evaluation, test questions, relevant results, ranking, cosine distance, evidence.
- **Observed retrieval checks:** “What is artificial intelligence?” returned chunk 1 first (distance 0.1233). “How does machine learning learn?” returned chunk 2 first (distance 0.2096). “What is the capital of Japan?” still returned chunks, with chunk 5 first (distance 0.6324), although the PDF does not answer that question.
- **What this shows:** Search returns the closest available chunks even for an unrelated question. Distance helps rank results, but it is not a universal confidence score or proof that the PDF answers the question.
- **In my own words, why should I test with both answerable and unanswerable questions?** Answerable questions show whether useful evidence is retrieved, while unanswerable questions expose whether search is producing a false match that could lead to an unsupported answer.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 9 — Say when the PDF probably does not contain the answer

- **Goal:** Skip answer generation when even the closest retrieved chunk is too distant.
- **Concepts:** Threshold, conditional, abstaining, false positive, false negative.
- **First experiment:** Use a provisional cosine-distance limit of 0.5. The Day 8 answerable examples had first distances 0.1233 and 0.2096; the unrelated Japan question had 0.6324.
- **Important limit:** This small sample does not make 0.5 a universal confidence score. It may need changing after testing more questions or a different PDF/model.
- **What the program produced:** _Run the Japan question and record whether it shows the fallback without calling Ollama._
- **In my own words, why should the model not answer when all matches are too distant?** If all retrieved passages are far from the question, the PDF likely lacks useful evidence. Abstaining is safer than asking the model to fabricate an answer.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 10 — Test when the distance rule is not enough

- **Goal:** Check the provisional `0.5` distance limit with more answerable and unanswerable questions, and look for mistakes.
- **Concepts:** Evaluation set, false positive, false negative, top-k ranking, evidence coverage.
- **Observed results:** Across Days 8 and 10, six answerable questions had first-match distances from 0.1233 to 0.3383. Three unrelated questions had first-match distances from 0.5361 to 0.6718. For “What are the risks of artificial intelligence?”, the first chunk was below 0.5 (0.3383), but the detailed supporting passage was only rank 4 (distance 0.4463), outside the default top three.
- **What this shows:** The distance rule can let a question through even when the most useful evidence is not included in the model's context. A close match is not proof that the supplied passages support an answer.
- **In my own words, why is a close match not enough to prove the answer?** Search ranks similarity, not factual support or completeness. A nearby chunk may be about the topic but omit the exact details needed, and more useful evidence may rank lower.
- **Question or error to revisit:** _Add anything that was confusing._

## Day 11 — Give the answer model five chunks by default

- **Goal:** Include evidence that search ranked below the top three in the answer model's context.
- **Concepts:** Context, top-k, retrieval coverage, relevance trade-off.
- **Change:** `answer_question.py` now retrieves five chunks by default. You can override this with `--top-k 3` or `--top-k 1`. Its citation check accepts `[page N]` and `[page N, chunk M]` formats.
- **Reason:** The Day 10 AI-risks question had its detailed supporting passage at rank 4, so the former default of three omitted it.
- **Reason for citation update:** Ollama included a real page citation plus its chunk number, but the checker only recognized a page-only citation. The checker now accepts either form while still checking the cited page.
- **What the program produced:** The Japan question returned the fallback. The AI-risks search included the detailed passage at rank 4. A direct Ollama response used `[page 1, chunk 4]` and passed the updated citation check; some full runs still returned the fallback when the model response did not pass citation validation.
- **In my own words, what can improve and what can get worse when we give the model more chunks?** _Your explanation._
- **Question or error to revisit:** _Compare the generated answer with top-k 5 and top-k 3._

## Day 12 — Ask UniBuddy questions in a browser

- **Goal:** Add a simple page to enter a question, choose how many passages to retrieve, and inspect the answer and source passages.
- **Concepts:** User interface, Streamlit, form, input, button, application function, spinner, error message.
- **What the program produced:** The page renders a question field, passage selector, and Ask button. Submitting the Japan question displays the safe fallback and retrieved-passage section without calling Ollama.
- **Validation:** Streamlit's app test passed; all 12 Python unit tests pass.
- **In my own words, how does the browser page use the same answer steps as the terminal?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 13 — Verify longer model citations

- **Goal:** Prevent a valid answer from being hidden just because the model cites its retrieved excerpt using a longer format.
- **Concepts:** Citation parsing, exact source matching, normalization, validation, regression tests.
- **Change:** The citation checker accepts standard page citations and excerpt labels containing source, page, and chunk. It verifies the cited record was retrieved and normalizes excerpt labels to `[page N, chunk M]`.
- **What the program produced:** A live five-passage AI-definition response using `[page 1, chunk 1]` passed validation. Unit tests also verify normalization of a longer excerpt citation.
- **Validation:** All 15 unit tests pass; the Python files compile.
- **In my own words, why does the checker verify the source, page, and chunk rather than trusting any citation text?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 14 — Evaluate search with a saved question list

- **Goal:** Repeat the search-quality checks using known questions and expected chunks.
- **Concepts:** Test dataset, expected result, hit rate at k, false positives, repeatable evaluation.
- **Files:** `tests/search_cases.json` stores examples; `src/evaluate_search.py` runs them against the local Chroma collection.
- **What the program produced:** Top-k 5 found expected chunks for 5/5 answerable questions; top-k 3 found them for 4/5, missing the AI-risks chunk ranked fourth. The threshold abstained on both unanswerable questions (0/2 passed through).
- **Important limit:** This is a tiny test set for one PDF. A 5/5 hit rate does not prove search will work for every question or another document.
- **In my own words, what does the hit rate tell me, and what does it not prove?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 15 — Check the complete question-to-answer flow

- **Goal:** Verify that an answerable question gets a cited answer and an unanswerable question gets the fallback.
- **Concepts:** End-to-end test, deterministic setting, temperature, answer citation, graceful abstention.
- **Change:** Tightened the prompt to request only a concise answer with page-and-chunk citations; set Ollama temperature to 0 to reduce response variation.
- **What the program produced:** The AI-definition question returned a concise cited answer (`[page 1, chunk 1]`). The Japan question returned the fallback.
- **Validation:** All 15 unit tests pass; the Python files compile.
- **In my own words, what does temperature 0 try to change, and what does it not guarantee?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 16 — Test the browser form and empty input

- **Goal:** Check that the page controls render and that submitting an empty question gives a helpful message.
- **Concepts:** UI test, form validation, user feedback, regression test.
- **What the program produced:** The live browser displayed a cited answer for the AI-definition question and the fallback for the Japan question. Submitting an empty question shows a warning instead of searching.
- **Validation:** All 17 unit and UI tests pass.
- **In my own words, why should the app check that a question was entered?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._

## Day 17 — Set up and hand off the finished prototype

- **Goal:** Practice the setup from a fresh project environment, review known limitations, and prepare a safe Git checkpoint.
- **Concepts:** Reproducible setup, dependencies, local data, `.gitignore`, Git staging, handoff.
- **What the program produced:** Search found expected chunks for 5/5 answerable examples at top-k 5 and abstained for 2/2 unanswerable examples. All 17 unit and UI tests passed.
- **Important limit:** This small evaluation uses one sample PDF and seven questions. It is not proof of quality across other documents or all possible questions.
- **In my own words, why are the PDF and Chroma database not included in Git?** _Your explanation._
- **Question or error to revisit:** _Add anything that was confusing._
