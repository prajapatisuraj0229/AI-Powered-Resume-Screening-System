# Repository Audit Report

**Original Repository**: `Automated-Resume-Screening-System-master` (CodeByte, 2018–2019)  
**Target Repository**: `ai-resume-screening-system`  
**Auditor / Developer**: Suraj Prajapati

## 1. Deprecated & Broken Dependencies

| Legacy Package / Setting | Issue Found | Remediation |
| --- | --- | --- |
| `Python 3.6.0` / `python:3.7` | End-of-life Python versions | Upgraded to Python 3.11+ (`python:3.11-slim` in Dockerfile) |
| `Flask==1.1.1` | Outdated web framework with legacy session/security defaults | Replaced with `FastAPI` + `Streamlit` |
| `PyPDF2==1.26.0` | Deprecated APIs (`PdfFileReader`, `getNumPages`, `extractText`) | Replaced with `PyMuPDF` (`pymupdf`) |
| `textract==1.6.3` | Unmaintained, relies on fragile native tools (e.g., `antiword`) | Replaced with `python-docx` and `PyMuPDF` |
| `gensim==3.8.0` | `gensim.summarization` was removed in gensim 4.x | Removed; replaced with structured extraction & semantic embeddings |
| `sklearn==0.0` | Deprecated dummy PyPI package | Replaced with `scikit-learn>=1.5.0` |
| `contenfilter.py`, `KPM.py` | Contained Python 2 `print` statements and dead code referencing missing `skills.txt` / `mlresume` | Removed |
| `werkzeug.secure_filename` | Removed top-level import path in modern Werkzeug | Replaced with `src/utils/file_security.py` |

## 2. Hardcoded Credentials & Security Risks

- **Hardcoded Credentials in `app.py`**: `USERNAME='admin'`, unsalted MD5 `PASSWORD='7b4d7a208a333b46acdc9da159e5be7a'` (plaintext password `whitetigers2018` documented in legacy `README.md`), and `SECRET_KEY='development key'`.
- **Missing Server-Side Auth Checks**: Legacy routes (`/results`, `/resultscreen`, `/resultsearch`, `/Original_Resume/<path:filename>`) only hid HTML forms behind `{% if session.logged_in %}` rather than enforcing authentication server-side.
- **Unsafe Debug Server**: Legacy `app.py` ran `app.run('0.0.0.0', 5000, debug=True)`.
- **Weak File Validation**: `ALLOWED_EXTENSIONS` accepted image formats (`png`, `jpg`, `jpeg`, `gif`) while omitting `.docx`/`.doc`. No file size limits, magic-byte checks, or safe temp file cleanup existed.
- **Legacy Analytics**: HTML templates embedded legacy Google Analytics UA (`UA-109223301-1`) and unpinned CDN jQuery.

## 3. Architectural & Algorithmic Weaknesses

- **Thread-unsafe `os.chdir()`**: `screen.py` and `search.py` mutated the global working directory, breaking under concurrency or exceptions.
- **Broken TF-IDF Matching**: `screen.py` fit `TfidfVectorizer` only on a 100-word summary of the job description and instantiated `NearestNeighbors(n_neighbors=1)` inside a loop per resume.
- **Mislabeled Search**: `search.py` implemented O(N×M) longest common substring labeled `semanticSearch` with slow per-word `autocorrect`.
- **Silent Parse Failures**: Exceptions during PDF/DOCX extraction were printed and ignored, desynchronizing `Ordered_list_Resume` and `Resumes` lists.
- **Filename Bug**: `i.split(".")[1]` broke on filenames containing multiple dots.
- **Runtime Crash**: `screen.py` `__main__` called undefined `sear(inputStr)`.

## 4. Privacy & PII Risks

- **`Original_Resumes/`**: Contained real candidate resumes (DOC/DOCX/PDF, including nested `Compliance/` folder) and `Thumbs.db`. Removed from the publishable repository and replaced with clearly labeled fictional synthetic demonstration resumes in `data/synthetic_samples/`.
- **`Job_Description/oaktree.txt`**: Referenced a real external investment firm; replaced with generic synthetic job descriptions.
- **Legacy `TODO.md`**: Mentioned high-risk biometric ideas ("Face recognition to verify identity"), explicitly excluded in the responsible AI redesign.

## 5. License & Attribution

The original **MIT License** (`Copyright (c) 2018 CodeByte`) is preserved intact in `LICENSE`. All upstream attribution and independently implemented enhancements are documented in `ATTRIBUTION.md`.
