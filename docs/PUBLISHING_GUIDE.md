# GitHub Publishing Guide

> **Note:** No changes are pushed to GitHub automatically. Review the completed repository first, then run these steps when ready.

## Pre-Publish Checklist

- [x] Real candidate resumes (`Original_Resumes/`) and legacy `Job_Description/` removed.
- [x] Hardcoded credentials, MD5 hashes, and legacy Flask debug server removed.
- [x] Original MIT `LICENSE` (`Copyright (c) 2018 CodeByte`) preserved.
- [x] `ATTRIBUTION.md` documents upstream project and Suraj Prajapati's independent contributions.
- [x] `.gitignore` excludes `.env`, `uploads/`, `*.faiss`, `*.pkl`, `logs/`, and `exports/`.
- [x] `.env.example` contains placeholders only—no real API keys.
- [ ] Run `pytest -v` and `python scripts/evaluate_matching.py` locally and confirm results.
- [ ] Capture actual Streamlit dashboard screenshots from your local browser if adding images to `docs/screenshots/`.

## Initialize & Push to a New GitHub Repository

```bash
# 1. Confirm you are in the project root
git init -b main

# 2. Verify no sensitive files or .env will be staged
git status

# 3. Stage and commit
git add .
git commit -m "feat: transform into AI Resume Screening System v2.0"

# 4. Create an empty repository named 'ai-resume-screening-system' on GitHub, then:
git remote add origin https://github.com/<your-username>/ai-resume-screening-system.git
git push -u origin main
```

## Optional: Rename Local Folder

If you wish to rename the local directory to match the GitHub repository name:

```powershell
Rename-Item "C:\projects\Automated-Resume-Screening-System-master" "ai-resume-screening-system"
```
