"""Document check (PRD appendix E.5, D36): legal references cited in attached files, checked against the corpus.
Rule-based, no LLM, no FastAPI / DB / Redis. `refs.py` is the Ch.10 extractor vendored unchanged from the research
repo at a09a0c2; `extra_refs.py` adds what user files need; `doc_check.py` judges each reference."""
